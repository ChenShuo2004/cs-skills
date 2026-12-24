"""Read the existing production files. Never trigger media generation or send files."""
import base64
import hashlib
import io
import json
import re
from html import escape
from pathlib import Path
from tempfile import TemporaryDirectory

from asset_plan import inspect
from check_shot_plan import require, ids, seconds
from compile_video import compile_pack, direct_step
from film_review import pending
from project import local, load, digest

STAGES = dict(zip("ABCDPE", ["需求", "剧本", "美术", "静态分镜", "动态预演", "成片"]))
STATES = ["待确认", "已确认范围", "修改中", "内部复核", "客户复审", "已关闭"]
TYPES = ["制作错误", "常规调整", "已确认资产返工", "重大需求变更"]


def fingerprint(obj):
    return hashlib.sha256(json.dumps(obj, sort_keys=True, ensure_ascii=False).encode()).hexdigest()


def prepare(root, draft):
    plan, manifest, direction, ledger, book = [
        load(root / (key + ".json")) for key in
        ("shot-plan", "asset-manifest", "video-direction", "speech-ledger", "delivery")]
    pack = compile_pack(plan, manifest, direction, ledger, draft=draft)
    report = inspect(plan, manifest)
    assets = {a["id"]: a for a in manifest["assets"]}
    public = ids(book["public_assets"], "外发资产")
    require(public <= assets.keys(), "外发资产未登记")
    require(set(book["nodes"]) == set(direction["nodes"]), "交付节点与导演稿不一致")
    affected, warnings, signatures = {}, [], {}
    require(book["version"].strip() and book["title"].strip(), "缺项目名称或版本")
    for key, a in assets.items():
        files = [a.get(k) for k in ("file", "video_ref_file") if a.get(k)]
        signatures[key] = fingerprint([a["version"], [digest(Path(p)) if Path(p).is_file() else None for p in files]])
        if report["assets"][key] == "可复用" and a.get("approval_hash") != signatures[key]:
            warnings.append(key+" 缺本版文件签核或文件已变更")
            report["assets"][key] = "签核待复查"
    from graphlib import TopologicalSorter
    closure = {}
    for k in TopologicalSorter({k:a["depends_on"] for k,a in assets.items()}).static_order():
        parents = assets[k]["depends_on"]
        closure[k] = {k}.union(*(closure[x] for x in parents))
        if report["assets"][k] == "可复用" and any(report["assets"][x] != "可复用" for x in parents):
            report["assets"][k] = "上游待复查"
    for c in book["confirmations"]:
        require(c["stage"] in STAGES and all(c[k].strip() for k in ("version","date","by","quote")), "缺确认凭据")
    results = {}
    for n, prompt in zip(plan["nodes"], pack["nodes"]):
        key = n["id"]
        meta, info = book["nodes"][key], direction["nodes"][key]
        level, maps = meta["level"], meta.get("maps", [])
        require(level in ("L1","L2","L3","L4"), key+" 移动等级无效")
        needs = (level != "L1" or len(n["shots"]) > 1 or prompt["duration"] > 20
                 or info.get("requires_map") or any(t.get("move") for t in info["timeline"]))
        require(len(maps) >= (2 if level == "L4" else int(bool(needs))), key+" 缺阶段移动图")
        map_ids = ids([m["id"] for m in maps], key+" 地图")
        require(map_ids == {x for x in n["refs"] if x.startswith("D")}, key+" 地图与挂载不符")
        pos = 0
        for m in maps:
            require(pos < seconds(m["end"]) and m["note"].strip(), key+" 移动图时段无效")
            pos = seconds(m["end"])
        require(not maps or pos == prompt["duration"], key+" 移动图未覆盖整条")
        used = set(n["refs"])
        for sh in n["shots"]:
            sid = sh["id"]
            board = sid if any(x.startswith("C") for x in sh["assets"]) else next(
                (x for x in sh["assets"] if x.startswith("S")), None)
            require(board in assets and (board != sid or sid in n["refs"] or sh.get("board") is True),
                    str(sid)+" 未绑定分镜图，非挂载图请设 board=true 并更新资产清单")
            used.update(sh["assets"]+[board])
            affected[sid] = [key]
            sh["_board"] = board
        used = set().union(*(closure[a] for a in used))
        for x in used | {key}:
            affected.setdefault(x, [])
            if key not in affected[x]:
                affected[x].append(key)
        sig = fingerprint([n, maps, level, prompt["aspect"], prompt["prompt"], {a: signatures[a] for a in sorted(used)}])
        sample = meta.get("sample")
        status = "待回填视频"
        if sample:
            path = local(root, sample["file"])
            if not path.is_file() or sample["signature"] != sig or sample["sha256"] != digest(path):
                status = "素材、提示词或视频变化，重新审片"
                warnings.append(key+" "+status)
            else:
                status = sample["version"]+" · "+sample["review"]
        results[key] = dict(signature=sig, status=status, assets=sorted(used))
    ids([r["id"] for r in book["rounds"]], "轮次")
    ids([i["id"] for r in book["rounds"] for i in r["items"]], "修改项")
    for r in book["rounds"]:
        require(re.fullmatch(r"R[0-9]+", r["id"]) and r["stage"] in STAGES and r["items"] and r["source"], "轮次无效")
        for item in r["items"]:
            require(item["target"] in affected and item["state"] in STATES and item["type"] in TYPES
                    and all(item[k].strip() for k in ("request","change","owner")), item["id"]+" 修改项无效")
            require(item["state"] != "已关闭" or item.get("evidence","").strip(), "关闭缺少客户凭据")
            for k in ("before","after"):
                require(k not in item or item[k] in assets, "对照图未登记")
    if not draft:
        for r in book["rounds"]:
            for item in r["items"]:
                for k in ("before", "after"):
                    if k in item:
                        require(report["assets"][item[k]] == "可复用", "对照图未获确认")
    if book.get("review"):
        warnings.extend(pending(root, book["review"]))
    for k in affected.keys() & assets.keys():
        if report["assets"][k] != "可复用":
            warnings.append(k+" "+report["assets"][k])
    require(draft or not warnings, "；".join(warnings))
    report["affected_shots"] = {}
    for key in affected:
        touched = []
        for n in plan["nodes"]:
            for sh in n["shots"]:
                deps = set(sh["assets"] + [sh["_board"]])
                deps = set().union(*(closure[a] for a in deps))
                if key == n["id"] or key == sh["id"] or key in deps:
                    touched.append(sh["id"])
        report["affected_shots"][key] = touched
    report.update(nodes=results, impact=affected, signatures=signatures, warnings=warnings)
    return plan, assets, direction, ledger, book, pack, report


