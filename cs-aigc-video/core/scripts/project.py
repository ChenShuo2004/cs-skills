"""Local project review, handoff and explicit delivery packaging."""
import argparse
import hashlib
import json
import re
import zipfile
from datetime import datetime, timezone
from pathlib import Path

from asset_plan import inspect
from check_shot_plan import check, ids, require
from compile_video import compile_pack

TEMPLATE = Path(__file__).resolve().parents[2] / "core/templates/project.json"


def load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def digest(path):
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def local(root, name):
    p = Path(name)
    require(not p.is_absolute() and ".." not in p.parts and str(p) == name
            and "\\" not in name and p != Path("."), f"路径无效 {name}")
    path = root / p
    require(path.resolve() == path, f"不跟随项目内符号链接 {name}")
    return path


def verify(root, mode, hashes):
    def read(name):
        return load(local(root, name))
    if not mode:
        return
    if mode == "director":
        from director_book import prepare
        report = prepare(root, False)[-1]
        for k, row in report["nodes"].items():
            hashes["@director/"+k] = row["signature"]
        return
    if mode == "film":
        from film_review import pending
        records = [f for f in hashes if f.endswith("/review.json")]
        require(len(records)==1, "成片阶段需一份版本审片记录")
        tasks = pending(root,records[0],hashes)
        require(not tasks, "；".join(tasks))
        return
    if mode == "manual":
        record = read("project-bible.json")
        require(record["format"] == "text-manual-v1", "未知手册格式")
        for f, sha in record["files"].items():
            require(digest(local(root, f)) == sha, f"{f} 已变化，请重新导出手册")
        return
    plan = read("shot-plan.json")
    check(plan)
    if mode == "shots":
        return
    manifest = read("asset-manifest.json")
    report = inspect(plan, manifest)
    for row in manifest["assets"]:
        if report["assets"][row["id"]] == "可复用":
            for key in ("file", "video_ref_file"):
                if row.get(key):
                    hashes[f"@{row['id']}/{key}"] = digest(Path(row[key]))
    if mode == "assets":
        pending = [f"{k} {report['assets'][k]}" for k in dict.fromkeys(
            k for n in report["nodes"].values() for k in n["pending"])]
        require(not pending, "；".join(pending))
        return
    require(mode in ("draft", "prompts"), f"未知检查 {mode}")
    expected = compile_pack(plan, manifest, read("video-direction.json"),
                            read("speech-ledger.json"), draft=mode == "draft")
    require(expected == read("video-prompts.json"), "提示词与当前输入不同，请另存新版并复核")


def scan(root):
    root = root.resolve()
    cfg = load(local(root, "project.json"))
    name, ver = cfg["name"], cfg["version"]
    require(name.strip() and "/" not in name and re.fullmatch(r"v[\w.-]+", ver), "项目名或版本无效")
    log = local(root, "reviews.jsonl")
    history = [json.loads(l) for l in log.read_text(encoding="utf-8").splitlines() if l] if log.exists() else []
    last = {r["stage"]: r for r in history}
    rows, files = {}, {}
    def expand(s):
        return s.replace("{name}", name).replace("{version}", ver)
    for stage in cfg["stages"]:
        key = stage["id"]
        require(key and key not in rows, f"重复阶段 {key}")
        deps = ids(stage["depends"], key)
        require(deps <= rows.keys(), f"{key} 依赖缺失或顺序错误")
        paths = [expand(f) for f in stage["files"]]
        require(ids(paths, key), f"{key} 缺文件配置")
        missing, hashes = [], {}
        for f in paths:
            p = local(root, f)
            if not p.is_file() or not p.stat().st_size:
                missing.append(f)
            else:
                hashes[f] = files[f] = digest(p)
        issue = "缺少 " + "、".join(missing) if missing else ""
        if not issue:
            try:
                if stage.get("check") == "film":
                    record = load(local(root, f"review/{ver}/review.json"))
                    require(f"review/{ver}/review.json" in paths and record["movie"] in paths,
                            "当前阶段必须包含本版审片记录和对应成片")
                if stage.get("check") == "manual":
                    record = load(local(root, "project-bible.json"))
                    require(set(record["files"]) == (set(paths)-{"project-bible.json"}) |
                            {"script.md","director.md","video-prompts.json"}, "手册来源或交付清单不匹配")
                verify(root, stage.get("check"), hashes)
            except (KeyError, TypeError, ValueError, OSError, AttributeError) as exc:
                issue = "检查失败 " + str(exc)
        payload = [name, cfg["scope"], stage, [expand(f) for f in cfg["deliver"] if expand(f) in paths], hashes, {d:rows[d]["fingerprint"] for d in deps}]
        fingerprint = hashlib.sha256(json.dumps(payload, sort_keys=True).encode()).hexdigest()
        prior = last.get(key)
        blocked = sorted(d for d in deps if rows[d]["status"] != "已确认")
        if issue:
            status = "未就绪"
        elif blocked:
            status, issue = "等待上游", "、".join(blocked)
        elif not prior:
            status = "待审核"
        elif prior["fingerprint"] != fingerprint:
            status = "改后待复核"
        else:
            status = {"approve":"已确认", "revise":"需返修", "checked":"已自检"}[prior["decision"]]
        rows[key] = dict(label=stage["label"], status=status, issue=issue, files=paths,
                         fingerprint=fingerprint, prior=prior)
    require(rows, "范围不能为空")
    deliver = [expand(x) for x in cfg["deliver"]]
    ids(deliver, "交付")
    registered = {f for row in rows.values() for f in row["files"]}
    require(set(deliver) <= registered, "交付项须登记在阶段文件中")
    return cfg, rows, files, deliver


