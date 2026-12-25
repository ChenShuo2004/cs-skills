"""Compile a local MAGI-2 prompt pack. Never submit media."""
import argparse
from prompt_review import review, gate as review_gate
import json
from pathlib import Path

from video_risk import audit
from character_memory import replay, describe
from asset_plan import inspect
from check_shot_plan import require, seconds
from speech_integrity import validate_ledger


def field(obj, key):
    value = obj[key]
    require(isinstance(value, str) and value.strip(), f"缺少 {key}")
    return value.strip()


def sound_text(info, duration, cues):
    rows = [field(info, "sound")]
    layers = {"music":"配乐", "ambience":"环境", "foley":"拟音", "effect":"事件", "pause":"留白"}
    for event in sorted(info.get("audio_events", []), key=lambda e: seconds(e["start"])):
        a, b = seconds(event["start"]), seconds(event["end"])
        layer = event["layer"]
        require(layer in layers and 0 <= a < b <= duration, "声音层或声点时间无效")
        line = f"{a}–{b} 秒｜{layers[layer]}｜{field(event,'cue')}"
        if layer == "music" and any(seconds(c["start"]) < b and seconds(c["end"]) > a for c in cues):
            line += "，人声时段降低伴奏，保留字头与尾音"
        rows.append(line)
    return "\n".join(rows)


def direct_step(step, sh, previous):
    parts = []
    if "transition" in step:
        cut = step["transition"]
        require(previous and previous != sh["id"] and cut["from"] == previous,
                f"{sh['id']} 转场必须来自紧邻的不同镜头")
        parts.append(f"从 {previous} {field(cut,'cue')}")
    parts.append(field(step, "camera"))
    if "move" in step:
        move = step["move"]
        parts.append(f"{field(move,'trigger')}时启动，{field(move,'path')}，{field(move,'stop')}")
    parts.append(field(step, "action"))
    for actor, note in step.get("acting", {}).items():
        require(actor.startswith("C") and actor in sh["assets"], f"{sh['id']} 表演角色未出场 {actor}")
        parts.append(f"{actor}：{field(step['acting'],actor)}")
    return "｜".join(parts)


def fixed_limits():
    source = Path(__file__).resolve().parents[1] / "references/master-prompts/长镜头视频通用提示词.md"
    rules = source.read_text(encoding="utf8").split("【约束】")[-1].strip().splitlines()
    require(len(rules) == 14 and all(row.startswith(f"{i}. ") for i,row in enumerate(rules,1)),
            "长镜头母版的 14 条约束已变化，请先审核")
    return "\n".join(rules)


def fixed_step(step, sh, previous, draft):
    direct_step(step, sh, previous)  # Same actor and cut checks as the review book.
    def value(key):
        if draft and not step.get(key, "").strip():
            return "待确认"
        return field(step, key)
    scale = value("scale")
    if step.get("focal", "").strip():
        scale = f"{scale}（{step['focal'].strip()}）"
    opening = value("opening")
    if step.get("focus", "").strip():
        opening = f"{opening}｜焦点与景深：{step['focus'].strip()}"
    motion = value("motion")
    if "move" in step:
        move = step["move"]
        motion += f"。{move['trigger']}时启动，{move['path']}，{move['stop']}"
    acting = " ".join(f"{k} {v}" for k,v in step.get("acting",{}).items())
    rows = [("景别",scale), ("机位",field(step,"camera")), ("运镜",motion),
            ("画面",opening), ("动作",(field(step,"action")+" "+acting).strip()),
            ("环境动态",value("environment")), ("结束画面",value("closing"))]
    if isinstance(step.get("physics"), str) and step["physics"].strip():
        rows.insert(5, ("受力与惯性", step["physics"].strip()))
    if "transition" in step:
        rows.insert(0, ("接入转场",step["transition"]["cue"]))
    return "\n".join(k+"："+v for k,v in rows)


def format_kv(value, labels):
    if isinstance(value, str) and value.strip():
        return [value.strip()]
    if isinstance(value, dict):
        return [f"{label}：{value[k].strip()}" for k, label in labels
                if isinstance(value.get(k), str) and value[k].strip()]
    return []