def preview(path):
    from PIL import Image, ImageOps
    with Image.open(path) as im:
        img = ImageOps.exif_transpose(im).convert("RGB")
        img.thumbnail((1400, 1100))
        stream = io.BytesIO()
        img.save(stream, "JPEG", quality=89)
    return "data:image/jpeg;base64," + base64.b64encode(stream.getvalue()).decode()


CSS = """
@page{size:A4;margin:16mm 17mm 18mm;
 @bottom-left{content:"CS    /    DIRECTOR SERIES";color:#917354;font:9px Arial}
 @bottom-right{content:counter(page) "    /    " counter(pages);font:10px Arial}}
body{margin:0;font:14px/1.65 "PingFang SC",sans-serif;color:#332e2a;overflow-wrap:anywhere}
section+section{break-before:page}
header{border-top:4px solid #8b2720;padding:12px 0;color:#956639;letter-spacing:1px}
h1{font-size:28px;line-height:1.3;margin:12px 0 18px;color:#79201b}
h2{font-size:17px;border-bottom:1px solid #ddcebc;margin:18px 0 6px;padding-bottom:4px;color:#136866;break-after:avoid}
p{margin:6px 0;white-space:pre-wrap;orphans:2;widows:2}
article{break-inside:avoid;border:1px solid #dfd3c3;padding:12px;margin:10px 0}
article h2{margin-top:0}img{display:block;max-width:100%;max-height:61mm;margin:8px auto}
aside{background:#f8f1e5;padding:15px;border-left:3px solid #ba8949;margin:12px 0;white-space:pre-wrap}
small{color:#82552e}main{display:grid;grid-template-columns:1fr 1fr;gap:10px}
main article{margin:0}main img{max-height:43mm}
"""


