"""Export a text-only rehearsal manual from a generic compiled project."""
import argparse
import html
import json
import tempfile
from pathlib import Path

from export_pdf_bible import export_pdf
from project import digest, load, local, require, scan


def build(root):
    root = root.resolve()
    cfg, rows, _, _ = scan(root)
    require(rows["prompts"]["status"] == "已确认", "先确认正式提示词")
    stage = next(s for s in cfg["stages"] if s["id"] == "manual")
    require(stage.get("check") == "manual", "仅适用于通用文字手册")
    outputs = {Path(f).suffix: local(root, f) for f in rows["manual"]["files"]}
    require(set(outputs) == {".json",".pdf",".html",".md"} and len(stage["files"]) == 4
            and outputs[".json"] == root/"project-bible.json", "手册文件配置错误")
    require(not any(p.exists() for p in outputs.values()), "先归档旧版手册和索引，勿覆盖")
    sources = ["script.md", "director.md", "video-prompts.json"]
    hashes = {f:digest(local(root,f)) for f in sources}
    title = f"{cfg['name']} · {cfg['version']} · 文字制作手册"
    parts = [("连续剧本", (root/"script.md").read_text(encoding="utf-8")),
             ("导演调度", (root/"director.md").read_text(encoding="utf-8"))]
    for n in load(root/"video-prompts.json")["nodes"]:
        text = n["prompt"]
        if n.get("edit"):
            text += "\n\n后期执行（不输入生成模型）\n" + n["edit"]
        parts.append((f"{n['id']} · {n['duration']} 秒", text))
    md = "# "+title+"\n\n"+"\n\n".join(f"## {k}\n\n{v}" for k,v in parts)
    page = """<!doctype html><html lang="zh"><meta charset="utf-8"><style>
@page{size:A4;margin:20mm}body{max-width:46em;margin:auto;font:15px/1.8 sans-serif;color:#19333a}
h1{font-size:24px;border-bottom:3px solid #26776f}h2{font-size:19px;color:#26776f;break-after:avoid}
section+section{break-before:page}div{white-space:pre-wrap;overflow-wrap:anywhere}
</style><body><h1>""" + html.escape(title) + "</h1>"
    page += "".join(f"<section><h2>{html.escape(k)}</h2><div>{html.escape(v)}</div></section>"
                    for k,v in parts) + "</body></html>"
    with tempfile.TemporaryDirectory() as tmp:
        src = Path(tmp)/"manual.html"
        src.write_text(page,encoding="utf-8")
        pdf = src.with_suffix(".pdf")
        export_pdf(src,pdf,None)
        for ext,data in [(".md",md.encode()),(".html",page.encode()),(".pdf",pdf.read_bytes())]:
            p = outputs[ext]
            p.parent.mkdir(parents=True,exist_ok=True)
            with p.open("xb") as out:
                out.write(data)
            hashes[str(p.relative_to(root))] = digest(p)
    with outputs[".json"].open("x",encoding="utf-8") as out:
        json.dump(dict(format="text-manual-v1",files=hashes),out,indent=2,ensure_ascii=False)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("project",type=Path)
    build(cli.parse_args().project)