def compile_pack(plan, manifest, direction, ledger, draft=False):
    report = inspect(plan, manifest)
    aspect = direction["aspect"]
    require(aspect in ("16:9", "9:16", "21:9", "4:3", "3:4", "1:1"), "不支持的画幅")
    require(set(direction["nodes"]) == set(report["nodes"]), "导演稿与分镜节点不一致")
    history, continuity = replay(plan, direction, ledger)
    actual, output = [], []
    previous = None
    for node in plan["nodes"]:
        nid, refs, shots = node["id"], node["refs"], node["shots"]
        info = direction["nodes"][nid]
        gate = report["nodes"][nid]
        require(draft or not gate["pending"], f"{nid} 图片未就绪 {gate['pending']}")
        base = seconds(shots[0]["start"])
        duration = int(seconds(shots[-1]["end"]) - base)
        if len(shots) > 1 or duration > 20 or info.get("requires_map"):
            require(any(k.startswith("D") for k in refs), f"{nid} 缺场景地图")
        names = direction["assets"]
        cast = sorted({k for sh in shots for k in sh["assets"] if k.startswith("C")})
        ref_text = [f"@图{i}：{k} {field(names,k)}" for i,k in enumerate(refs, 1)]
        timeline = []
        pos = seconds(0)
        for step in info["timeline"]:
            end = seconds(step["end"])
            sh = next((s for s in shots if seconds(s["start"]) <= base+pos < seconds(s["end"])), None)
            require(sh and sh["id"] == step["shot"] and pos < end <= seconds(sh["end"])-base,
                    f"{nid} {step['shot']} 时间轴越界或镜序错误")
            text = fixed_step(step, sh, previous, draft)
            if nid in history and sh["id"] != previous:
                note = describe(history[nid][sh["id"]])
                if note:
                    timeline.append(f"{sh['id']} 人物连续性｜{note}")
            timeline.append(f"{pos}–{end} 秒｜{sh['id']}\n{text}")
            previous = sh["id"]
            pos = end
        require(pos == duration and (duration <= 20 or len(info["timeline"]) >= 4), f"{nid} 时间轴未闭合或长镜不足四段")
        cues = []
        for line in ledger["lines"]:
            for part in line["parts"]:
                if part["node"] == nid:
                    cues.append(dict(part, channel=line["channel"], speaker=line["speaker"],
                                     character=line.get("character"), id=line["id"]))
        cues.sort(key=lambda p: seconds(p["start"]))
        last = 0
        audio = {"dialogue": [], "narration": []}
        for cue in cues:
            a,b = seconds(cue["start"]),seconds(cue["end"])
            require(last <= a < b <= duration, f"{nid} 人声重叠或越界")
            last = b
            who = cue["speaker"]
            if cue["channel"] == "dialogue":
                if not cue.get("offscreen"):
                    require(cue["character"] in cast, f"{nid} 对白角色未出场")
                who = f"{cue['character']} {who}" + ("（画外续说）" if cue.get("offscreen") else "")
            line_text = f"{a}–{b} 秒｜{who}：“{cue['text']}”"
            if isinstance(cue.get("delivery"), str) and cue["delivery"].strip():
                line_text += f"｜配音五维：{cue['delivery'].strip()}"
            if cue.get("offscreen") and cue.get("listener_silent"):
                silent = "、".join(cue["listener_silent"])
                line_text += f"｜画内听者（{silent}）全程闭口不发声"
            audio[cue["channel"]].append(line_text)
        for sh in shots:
            active = [c for c in cues if seconds(c["start"])+base < seconds(sh["end"])
                      and seconds(c["end"])+base > seconds(sh["start"])]
            require(list(dict.fromkeys(c["id"] for c in active)) == sh["lines"],
                    f"{sh['id']} 台词与分镜不符")
            require(all(c["channel"] != "dialogue" or c.get("offscreen") or c["character"] in sh["assets"] for c in active),
                    f"{sh['id']} 说话角色未出场")
        actual.extend(cues)
        def state(values):
            return "、".join(f"{k} {v}" for k,v in values.items()) or "按本镜调度"
        limits = field(info, "limits")
        if duration > 20:
            limits += " 后半程保持脸型、服装、主光方向和空间地标稳定。"
        if aspect == "9:16":
            limits += " 人脸、手势与关键道具保持在画高 22%–78% 范围。"
        overall_lines = [field(direction, "style")]
        overall_lines.extend(format_kv(info.get("lighting"), [
            ("master", "光线母状态"), ("change", "光线变化与回归"), ("readability", "表演可读性")]))
        overall_lines.extend(format_kv(info.get("lens"), [
            ("focal", "焦段与透视母状态"), ("dof", "景深与焦点母状态")]))
        scene_lines = [field(info, "scene")]
        if isinstance(info.get("blocking"), str) and info["blocking"].strip():
            scene_lines.append("空间基准与站位：" + info["blocking"].strip())
        fingerprints = direction.get("acting_fingerprints", {})
        voices = direction.get("voice_profiles", {})
        cast_lines = []
        for k in cast:
            row = f"{k} {field(names,k)}"
            if isinstance(fingerprints.get(k), str) and fingerprints[k].strip():
                row += f"｜表演指纹：{fingerprints[k].strip()}"
            if isinstance(voices.get(k), str) and voices[k].strip():
                row += f"｜固定声线：{voices[k].strip()}"
            cast_lines.append(row)
        blocks = [
            ("节点元数据", f"{nid}｜MAGI-2｜1080p 25fps 同步音频｜{aspect}｜{duration} 秒\n承接：{state(shots[0]['in'])}\n落点：{state(shots[-1]['out'])}"),
            ("参考素材", "\n".join(ref_text)),
            ("整体设定", "\n".join(overall_lines)),
            ("场景", "\n".join(scene_lines)),
            ("角色", "\n".join(cast_lines) or "无人空景"),
            ("镜头时间轴", "\n".join(timeline)),
            ("角色台词", "\n".join(audio["dialogue"]) or "无对白，人物如有出镜全程闭口。"),
            ("旁白", "\n".join(audio["narration"]) or "无旁白。"),
            ("声音设计", sound_text(info, duration, cues)),
            ("限制", "本镜专属禁忌："+limits+" 禁止地图标记进入成片。\n"+fixed_limits())]
        output.append(dict(id=nid, model="magi-2", duration=duration, aspect=aspect,
                           pending=gate["pending"], refImages=[] if draft else [r["file"] for r in gate["refs"]],
                           prompt="\n\n".join(f"【{k}】\n{v}" for k,v in blocks)))
        if "edit" in info:
            output[-1]["edit"] = field(info, "edit")
    errors = validate_ledger(ledger, actual)
    require(not errors, "；".join(errors))
    require(all("".join(p["text"] for p in l["parts"]) == l["text"] for l in ledger["lines"]),
            "分段未逐字还原原文")
    risks, _, _ = audit(plan, direction, ledger)
    result = dict(status="草稿，未挂图" if draft else "待人工复核", script_version=ledger["script_version"], nodes=output)
    findings = [h for node in output for h in review(node["prompt"], node["id"])]
    if findings:
        result["prompt_review"] = findings
        if not draft:
            review_gate(findings)
            result["status"] = "敏感内容待人工复核"
    risks.extend(continuity)
    if history:
        result["character_history"] = history
    if risks:
        result["risks"] = risks
        if not draft:
            require(not any(r["level"] == "冲突" for r in risks),
                    "提示词冲突，请运行 preflight_video.py：" + str(risks))
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("project", type=Path)
    parser.add_argument("--draft", action="store_true")
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    try:
        inputs = [json.loads((args.project / (name+".json")).read_text(encoding="utf-8"))
                  for name in ("shot-plan", "asset-manifest", "video-direction", "speech-ledger")]
        result = json.dumps(compile_pack(*inputs, draft=args.draft), ensure_ascii=False, indent=2)
        if args.out:
            with args.out.open("x", encoding="utf-8") as f:
                print(result, file=f)
        else:
            print(result)
    except (KeyError, ValueError, TypeError, AttributeError, OSError) as exc:
        parser.error(str(exc))
