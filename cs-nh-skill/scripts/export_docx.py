#!/usr/bin/env python3
"""将 Markdown 全流程 OUTPUT 制作手册一键导出为排版工整的 .docx Word 文档。

优先调用 macOS 原生 /usr/bin/textutil 转换带样式的 HTML；若运行环境无 textutil，自动降级为纯 Python 标准库 OOXML (.docx) 写入器。
零第三方依赖。
"""

from __future__ import annotations

import argparse
import html
import re
import shutil
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path
from typing import List


def markdown_to_styled_html(md_text: str, title: str) -> str:
    lines = md_text.splitlines()
    body: List[str] = []
    in_code = False
    code_buf: List[str] = []
    in_table = False
    table_rows: List[List[str]] = []
    in_list = False

    def flush_list() -> None:
        nonlocal in_list
        if in_list:
            body.append("</ul>")
            in_list = False

    def flush_table() -> None:
        nonlocal in_table, table_rows
        if not in_table:
            return
        body.append('<table border="1" cellspacing="0" cellpadding="6" style="border-collapse:collapse;width:100%;margin:10px 0;border-color:#D8CFC6;">')
        for r_idx, row in enumerate(table_rows):
            bg = "#F5EDE4" if r_idx == 0 else "#FFFFFF"
            tag = "th" if r_idx == 0 else "td"
            cells = "".join(f'<{tag} style="background:{bg};text-align:left;font-size:10.5pt;">{c}</{tag}>' for c in row)
            body.append(f"<tr>{cells}</tr>")
        body.append("</table>")
        in_table = False
        table_rows = []

    def inline_fmt(s: str) -> str:
        escaped = html.escape(s)
        escaped = escaped.replace("&lt;br&gt;", "<br/>")
        escaped = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", escaped)
        escaped = re.sub(r"`([^`]+)`", r'<span style="background:#F3EFEA;padding:1px 4px;font-family:Menlo,monospace;">\1</span>', escaped)
        escaped = re.sub(r"(【[^】]+】)", r'<b style="color:#8B261D;">\1</b>', escaped)
        escaped = re.sub(r"(@图(?:片)?\d+)", r'<b style="color:#9A5B13;">\1</b>', escaped)
        return escaped

    for raw in lines:
        stripped = raw.strip()
        if stripped.startswith("```"):
            flush_list()
            flush_table()
            if not in_code:
                in_code = True
                code_buf = []
            else:
                code_html = "<br/>".join(inline_fmt(c) for c in code_buf)
                body.append(
                    f'<div style="background:#FAF7F2;border:1px solid #E2D9CE;padding:10px 12px;margin:8px 0;font-size:10pt;line-height:1.55;">{code_html}</div>'
                )
                in_code = False
            continue

        if in_code:
            code_buf.append(raw)
            continue

        if stripped.startswith("|") and stripped.endswith("|"):
            flush_list()
            cells = [c.strip() for c in stripped.strip("|").split("|")]
            if all(re.match(r"^:?-+:?$", c) for c in cells if c):
                continue
            in_table = True
            table_rows.append([inline_fmt(c) for c in cells])
            continue
        else:
            flush_table()

        if not stripped or stripped == "---":
            flush_list()
            if stripped == "---":
                body.append('<hr style="border:none;border-top:1px solid #E0D8D0;margin:14px 0;"/>')
            continue

        if stripped.startswith("# "):
            flush_list()
            body.append(f'<h1 style="color:#6E1E16;font-size:18pt;border-bottom:2px solid #C89B54;padding-bottom:4px;margin-top:18px;">{inline_fmt(stripped[2:])}</h1>')
        elif stripped.startswith("## "):
            flush_list()
            body.append(f'<h2 style="color:#8B261D;font-size:13.5pt;margin-top:14px;margin-bottom:6px;">{inline_fmt(stripped[3:])}</h2>')
        elif stripped.startswith("### "):
            flush_list()
            body.append(f'<h3 style="color:#3D322C;font-size:11.5pt;margin-top:10px;margin-bottom:4px;">{inline_fmt(stripped[4:])}</h3>')
        elif stripped.startswith("> "):
            flush_list()
            body.append(
                f'<p style="background:#FDF8EE;border-left:4px solid #C89B54;padding:6px 10px;color:#5A4A3F;font-size:10pt;">{inline_fmt(stripped[2:])}</p>'
            )
        elif re.match(r"^([-*]|\d+\.)\s+", stripped):
            if not in_list:
                body.append('<ul style="margin:6px 0 6px 20px;line-height:1.6;">')
                in_list = True
            item_text = re.sub(r"^([-*]|\d+\.)\s+", "", stripped)
            body.append(f'<li style="font-size:10.5pt;">{inline_fmt(item_text)}</li>')
        else:
            flush_list()
            body.append(f'<p style="font-size:10.5pt;line-height:1.6;margin:4px 0;">{inline_fmt(raw)}</p>')

    flush_list()
    flush_table()

    return (
        "<!DOCTYPE html><html><head><meta charset='utf-8'/>"
        f"<title>{html.escape(title)}</title></head>"
        "<body style=\"font-family:'PingFang SC','Microsoft YaHei',sans-serif;color:#222222;\">"
        + "\n".join(body)
        + "</body></html>"
    )