def document(data, audience, draft, theme, revision=None):
    plan, assets, direction, ledger, book, pack, report = data
    internal = audience == "导演制作手册"
    label = "草案 · 待补或待审" if draft else "审阅版 · 待签认"
    html, md = [], []

    def add(tag, content):
        md.append({"h1":"# ", "h2":"## "}.get(tag, "") + str(content))
        html.append(f"<{tag}>{escape(str(content))}</{tag}>")

    def section(title):
        if html:
            html.append("</section>")
        html.append("<section>")
        add("header", f"{audience}　 /　{book['version']}　 /　{label}")
        add("h1", title)

    def picture(key):
        if report["assets"][key] != "可复用" or not (internal or key in book["public_assets"]):
            add("small", key+"　图像待补或未获展示许可")
            return
        uri = preview(assets[key]["file"])
        html.append(f'<img alt="{escape(key)}" src="{uri}">')
        md.append(f"![{key}]({uri})")

    def changes(r):
        section(book["title"]+"　/　"+r["id"])
        add("aside", STAGES[r["stage"]]+"修改确认　·　来源 "+r["source"]+"　·　"+book["terms"])
        for i in r["items"]:
            html.append("<article>")
            add("h2", "　".join([i["id"], i["target"], i["state"]]))
            add("p", "原意见　"+i["request"])
            add("p", "处理方案　"+i["change"])
            add("p", "涉及视频　"+"、".join(report["impact"][i["target"]]))
            if internal:
                add("p", "复查分镜　"+"、".join(report["affected_shots"][i["target"]]))
                add("small", i["type"]+"　/　"+i["owner"]+"　"+i.get("evidence",""))
            if "before" in i or "after" in i:
                html.append("<main>")
                for key, title in (("before","修改前"),("after","修改后")):
                    html.append("<div>")
                    add("small", title)
                    if key in i:
                        picture(i[key])
                    else:
                        add("p", "待补")
                    html.append("</div>")
                html.append("</main>")
            html.append("</article>")
        add("h2", "本轮确认")
        open_items = [i for i in r["items"] if i["state"] != "已关闭"]
        if open_items:
            add("p", "您好，请核对本轮尚待确认的内容。"+"；".join(i["change"] for i in open_items)
                +" 如有遗漏，请一并补充。涉及范围或工期变化的部分，确认后再安排。")
        else:
            add("p", "本轮事项均已记录确认结果，请留存本版。")
        add("p", "确认人 __________　日期 __________　补充意见 __________________")

    if revision:
        changes(revision)
    else:
        section(book["title"])
        add("aside", book["brief"])
        add("p", f"{plan['duration']} 秒　 /　{direction['aspect']}　 /　{len(plan['nodes'])} 条视频　 /　"
            f"{sum(len(n['shots']) for n in plan['nodes'])} 个分镜")
        add("h2", "视觉方向")
        add("p", direction["style"])
        add("h2", "完整台词与旁白")
        for line in ledger["lines"]:
            add("p", line["id"]+"　"+line["speaker"]+"　"+line["text"])
        add("h2", "全片分镜总表")
        for n in plan["nodes"]:
            add("p", n["id"]+"　"+book["nodes"][n["id"]]["title"]+"　｜　"+"　".join(
                f"{sh['id']}  {sh['start']}–{sh['end']}s" for sh in n["shots"]))
        add("h2", "确认与修改")
        add("p", book["terms"])
        for k, stage in STAGES.items():
            records = [c for c in book["confirmations"] if c["stage"] == k]
            add("p", stage+"　"+("、".join(c["version"]+" "+c["date"] for c in records) or "待确认"))
            if internal:
                for c in records:
                    add("small", c["by"]+"　"+c["quote"])
        section("角色、空间与道具")
        html.append("<main>")
        for k, a in assets.items():
            if a["kind"] in ("character","empty_scene","prop") and k in report["impact"]:
                html.append("<article>")
                add("h2", k+"　"+a["version"])
                picture(k)
                add("p", direction["assets"].get(k,k))
                html.append("</article>")
        html.append("</main>")
        previous = None
        for n, prompt in zip(plan["nodes"], pack["nodes"]):
            nid, shots = n["id"], n["shots"]
            meta, info = book["nodes"][nid], direction["nodes"][nid]
            origin = seconds(shots[0]["start"])
            section(nid+"　"+meta["title"])
            add("aside", f"{meta['level']}　 /　成片 {origin}–{shots[-1]['end']} 秒　 /　{info['scene']}")
            pos = 0
            for m in meta.get("maps",[]):
                html.append("<article>")
                add("h2", f"{m['id']}　调度 {pos}–{m['end']} 秒")
                picture(m["id"])
                add("p", m["note"])
                pos = m["end"]
                html.append("</article>")
            pos = 0
            for sh in shots:
                sid = sh["id"]
                a, b = seconds(sh["start"])-origin, seconds(sh["end"])-origin
                html.append("<article>")
                add("h2", f"{sid}　片内 {a}–{b} 秒　/　全片 {sh['start']}–{sh['end']} 秒")
                picture(sh["_board"])
                for step in info["timeline"]:
                    if step["shot"] == sid:
                        add("p", f"{pos}–{step['end']}s　"+direct_step(step,sh,previous))
                        previous, pos = sid, step["end"]
                for line in ledger["lines"]:
                    for part in line["parts"]:
                        if part["node"] == nid and a <= seconds(part["start"]) < b:
                            add("p", f"{part['start']}–{part['end']}s　{line['speaker']}　{part['text']}")
                if internal:
                    for state, text in (("in","接入"),("out","交出")):
                        add("small", text+"　"+" · ".join(k+" "+v for k,v in sh[state].items())+"  ")
                html.append("</article>")
            add("p", info["sound"])
            if internal:
                section(nid+"　执行与审片")
                add("aside", "MAGI-2　/　"+pack["status"]+"　/　"+report["nodes"][nid]["status"])
                for block in prompt["prompt"].split("\n\n"):
                    head, _, body = block.partition("\n")
                    add("h2", head)
                    add("p", body)
                for step in info["timeline"]:
                    if step.get("fallback"):
                        add("p", f"{step['shot']} 至 {step['end']} 秒　风险与备选　"+step["fallback"])
                if "edit" in prompt:
                    add("p", prompt["edit"])
        for r in book["rounds"]:
            changes(r)
        if not internal and not book["rounds"]:
            add("h2", "意见与确认")
        if internal:
            section("制作复核与交接")
            add("aside", "未挂接成片取证记录" if not book.get("review") else "已读取成片取证记录，仍需人工验收")
            for w in report["warnings"] + pack.get("risks",[]) + pack.get("prompt_review",[]):
                add("p", w if isinstance(w,str) else json.dumps(w,ensure_ascii=False))
            add("h2", "交付前核对")
            add("p", "逐条回看画面、原声、口型和前后接戏。核对修改凭据、客户书面验收、高清文件送达及归档。")
        add("p", "项目确认人 __________　日期 __________")
    css = CSS+"h1{color:"+theme["cover_title"]+"}header{color:"+theme["cover_org"]+"}"
    return "<!doctype html><meta charset=utf-8><style>"+css+"</style>"+"".join(html)+"</section>", "\n\n".join(md)+"\n"


def publish(root, out, draft, theme, export, chrome, contact=None):
    require(not out.exists(), "请使用未占用的版本目录")
    data = prepare(root, draft)
    book, pack, report = data[-3:]
    out.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=out.parent) as tmp:
        work = Path(tmp)/"books"
        work.mkdir()
        for name, obj in (("检查与影响",report),("内部提示词",pack)):
            (work/(name+".json")).write_text(json.dumps(obj,ensure_ascii=False,indent=2),encoding="utf8")
        jobs = [("客户创意确认册", None), ("导演制作手册", None)]
        jobs.extend(("修改确认单-"+r["id"], r) for r in book["rounds"])
        for name, revision in jobs:
            page, text = document(data,name,draft,theme,revision)
            html = work/(name+".html")
            html.write_text(page,encoding="utf8")
            (work/(name+".md")).write_text(text,encoding="utf8")
            export(html,work/(name+".pdf"),chrome)
            if contact:
                contact(work/(name+".pdf"),work/(name+"-总览.jpg"), 3 if not revision else 1)
        require(not out.exists(), "版本目录已存在")
        work.rename(out)
    print("已保存到",out)