def handoff(root):
    cfg, rows, _, deliver = scan(root)
    lines = [f"# {cfg['name']} · {cfg['version']}", "", cfg["scope"], "",
             "本地记录，不代表已发送、已上画布或已生成视频。", ""]
    pending = []
    for k, row in rows.items():
        state = row["status"]
        lines += [f"## {k} · {row['label']} · {state}", "、".join(row["files"])]
        if row["issue"]:
            lines.append(row["issue"])
        if row["prior"]:
            r = row["prior"]
            lines.append(f"最近记录 {r['version']} {r['time']} {r['decision']} — {r['note']}")
        if state != "已确认":
            pending.append(f"{row['label']}（{state}）")
        lines.append("")
    lines += ["## 未完成项", *["- "+s for s in pending or ["阶段记录已齐，仍需核对交付包内容"]],
              "", "## 交付清单", *["- "+s for s in deliver or ["未指定外发文件"]],
              "", "## 交接备注", *cfg.get("notes", []), "",
              "下一步优先处理 " + (pending[0] if pending else "交付范围及文件内容复核")]
    return "\n".join(lines)


def review(root, key, decision, note):
    cfg, rows, _, _ = scan(root)
    row = rows[key]
    require(note.strip(), "需要审核依据")
    require(row["status"] not in ("未就绪", "等待上游"), row["issue"])
    require(not (decision == "checked" and row["status"] in ("已确认","需返修")), "自检不能覆盖用户意见")
    event = dict(stage=key, version=cfg["version"], time=datetime.now(timezone.utc).isoformat(),
                 fingerprint=row["fingerprint"], decision=decision, note=note)
    with local(root.resolve(), "reviews.jsonl").open("a", encoding="utf-8") as out:
        print(json.dumps(event, ensure_ascii=False), file=out)


def package(root):
    cfg, rows, hashes, deliver = scan(root)
    require(deliver and all(r["status"] == "已确认" for r in rows.values()), "未完成审核或未指定交付项")
    require(all(Path(f).suffix.lower() in {".md",".pdf",".html",".docx",".srt",".txt",".png",".jpg",".mp4"}
                for f in deliver), "仅允许明确登记的成品格式")
    checked_films = {load(local(root.resolve(),f))["movie"] for stage in cfg["stages"]
                     if stage.get("check")=="film" for f in rows[stage["id"]]["files"]
                     if f.endswith("/review.json")}
    require(not checked_films or all(not f.lower().endswith(".mp4") or f in checked_films for f in deliver),
            "外发 MP4 必须匹配已审成片")
    target = local(root.resolve(), f"delivery-{cfg['version']}.zip")
    contents = {}
    for f in deliver:
        data = local(root.resolve(), f).read_bytes()
        require(hashlib.sha256(data).hexdigest() == hashes[f], f"{f} 打包期间变化")
        if f.lower().endswith((".md",".html",".txt",".srt")):
            require(not re.search(rb"file://|/Users/|/home/|[A-Za-z]:\\", data), f"{f} 含本机路径")
        contents[f] = data
    with zipfile.ZipFile(target, "x", zipfile.ZIP_DEFLATED) as z:
        for f, data in contents.items():
            z.writestr(f, data)
    with zipfile.ZipFile(target) as z:
        require(z.testzip() is None and z.namelist() == deliver, "交付包校验失败")
    return target


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    commands = parser.add_subparsers(dest="cmd", required=True)
    init = commands.add_parser("init")
    init.add_argument("name")
    init.add_argument("--text-manual", action="store_true")
    commands.add_parser("status")
    commands.add_parser("pack")
    rev = commands.add_parser("review")
    rev.add_argument("stage")
    rev.add_argument("decision", choices=["checked","approve","revise"])
    rev.add_argument("note")
    args = parser.parse_args()
    root = args.root.resolve()
    try:
        if args.cmd == "init":
            root.mkdir(parents=True, exist_ok=True)
            config = dict(load(TEMPLATE), name=args.name)
            if args.text_manual:
                config["stages"][-1]["check"] = "manual"
                config["scope"] = "通用文字制作手册，不含嵌图、生成视频或外发"
            with local(root, "project.json").open("x", encoding="utf-8") as out:
                print(json.dumps(config, ensure_ascii=False, indent=2), file=out)
        elif args.cmd == "review":
            review(root, args.stage, args.decision, args.note)
        elif args.cmd == "pack":
            print(package(root))
        else:
            print(handoff(root))
    except (OSError, ValueError, KeyError, TypeError, AttributeError, zipfile.BadZipFile) as exc:
        parser.error(str(exc))
