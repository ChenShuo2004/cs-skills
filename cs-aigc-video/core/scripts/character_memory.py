"""Replay project-local cast continuity in shot order without mutating inputs."""
from check_shot_plan import require

LABELS = {"outfit":"服装", "voice":"声线", "position":"位置", "gaze":"视线",
          "emotion":"情绪", "left":"左手", "right":"右手", "pose":"姿态"}


def text(value):
    require(isinstance(value, str) and value.strip(), "角色记忆值须为非空文本")
    return value.strip()


def state_line(state):
    return "，".join(f"{label}：{state[k]}" for k,label in LABELS.items() if k in state)


def replay(plan, direction, ledger):
    if "character_memory" not in direction:
        return {}, []
    memory = direction["character_memory"]
    profiles, changes = memory["profiles"], memory.get("shots", {})
    require(isinstance(profiles,dict) and isinstance(changes,dict), "角色档案与镜头记录须为对象")
    exclusive = memory.get("exclusive_props", [])
    require(isinstance(exclusive,list) and all(isinstance(k,str) and k.startswith("P") for k in exclusive),
            "exclusive_props 须列出独占道具编号")
    state, last_seen, history, risks = {}, {}, {}, []
    all_shots = {s["id"] for n in plan["nodes"] for s in n["shots"]}
    require(not changes.keys()-all_shots, f"未知镜号 {changes.keys()-all_shots}")
    lines = {l["id"]:l for l in ledger["lines"]}
    for node in plan["nodes"]:
        nid = node["id"]
        history[nid] = {}
        base = node["shots"][0]["start"]
        for shot in node["shots"]:
            sid = shot["id"]
            cast = [c for c in shot["assets"] if c.startswith("C")]
            delta = changes.get(sid, {})
            require(isinstance(delta,dict) and not delta.keys()-set(cast), f"{sid} 有未出场角色的状态记录")
            frame = history[nid][sid] = {}
            for cid in cast:
                require(cid in profiles, f"{sid} 缺少 {cid} 角色档案")
                profile = profiles[cid]
                name, identity = text(profile["name"]), text(profile["identity"])
                pid = text(profile.get("person", cid))
                require(all(r["person"] != pid for r in frame.values()), f"{sid} 同一人物重复出场 {pid}")
                initial = profile["initial"]
                require(isinstance(initial,dict) and {"outfit","voice"} <= initial.keys() <= LABELS.keys(),
                        f"{cid} 初始状态须含服装与声线，字段须来自状态表")
                old = state.get(pid, {k:text(v) for k,v in initial.items()})
                patch = delta.get(cid,{})
                require(isinstance(patch,dict) and patch.keys() <= {"start","end","reason"},f"{sid} {cid} 未知变更字段")
                reason = text(patch["reason"]) if "reason" in patch else ""

                def conflict(code, evidence, advice):
                    risks.append(dict(code=code,level="冲突",node=nid,shot=sid,
                        time=[shot["start"]-base,shot["end"]-base],
                        field=f"character_memory.shots.{sid}.{cid}",evidence=evidence,advice=advice))

                previous = last_seen.get(pid)
                if previous and previous["identity"] != identity:
                    conflict("FACE_ID",identity,"同一人物的固定辨识特征不一致，请核对母版。")
                if previous and previous["name"] != name:
                    conflict("CAST_NAME",name,"同一人物沿用统一姓名，台词称谓放入 aliases。")
                current = old.copy()
                for part in ("start","end"):
                    values = patch.get(part,{})
                    require(isinstance(values,dict) and values.keys() <= LABELS.keys(),f"{sid} {cid} 未知状态字段")
                    for k,v in values.items():
                        v = text(v)
                        if k in current and current[k] != v and not reason and (
                                part == "start" or k in ("voice","outfit","left","right")):
                            conflict("CAST_JUMP",f"{LABELS[k]} {current[k]} → {v}",
                                     "恢复上一状态，或记录换装、走位、接触或时间跳跃依据。")
                        current[k] = v
                    if part == "start":
                        start = current.copy()
                finish = current
                if previous and previous["asset"] != cid and start["outfit"] != initial["outfit"]:
                    conflict("CAST_OUTFIT",start["outfit"],"新造型资产与入镜服装不符，明确填写 start.outfit。")
                if previous and previous["asset"] != cid and not reason:
                    conflict("CAST_VARIANT",cid,"更换角色母版须注明剧情依据和服装版本。")
                aliases = profile.get("aliases",[])
                require(isinstance(aliases,list),f"{cid} aliases 须为列表")
                for lid in shot["lines"]:
                    line = lines[lid]
                    if line.get("character") == cid and line["speaker"] not in [name,*aliases]:
                        conflict("CAST_SPEAKER",f"{lid} {line['speaker']} / {name}","核对原稿说话人与角色编号，禁止交换台词。")
                for hand in ("left","right"):
                    for value in (start.get(hand),finish.get(hand)):
                        if value and value.startswith("P") and value.split(":")[0] not in shot["assets"]:
                            conflict("CAST_PROP",value,"持有道具缺少镜内资产引用，或离场前未交还。")
                row = dict(person=pid,asset=cid,name=name,identity=identity,
                           previous=previous["shot"] if previous else None,
                           shot=sid,start=start,end=finish,reason=reason)
                state[pid], last_seen[pid], frame[cid] = finish,row,row
            for phase in ("start", "end"):
                owners = {}
                snapshot = {**state, **{r["person"]:r[phase] for r in frame.values()}}
                for person, props in snapshot.items():
                    for hand in ("left", "right"):
                        prop = props.get(hand, "").split(":")[0]
                        if prop in exclusive:
                            owners.setdefault(prop,set()).add(person)
                for prop, people in owners.items():
                    if len(people)>1:
                        risks.append(dict(code="PROP_OWNER",level="冲突",node=nid,shot=sid,
                            time=[shot["start"]-base,shot["end"]-base],
                            field=f"character_memory.shots.{sid}.{phase}",
                            evidence=f"{prop} 同时由 {sorted(people)} 持有",
                            advice="检查前持有人是否松手；共同承重的物件不要声明为独占。"))
    return history, risks


def describe(frame):
    lines = []
    for cid,row in frame.items():
        change = {k:v for k,v in row["end"].items() if row["start"].get(k)!=v}
        line = f"{cid} {row['name']}（{row['identity']}）起始 {state_line(row['start'])}"
        if change:
            line += "；落点 " + state_line(change)
        lines.append(line)
    return " / ".join(lines)


if __name__ == "__main__":
    import argparse
    import json
    from pathlib import Path

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("project", type=Path)
    parser.add_argument("--memory", type=Path)
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    try:
        plan, direction, ledger = [json.loads((args.project/(key+".json")).read_text(encoding="utf-8"))
                                   for key in ("shot-plan","video-direction","speech-ledger")]
        if args.memory:
            direction["character_memory"] = json.loads(args.memory.read_text(encoding="utf-8"))
        require("character_memory" in direction, "请提供角色档案 --memory")
        history, risks = replay(plan,direction,ledger)
        print(json.dumps(dict(history=history,risks=risks),ensure_ascii=False,indent=2))
        if risks:
            raise SystemExit(1)
        if args.out:
            with args.out.open("x",encoding="utf-8") as out:
                print(json.dumps(direction,ensure_ascii=False,indent=2),file=out)
    except (ValueError,KeyError,TypeError,AttributeError,OSError) as exc:
        parser.error(str(exc))