def write_minimal_ooxml_docx(md_text: str, out_path: Path) -> None:
    """无 textutil 环境下的纯标准库 OOXML .docx 兜底生成器。"""
    paras: List[str] = []
    for line in md_text.splitlines():
        t = html.escape(line)
        if line.startswith("# "):
            paras.append(
                f'<w:p><w:pPr><w:pStyle w:val="Heading1"/></w:pPr><w:r><w:rPr><w:b/><w:sz w:val="32"/></w:rPr><w:t>{html.escape(line[2:])}</w:t></w:r></w:p>'
            )
        elif line.startswith("## "):
            paras.append(
                f'<w:p><w:r><w:rPr><w:b/><w:sz w:val="26"/></w:rPr><w:t>{html.escape(line[3:])}</w:t></w:r></w:p>'
            )
        else:
            paras.append(f'<w:p><w:r><w:t xml:space="preserve">{t}</w:t></w:r></w:p>')

    doc_xml = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
        f"<w:body>{''.join(paras)}<w:sectPr/></w:body></w:document>"
    )
    content_types = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
        '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
        '<Default Extension="xml" ContentType="application/xml"/>'
        '<Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/>'
        "</Types>"
    )
    rels = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/>'
        "</Relationships>"
    )
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(out_path, "w", zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("[Content_Types].xml", content_types)
        zf.writestr("_rels/.rels", rels)
        zf.writestr("word/document.xml", doc_xml)


def export_docx(md_path: Path, out_path: Path) -> str:
    md_text = md_path.read_text(encoding="utf-8")
    out_path.parent.mkdir(parents=True, exist_ok=True)

    textutil_bin = shutil.which("textutil")
    if textutil_bin:
        styled_html = markdown_to_styled_html(md_text, md_path.stem)
        with tempfile.TemporaryDirectory() as tmpdir:
            html_file = Path(tmpdir) / "handbook.html"
            html_file.write_text(styled_html, encoding="utf-8")
            subprocess.run(
                [textutil_bin, "-convert", "docx", "-inputencoding", "UTF-8", "-output", str(out_path), str(html_file)],
                check=True,
            )
        return "textutil"

    write_minimal_ooxml_docx(md_text, out_path)
    return "ooxml-fallback"


def main() -> int:
    parser = argparse.ArgumentParser(description="将 Markdown OUTPUT 制作手册导出为 .docx")
    parser.add_argument("markdown_file", help="输入 Markdown 文件路径")
    parser.add_argument("--out", required=True, help="输出 .docx 文件路径")
    args = parser.parse_args()

    md_path = Path(args.markdown_file)
    if not md_path.exists():
        print(f"[ERROR] 找不到输入文件：{md_path}", file=sys.stderr)
        return 2

    out_path = Path(args.out)
    engine = export_docx(md_path, out_path)
    print(f"[OK] 已导出 Word 制作手册：{out_path} (engine={engine}, size={out_path.stat().st_size} bytes)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
