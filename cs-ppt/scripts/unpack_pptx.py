#!/usr/bin/env python3
"""
cs-ppt 旧 PPTX 一键解构与体检工具（零第三方依赖，纯 Python 标准库）

功能：
1. 解析任意 .pptx（OOXML ZIP），按真实幻灯片顺序提取：
   - 每页标题与正文段落
   - 原生表格（二维数组）
   - 演讲者备注（notesSlides）
   - 嵌入图片/媒体文件（可选导出到 --media-dir）
2. 自动生成结构诊断报告（字墙超标页、缺失结论标题页、缺失备注页、字数分布），
   直接为 cs-ppt `upgrade` 重构模式提供事实账本。
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path
from typing import Any

NS = {
    "p": "http://schemas.openxmlformats.org/presentationml/2006/main",
    "a": "http://schemas.openxmlformats.org/drawingml/2006/main",
    "r": "http://schemas.openxmlformats.org/officeDocument/2006/relationships",
    "rel": "http://schemas.openxmlformats.org/package/2006/relationships",
}


def _read_xml(zf: zipfile.ZipFile, member: str) -> ET.Element | None:
    try:
        return ET.fromstring(zf.read(member))
    except KeyError:
        return None


def _rel_map(zf: zipfile.ZipFile, rels_path: str) -> dict[str, str]:
    root = _read_xml(zf, rels_path)
    if root is None:
        return {}
    mapping: dict[str, str] = {}
    for rel in root.findall("rel:Relationship", NS):
        rid = rel.attrib.get("Id")
        target = rel.attrib.get("Target")
        if rid and target:
            mapping[rid] = target
    return mapping


def _resolve_target(base_dir: str, target: str) -> str:
    combined = Path(base_dir) / target
    parts: list[str] = []
    for part in combined.parts:
        if part in ("", "."):
            continue
        if part == "..":
            if parts:
                parts.pop()
        else:
            parts.append(part)
    return "/".join(parts)


def _extract_paragraphs(elem: ET.Element) -> list[str]:
    paras: list[str] = []
    for p in elem.findall(".//a:p", NS):
        runs = [t.text for t in p.findall(".//a:t", NS) if t.text]
        line = "".join(runs).strip()
        if line:
            paras.append(line)
    return paras


def _extract_tables(slide_root: ET.Element) -> list[list[list[str]]]:
    tables: list[list[list[str]]] = []
    for tbl in slide_root.findall(".//a:tbl", NS):
        rows: list[list[str]] = []
        for tr in tbl.findall("a:tr", NS):
            cells: list[str] = []
            for tc in tr.findall("a:tc", NS):
                text = " / ".join(_extract_paragraphs(tc))
                cells.append(text)
            if any(c.strip() for c in cells):
                rows.append(cells)
        if rows:
            tables.append(rows)
    return tables


def _extract_slide_order(zf: zipfile.ZipFile) -> list[str]:
    pres = _read_xml(zf, "ppt/presentation.xml")
    rels = _rel_map(zf, "ppt/_rels/presentation.xml.rels")
    ordered: list[str] = []
    if pres is not None:
        for sld_id in pres.findall(".//p:sldIdLst/p:sldId", NS):
            rid = sld_id.attrib.get(f"{{{NS['r']}}}id")
            if rid and rid in rels:
                ordered.append(_resolve_target("ppt", rels[rid]))
    if ordered:
        return ordered
    # 兜底按数字顺序扫描 ppt/slides/slideN.xml
    candidates = [n for n in zf.namelist() if re.fullmatch(r"ppt/slides/slide\d+\.xml", n)]
    candidates.sort(key=lambda s: int(re.search(r"slide(\d+)\.xml", s).group(1)))
    return candidates


def unpack_pptx(pptx_path: Path, media_dir: Path | None = None) -> dict[str, Any]:
    if not pptx_path.exists():
        raise FileNotFoundError(f"找不到 PPTX 文件: {pptx_path}")

    extracted_media: list[str] = []
    slides_out: list[dict[str, Any]] = []

    with zipfile.ZipFile(pptx_path, "r") as zf:
        if media_dir is not None:
            media_dir.mkdir(parents=True, exist_ok=True)
            for name in sorted(zf.namelist()):
                if name.startswith("ppt/media/") and not name.endswith("/"):
                    out_file = media_dir / Path(name).name
                    out_file.write_bytes(zf.read(name))
                    extracted_media.append(str(out_file))

        slide_files = _extract_slide_order(zf)
        for idx, slide_member in enumerate(slide_files, start=1):
            root = _read_xml(zf, slide_member)
            if root is None:
                continue

            title = ""
            body_lines: list[str] = []
            candidates: list[tuple[int, int, str]] = []  # (max_sz, order, text)
            for order, sp in enumerate(root.findall(".//p:sp", NS)):
                ph = sp.find(".//p:ph", NS)
                ph_type = ph.attrib.get("type", "") if ph is not None else ""
                lines = _extract_paragraphs(sp)
                if not lines:
                    continue
                if ph_type in ("title", "ctrTitle") and not title:
                    title = " ".join(lines)
                else:
                    sizes = [
                        int(rpr.attrib["sz"])
                        for rpr in sp.findall(".//a:rPr", NS)
                        if rpr.attrib.get("sz", "").isdigit()
                    ]
                    max_sz = max(sizes) if sizes else 0
                    candidates.append((max_sz, order, " ".join(lines)))
                    body_lines.extend(lines)

            if not title and candidates:
                # 无系统标题占位符时，选取字号最大的文本框作为主标题（适配自由排版商业 PPT）
                best = max(candidates, key=lambda c: (c[0], -c[1]))
                title = best[2]
                if title in body_lines:
                    body_lines.remove(title)

            tables = _extract_tables(root)

            # 提取演讲者备注与本页引用图片
            slide_name = Path(slide_member).name
            slide_rels = _rel_map(zf, f"ppt/slides/_rels/{slide_name}.rels")
            notes_lines: list[str] = []
            images: list[str] = []
            for target in slide_rels.values():
                resolved = _resolve_target("ppt/slides", target)
                if "notesSlides/" in resolved:
                    nroot = _read_xml(zf, resolved)
                    if nroot is not None:
                        for sp in nroot.findall(".//p:sp", NS):
                            ph = sp.find(".//p:ph", NS)
                            if ph is not None and ph.attrib.get("type") == "sldNum":
                                continue
                            notes_lines.extend(_extract_paragraphs(sp))
                elif resolved.startswith("ppt/media/"):
                    images.append(Path(resolved).name)

            all_text = " ".join([title] + body_lines)
            char_count = len(re.sub(r"\s+", "", all_text))

            issues: list[str] = []
            if not title.strip():
                issues.append("缺少明确标题")
            elif len(title.strip()) <= 6 and not any(ch.isdigit() for ch in title):
                issues.append("标题偏章节化（建议改写为带结论的 Action Title）")
            if char_count > 180:
                issues.append(f"疑似字墙（{char_count} 字，建议拆页或转表格/图表）")
            if not notes_lines:
                issues.append("缺少演讲者备注")

            slides_out.append(
                {
                    "index": idx,
                    "source": slide_member,
                    "title": title,
                    "body": body_lines,
                    "tables": tables,
                    "notes": "\n".join(notes_lines),
                    "images": sorted(set(images)),
                    "char_count": char_count,
                    "issues": issues,
                }
            )

    dense_slides = [s["index"] for s in slides_out if s["char_count"] > 180]
    missing_notes = [s["index"] for s in slides_out if not s["notes"].strip()]
    return {
        "source_file": str(pptx_path),
        "slide_count": len(slides_out),
        "extracted_media": extracted_media,
        "summary": {
            "total_chars": sum(s["char_count"] for s in slides_out),
            "dense_wall_slides": dense_slides,
            "missing_notes_slides": missing_notes,
            "table_count": sum(len(s["tables"]) for s in slides_out),
        },
        "slides": slides_out,
    }


def render_markdown_report(report: dict[str, Any]) -> str:
    lines = [
        f"# PPTX 解构与体检报告：{Path(report['source_file']).name}",
        "",
        f"- **总页数**：{report['slide_count']} 页",
        f"- **总字数**：{report['summary']['total_chars']} 字",
        f"- **表格数量**：{report['summary']['table_count']} 个",
        f"- **疑似字墙页（>180字）**：{report['summary']['dense_wall_slides'] or '无'}",
        f"- **缺少备注页**：{report['summary']['missing_notes_slides'] or '无'}",
        "",
        "---",
        "",
    ]
    for s in report["slides"]:
        lines.append(f"## Slide {s['index']:02d}｜{s['title'] or '（无标题）'}")
        lines.append(f"- **字数**：{s['char_count']}｜**图片**：{', '.join(s['images']) or '无'}｜**体检提示**：{'；'.join(s['issues']) or '正常'}")
        if s["body"]:
            lines.append("- **正文要点**：")
            for b in s["body"]:
                lines.append(f"  - {b}")
        if s["tables"]:
            lines.append(f"- **表格**：共 {len(s['tables'])} 个")
            for t_idx, tbl in enumerate(s["tables"], 1):
                lines.append(f"  - Table {t_idx}: {len(tbl)} 行 × {max(len(r) for r in tbl)} 列")
        if s["notes"]:
            lines.append(f"- **演讲者备注**：{s['notes']}")
        lines.append("")
    return "\n".join(lines).rstrip() + "\n"


def main() -> int:
    parser = argparse.ArgumentParser(description="解构旧 .pptx 文件并输出体检报告（零第三方依赖）")
    parser.add_argument("pptx", type=Path, help="输入 .pptx 文件路径")
    parser.add_argument("--json", dest="json_out", type=Path, help="输出 JSON 路径")
    parser.add_argument("--md", dest="md_out", type=Path, help="输出 Markdown 报告路径")
    parser.add_argument("--media-dir", type=Path, help="提取嵌入图片到指定目录")
    args = parser.parse_args()

    report = unpack_pptx(args.pptx, media_dir=args.media_dir)
    if args.json_out:
        args.json_out.parent.mkdir(parents=True, exist_ok=True)
        args.json_out.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    if args.md_out:
        args.md_out.parent.mkdir(parents=True, exist_ok=True)
        args.md_out.write_text(render_markdown_report(report), encoding="utf-8")
    if not args.json_out and not args.md_out:
        print(render_markdown_report(report))
    else:
        print(f"OK: unpacked {report['slide_count']} slides from {args.pptx.name}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
