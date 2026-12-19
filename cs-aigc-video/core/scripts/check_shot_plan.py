"""Check a straight-cut MAGI-2 shot plan using the Python standard library."""
import argparse
import json
from decimal import Decimal
from pathlib import Path


def require(ok, message):
    if not ok:
        raise ValueError(message)


def ids(values, label):
    require(isinstance(values, list) and all(isinstance(v, str) and v.strip() for v in values),
            f"{label} 需要非空字符串组成的列表")
    require(len(values) == len(set(values)), f"{label} 编号重复")
    return set(values)


def seconds(value):
    require(type(value) in (int, float, Decimal), "时间必须为数字")
    result = Decimal(str(value))
    require(result.is_finite(), "时间必须有限")
    return result


def check(plan):
    assets = ids(plan["assets"], "assets")
    cursor = Decimal(0)
    previous = None
    seen = set()
    require(isinstance(plan["nodes"], list) and plan["nodes"], "缺少节点")
    for node in plan["nodes"]:
        nid = node["id"]
        ids([nid], "节点")
        require(nid not in seen, f"{nid} 编号重复")
        seen.add(nid)
        refs = ids(node["refs"], nid)
        require(1 <= len(refs) <= 10, f"{nid} 参考图应为 1–10 张")
        require(refs <= assets, f"{nid} 未登记参考 {sorted(refs-assets)}")
        start = cursor
        require(isinstance(node["shots"], list) and node["shots"], f"{nid} 缺少镜头")
        for shot in node["shots"]:
            sid = shot["id"]
            ids([sid, shot["scene"]], "镜号与场号")
            require(sid not in seen, f"{sid} 编号重复")
            seen.add(sid)
            require(ids(shot["beats"], sid), f"{sid} 缺节拍")
            ids(shot["lines"], sid)
            missing = ids(shot["assets"], sid) - assets
            require(not missing, f"{sid} 未登记资产 {sorted(missing)}")
            end = seconds(shot["end"])
            require(seconds(shot["start"]) == cursor < end, f"{sid} 应从 {cursor}s 开始且镜长为正")
            for key in ("in", "out"):
                state = shot[key]
                require(isinstance(state, dict) and all(isinstance(s, str) and s.strip()
                        for pair in state.items() for s in pair), f"{sid} {key} 状态须为文字键值")
            if previous is not None and previous["out"] != shot["in"]:
                before, after = previous["out"], shot["in"]
                diff = sorted(k for k in before.keys() | after.keys() if before.get(k) != after.get(k))
                raise ValueError(f"{previous['id']} → {sid} 接戏不符 {diff}")
            previous, cursor = shot, end
        length = cursor - start
        require(4 <= length <= 30 and length == int(length), f"{nid} 时长 {length}s，应为 4–30 整秒")
    require(cursor == seconds(plan["duration"]), f"实际 {cursor}s 与目标不符")
    return f"{len(plan['nodes'])} 节点，{len(seen)-len(plan['nodes'])} 镜，{cursor}s"


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("file", type=Path)
    args = parser.parse_args()
    try:
        print(check(json.loads(args.file.read_text(encoding="utf-8"), parse_float=Decimal)))
    except (OSError, ValueError, TypeError, KeyError) as exc:
        parser.error(str(exc))
