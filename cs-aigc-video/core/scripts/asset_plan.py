"""Build a draft asset manifest or inspect it without changing approvals."""
import argparse
import json
import re
from graphlib import TopologicalSorter
from pathlib import Path

from check_shot_plan import check, ids, require

KINDS = dict(C="character", S="empty_scene", P="prop", D="blocking_diagram",
             SH="populated_scene")
STATES = {"planned", "generated", "self_checked", "approved", "revise"}


def view_issue(asset):
    review = asset.get("view_review")
    if not isinstance(review, dict) or review.get("version") != asset["version"]:
        return "缺当前版本视图复核"
    expected = review.get("expected")
    if (not isinstance(expected, list) or not expected
            or any(not isinstance(v, str) or not v.strip() for v in expected)
            or len({v.strip().casefold() for v in expected}) != len(expected)):
        return "视图计划为空或重复"
    if review.get("observed") != expected:
        return "实图角度、数量或顺序不符"
    if any(review.get(k) is not True for k in ("identity", "anatomy", "layout")):
        return "角色身份、结构或排版未通过"
    return ""


def draft(plan):
    check(plan)
    rows = {}

    def add(key, kind, deps, node):
        row = rows.setdefault(key, dict(id=key, kind=kind, version="v1", file=None,
            depends_on=deps, source_versions={}, nodes=[], status="planned", review_note=""))
        require(row["kind"] == kind and set(row["depends_on"]) == set(deps),
                f"{key} 依赖冲突，请拆分资产编号")
        if node not in row["nodes"]:
            row["nodes"].append(node)
        if kind == "character":
            row.setdefault("view_review", dict(version=None, expected=[], observed=[],
                                              identity=None, anatomy=None, layout=None))
        if kind == "blocking_diagram":
            row["video_ref_file"] = None

    for node in plan["nodes"]:
        used = set()
        for shot in node["shots"]:
            deps = shot["assets"]
            used.update(deps)
            for key in deps:
                match = re.fullmatch(r"([CSPD])\d+[a-zA-Z0-9_-]*", key)
                require(match, f"{key} 请用 C/S/P/D 加数字表示基础资产")
                parents = []
                if match[1] == "D":
                    scenes = [x for x in deps if x.startswith("S")]
                    require(len(scenes) == 1, f"{key} 需要一个明确的空景")
                    top = scenes[0] + "_top"
                    add(top, "topdown_empty", scenes, node["id"])
                    parents = [top]
                add(key, KINDS[match[1]], parents, node["id"])
            if shot["id"] in node["refs"] or shot.get("board") is True:
                require(any(x.startswith("C") for x in deps) and any(x.startswith("S") for x in deps),
                        f"{shot['id']} 人物入景图缺角色或场景，纯空景请直接引用 S")
                add(shot["id"], KINDS["SH"], deps, node["id"])
                used.add(shot["id"])
        require(set(node["refs"]) <= used, f"{node['id']} 有未出场引用 {set(node['refs'])-used}")
    return dict(project_version="v1", video_model="magi-2", video_mode="multimodal_reference",
                assets=list(rows.values()))


def exists(path):
    if not path:
        return False
    p = Path(path)
    return p.is_absolute() and p.is_file() and p.stat().st_size > 0


def inspect(plan, manifest):
    expected = {a["id"]: a for a in draft(plan)["assets"]}
    items = manifest["assets"]
    keys = ids([a["id"] for a in items], "资产")
    require(keys >= expected.keys(), f"清单缺项 {expected.keys()-keys}")
    rows = {a["id"]: a for a in items}
    graph = {}
    for key, a in rows.items():
        deps = ids(a["depends_on"], key)
        require(deps <= keys, f"{key} 悬空依赖 {deps-keys}")
        require(a["status"] in STATES and isinstance(a["version"], str) and a["version"].strip(),
                f"{key} 状态或版本无效")
        if key in expected:
            e = expected[key]
            require(e["kind"] == a["kind"] and deps >= set(e["depends_on"]),
                    f"{key} 类型或依赖与当前分镜不符")
        graph[key] = deps

    result, ready = {}, {}
    for key in TopologicalSorter(graph).static_order():
        a = rows[key]
        state = a["status"]
        blocked = sorted(graph[key]-ready.keys())
        changed = sorted(x for x in graph[key]
                         if a.get("source_versions", {}).get(x) != rows[x]["version"])
        path = a.get("file")
        if state in {"planned", "revise"}:
            reason = "等待上游 " + ",".join(blocked) if blocked else (
                "待返修" if state == "revise" else "待制作")
        elif not exists(path):
            reason = "缺少原图文件"
        elif blocked or changed:
            reason = "复核上游 " + ",".join(sorted(set(blocked+changed)))
        elif a["kind"] == "character" and state != "generated" and (issue := view_issue(a)):
            reason = issue
        elif state != "approved":
            reason = "待自检" if state == "generated" else "待用户确认"
        elif not (a.get("review_note") or "").strip():
            reason = "缺用户确认记录"
        elif a["kind"] == "blocking_diagram" and (
                not exists(a.get("video_ref_file")) or Path(path).samefile(a["video_ref_file"])):
            reason = "缺独立地图视频版"
        else:
            ready[key] = a.get("video_ref_file") if a["kind"] == "blocking_diagram" else path
            reason = "可复用"
        result[key] = reason

    nodes = {}
    for n in plan["nodes"]:
        needed = [k for k, e in expected.items() if n["id"] in e["nodes"]]
        missing = [k for k in needed if k not in ready]
        nodes[n["id"]] = {"pending": missing, "refs": [] if missing else [
            dict(slot=f"@图{i}", id=k, file=ready[k]) for i, k in enumerate(n["refs"], 1)]}
    return dict(assets=result, nodes=nodes)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("plan", type=Path)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--init", type=Path)
    mode.add_argument("--check", type=Path)
    args = parser.parse_args()
    try:
        plan = json.loads(args.plan.read_text(encoding="utf-8"))
        if args.init:
            data = draft(plan)
            with args.init.open("x", encoding="utf-8") as out:
                json.dump(data, out, ensure_ascii=False, indent=2)
                out.write("\n")
        else:
            report = inspect(plan, json.loads(args.check.read_text(encoding="utf-8")))
            print(json.dumps(report, ensure_ascii=False, indent=2))
            if any(n["pending"] for n in report["nodes"].values()):
                raise SystemExit(1)
    except (KeyError, ValueError, TypeError, OSError, AttributeError) as exc:
        parser.error(str(exc))
