"""Offline prompt preflight. Suggestions are never applied to the input."""
import re
from copy import deepcopy

from check_shot_plan import seconds


def audit(plan, direction, ledger):
    candidate = deepcopy(direction)
    findings = []
    edits = []
    for node in plan["nodes"]:
        nid = node["id"]
        info = direction["nodes"][nid]
        target = candidate["nodes"][nid]
        shots = {s["id"]:s for s in node["shots"]}
        parts = [(line, part) for line in ledger["lines"] for part in line["parts"]
                 if part["node"] == nid]
        path = f"nodes.{nid}"
        start = 0
        sid = None
        end = info["timeline"][-1]["end"]

        def flag(code, field, evidence, advice, level="复核"):
            findings.append(dict(code=code, level=level, node=nid, shot=sid,
                                 time=[start, end], field=field, evidence=evidence, advice=advice))

        def edit(field, old, new):
            edits.append(dict(field=field, before=old, after=new))

        style_text = direction.get("style", "")
        if re.search(r"超写实|真人实拍|细微毛孔|毛孔质感|实拍写实", style_text) and re.search(r"3D国漫|国漫|皮克斯|二次元|卡通渲染|毛毡|粘土", style_text):
            flag("STYLE_CONFLICT", "style", style_text,
                 "画风词左右互搏（写实与风格化并存），请锁定唯一画风。", "冲突")

        meta_pattern = r"公开预检|模块状态|冲突裁决|未提供图号|中文生图提示词|资产图顺序"
        for meta_key, meta_val in (("style", style_text), (path+".scene", info.get("scene","")),
                                   (path+".limits", info.get("limits",""))):
            hit = re.search(meta_pattern, meta_val)
            if hit:
                flag("META_POLLUTION", meta_key, hit.group(0),
                     "移除给人看的文档元信息或生图说明，只保留视频模型可执行指令。", "冲突")
        has_cast = any(k.startswith("C") for sh in node["shots"] for k in sh["assets"])
        if has_cast and re.search(r"无人物空场|无人空场", info.get("scene","")):
            flag("META_POLLUTION", path+".scene", "无人物空场",
                 "本节点有角色出场，移除从文生图带入的“无人物空场”描述。", "冲突")

        events = info.get("audio_events", [])
        if re.search(r"^(?:全段|全程)?(?:无配乐|不配乐|无背景音乐|无音乐)[。！]?$|(?:全段|全程)(?:无配乐|不配乐|无背景音乐|无音乐)(?:[，。；！]|$)", info["sound"]):
            kept = [e for e in events if e["layer"] != "music"]
            if len(kept) != len(events):
                flag("MUSIC", path+".audio_events", info["sound"], "按无配乐指令移除音乐事件，保留拟音和底声。", "冲突")
                edit(path+".audio_events", events, kept)
                target["audio_events"] = deepcopy(kept)

        for line, part in parts:
            start, end = part["start"], part["end"]
            count = len(re.findall(r"[\u3400-\u9fff]", part["text"]))
            if count > 5*(end-start):
                flag("PACE", "speech-ledger."+line["id"], f"{count} 个汉字，{end-start:.2f} 秒",
                     "先试读，再移动停顿或拆节点；不截断原句。")
            if line["channel"] == "dialogue" and (end - start) < 1.8 and count >= 6:
                flag("SHORT_SHOT", "speech-ledger."+line["id"], f"{count} 字塞入 {end-start:.2f} 秒",
                     "单段对白短于 1.8 秒且字数偏密易吞字或口型漂移，建议合并镜号或放宽至 ≥2.5 秒。")
        start = 0
        for idx, step in enumerate(info["timeline"]):
            sid, end = step["shot"], step["end"]
            sh = shots[sid]
            out = target["timeline"][idx]
            key = f"{path}.timeline[{idx}]"
            cast = [k for k in sh["assets"] if k.startswith("C")]
            visible = [k for k in node["refs"] if k == sid]
            for actor in cast:
                if actor not in node["refs"] and not visible:
                    flag("IDENTITY", key, actor, "缺直接角色或本镜入景参考，核对身份母版和服装版本。")
            for scene in (k for k in sh["assets"] if k.startswith("S")):
                if scene not in node["refs"] and not visible:
                    flag("SPACE", key, scene, "缺空景和本镜入景参考，补同版空间、固定地标与光向。")
            move = step.get("move")
            if move and not re.search("随后|先|再|转为|最后|结束|停稳",step["camera"]) and re.search(r"^(?:全程)?(?:固定机位|固定镜头|锁机|全程静止)$|(?:全程固定|中景固定|近景固定|远景固定|全景固定)$", step["camera"]):
                flag("CAMERA", key+".move", step["camera"]+" / "+move["path"],
                     "候选保留固定机位，动作由人物完成；若移动有叙事作用，改机位描述。","冲突")
                edit(key+".move", move, None)
                del out["move"]
            motion = step["camera"]+" "+(move or {}).get("path","")
            if len(set(re.findall("环绕|推近|后拉|甩摇|升降|横移|变焦|穿越",motion))) >= 3:
                flag("MOTION",key+".camera",motion,"保留一个主运动，把剩余动作拆到下一拍。")
            speakers = {l.get("character") for l,p in parts if l["channel"] == "dialogue"
                        and seconds(p["start"]) < seconds(end) and seconds(p["end"]) > seconds(start)}
            for actor,note in step.get("acting",{}).items():
                if actor not in speakers and re.search(r"开口|说话|喊出|跟读|念出|接话",note) and not re.search(r"不[再要]?开口|不开口|禁止|不说话|不跟读|没有开口|想开口",note):
                    flag("LIPS",key+".acting."+actor,note,"账本本拍无此人对白，改用眼神或重心回应，核对是否为无声表演。")
                if actor in speakers and re.search(r"全程闭口|全程沉默|全程不说话",note):
                    flag("MUTE",key+".acting."+actor,note,"按台词账本保留发声窗口，只在其余时间闭口。","冲突")
            action = step["action"]
            for actor in cast:
                if actor in speakers and re.search("全程闭口|全程沉默|全程不说话",direction["assets"].get(actor,"")):
                    flag("MUTE", "assets."+actor, direction["assets"][actor],
                         "全局角色描述与对白冲突，改为仅在指定话轮发声。","冲突")
            if len(cast) > 1 and re.search("全员同时开口|所有人同时说话|众人齐声", action) and len(speakers)<len(cast):
                flag("CHORUS",key+".action",action,"先核对群声安排与逐人话轮，未发言者保持自然反应。")
            if re.search("突然换脸|瞬间换装|变成另一个人",action):
                flag("APPEARANCE",key+".action",action,"核对是否为有意变装；锁定未变化的五官、比例和服装版本。")
            if re.search("突然换景|瞬移到|背景突变|光源反转",action):
                flag("GEOGRAPHY",key+".action",action,"核对空间是否连通；换场应标新镜和地标，保留有意的时空跳切。")
            locks = {}
            for prop in (k for k in sh["assets"] if k.startswith("P")):
                source = direction["assets"].get(prop,"")
                for actor,hand,verb in re.findall(r"(C\d+)\s*([左右]手)始终(握柄|托底|持杯|握住)",source):
                    locks.setdefault((actor,verb),set()).add(hand)
                if prop not in node["refs"] and not visible:
                    flag("PROP",key,prop,"补已审道具或入景参考，标明数量、位置和持握点。")
            if len([k for k in sh["assets"] if k.startswith("P")]) == 1:
                for (actor,verb),hands in locks.items():
                    if len(hands)!=1:
                        continue
                    hand = next(iter(hands))
                    wrong = "左手" if hand=="右手" else "右手"
                    pattern = rf"(^|[，。；])({actor}\s*){wrong}(仍)?{verb}"
                    fixed = re.sub(pattern,lambda m:m[1]+m[2]+hand+(m[3] or "")+verb,out["action"])
                    if fixed != out["action"]:
                        flag("HAND",key+".action",action,f"按道具设定恢复 {actor} {hand}{verb}。","冲突")
                        edit(key+".action",out["action"],fixed)
                        out["action"] = fixed
            if re.search("递给|交到|接过|交接|抢过",action) and len(cast)>1 and not re.search("[左右]手",action):
                flag("CONTACT",key+".action",action,"明确发起人、接收人、左右手、承重时刻和松手条件。")
            if re.search("凭空出现|突然多出|一分为二|瞬间消失",action):
                flag("OBJECT",key+".action",action,"确认是否有意特效；否则补物件来源、遮挡与离画路径。")
            scale_text = (step.get("scale","") + " " + step.get("camera",""))
            micro_text = action + " " + " ".join(step.get("acting",{}).values())
            if re.search(r"大远景|远景|背影", scale_text) and re.search(r"眼睫|睫毛|瞳孔|毛孔|喉结|耳尖", micro_text):
                flag("SCALE_MICRO", key+".action", scale_text.strip(),
                     "远景/背影不宜堆砌眼睫、喉结等微观生理词，以免模型擅自推近破坏景别；微观表演留给近景/特写。")
            start = end
    return findings, edits, candidate
