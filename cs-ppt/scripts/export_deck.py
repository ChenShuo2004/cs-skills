#!/usr/bin/env python3
# /// script
# requires-python = ">=3.10"
# dependencies = ["playwright", "python-pptx", "pillow"]
# ///
"""CS PPT 一键打包与多格式导出器：单文件 Base64 HTML、2x Retina/Hybrid 可编辑层 PPTX（带演讲备注）、零边距 PDF 与宫格审阅图。"""
from __future__ import annotations

import argparse
import base64
from html.parser import HTMLParser
import json
import math
import mimetypes
from pathlib import Path
import re
import sys
from urllib.parse import unquote

sys.path.insert(0, str(Path(__file__).resolve().parent))
from deck_qa import (  # noqa: E402
    CSS_URL_RE,
    VOID_TAGS,
    find_local_browser,
    is_local_asset_ref,
    maybe_reexec_with_offline_uv,
)

ATTR_ASSET_RE = re.compile(
    r"""(\b(?:src|poster)\s*=\s*)(["'])([^"']+)\2""",
    flags=re.IGNORECASE,
)


class NotesExtractor(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.notes: list[str] = []
        self._in_slide = False
        self._slide_depth = 0
        self._depth = 0

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        tag_l = tag.lower()
        if tag_l in VOID_TAGS:
            return
        self._depth += 1
        attr_map = {k.lower(): (v or "") for k, v in attrs}
        classes = set(attr_map.get("class", "").split())
        if "slide" in classes and not self._in_slide:
            self._in_slide = True
            self._slide_depth = self._depth
            self.notes.append(attr_map.get("data-speak", "").strip())

    def handle_endtag(self, tag: str) -> None:
        if tag.lower() in VOID_TAGS:
            return
        if self._in_slide and self._depth == self._slide_depth:
            self._in_slide = False
        self._depth = max(0, self._depth - 1)


def parse_external_notes(notes_path: Path, expected_count: int) -> list[str]:
    text = notes_path.read_text(encoding="utf-8").strip()
    if notes_path.suffix.lower() == ".json":
        data = json.loads(text)
        if not isinstance(data, list):
            raise ValueError("JSON 讲稿文件必须是字符串数组")
        notes = [str(item).strip() for item in data]
    else:
        # 按 Markdown 二级/三级标题分段（如 ## P1 / ### Slide 1）
        blocks = re.split(r"(?m)^#{2,3}\s+.*$", text)
        notes = [b.strip() for b in blocks[1:] if b.strip()] if len(blocks) > 1 else [text]
    if len(notes) < expected_count:
        notes.extend([""] * (expected_count - len(notes)))
    return notes[:expected_count]


def extract_notes(html_path: Path, notes_path: Path | None = None) -> list[str]:
    parser = NotesExtractor()
    parser.feed(html_path.read_text(encoding="utf-8"))
    embedded = parser.notes
    if notes_path is None:
        return embedded
    override = parse_external_notes(notes_path, len(embedded))
    return [override[i] if override[i] else embedded[i] for i in range(len(embedded))]


def to_data_uri(file_path: Path) -> str:
    mime, _ = mimetypes.guess_type(file_path.name)
    if not mime:
        suffix = file_path.suffix.lower()
        mime = {
            ".svg": "image/svg+xml",
            ".webp": "image/webp",
            ".png": "image/png",
            ".jpg": "image/jpeg",
            ".jpeg": "image/jpeg",
            ".mp3": "audio/mpeg",
            ".wav": "audio/wav",
            ".woff2": "font/woff2",
        }.get(suffix, "application/octet-stream")
    encoded = base64.b64encode(file_path.read_bytes()).decode("ascii")
    return f"data:{mime};base64,{encoded}"


def bundle_single_file_html(html_path: Path, out_path: Path) -> dict:
    html_path = html_path.resolve()
    base_dir = html_path.parent
    raw = html_path.read_text(encoding="utf-8")
    inlined_count = 0

    def replace_ref(ref: str) -> str:
        nonlocal inlined_count
        if not is_local_asset_ref(ref):
            return ref
        clean = unquote(ref.split("?")[0].split("#")[0])
        candidate = (base_dir / clean).resolve()
        if candidate.is_file():
            inlined_count += 1
            return to_data_uri(candidate)
        return ref

    def repl_attr(match: re.Match[str]) -> str:
        prefix, quote, ref = match.group(1), match.group(2), match.group(3)
        return f"{prefix}{quote}{replace_ref(ref)}{quote}"

    def repl_css_url(match: re.Match[str]) -> str:
        ref = match.group(1)
        new_ref = replace_ref(ref)
        return f'url("{new_ref}")' if new_ref != ref else match.group(0)

    bundled = ATTR_ASSET_RE.sub(repl_attr, raw)
    bundled = CSS_URL_RE.sub(repl_css_url, bundled)

    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(bundled, encoding="utf-8")
    return {"bundled_html": str(out_path.resolve()), "inlined_assets": inlined_count}


def parse_rgb_hex(css_color: str) -> tuple[int, int, int]:
    m = re.match(r"rgba?\(\s*(\d+)\s*,\s*(\d+)\s*,\s*(\d+)", css_color or "")
    if m:
        return int(m.group(1)), int(m.group(2)), int(m.group(3))
    return (244, 246, 250)


def build_pptx_file(
    slide_pngs: list[Path],
    notes: list[str],
    out_pptx: Path,
    *,
    mode: str = "visual",
    text_layers: list[list[dict]] | None = None,
) -> Path:
    try:
        from pptx import Presentation
        from pptx.dml.color import RGBColor
        from pptx.enum.text import PP_ALIGN
        from pptx.util import Inches, Pt
    except ImportError as exc:
        raise RuntimeError("导出 .pptx 需要安装 python-pptx：pip install python-pptx") from exc

    prs = Presentation()
    prs.slide_width = Inches(13.333333)
    prs.slide_height = Inches(7.5)
    blank_layout = prs.slide_layouts[6]

    scale_x = 13.333333 / 1920.0
    scale_y = 7.5 / 1080.0

    for idx, png_path in enumerate(slide_pngs):
        slide = prs.slides.add_slide(blank_layout)
        slide.shapes.add_picture(
            str(png_path),
            Inches(0),
            Inches(0),
            width=prs.slide_width,
            height=prs.slide_height,
        )
        if mode == "hybrid" and text_layers and idx < len(text_layers):
            for box in text_layers[idx]:
                left = Inches(max(0.0, box["x"] * scale_x))
                top = Inches(max(0.0, box["y"] * scale_y))
                width = Inches(max(0.4, min(13.333333 - box["x"] * scale_x, (box["w"] + 12) * scale_x)))
                height = Inches(max(0.25, (box["h"] + 6) * scale_y))
                tb = slide.shapes.add_textbox(left, top, width, height)
                tf = tb.text_frame
                tf.word_wrap = True
                tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
                p = tf.paragraphs[0]
                align_map = {
                    "center": PP_ALIGN.CENTER,
                    "right": PP_ALIGN.RIGHT,
                    "justify": PP_ALIGN.JUSTIFY,
                }
                p.alignment = align_map.get(box.get("align", "left"), PP_ALIGN.LEFT)
                run = p.add_run()
                run.text = box["text"]
                # 1920px -> 960pt (13.333 in * 72 pt/in): 1px = 0.5pt
                run.font.size = Pt(max(8.0, round(box["fontSize"] * 0.5, 1)))
                run.font.bold = bool(box.get("bold", False))
                r, g, b = parse_rgb_hex(box.get("color", ""))
                run.font.color.rgb = RGBColor(r, g, b)
                run.font.name = "PingFang SC"

        if idx < len(notes) and notes[idx]:
            notes_slide = slide.notes_slide
            notes_slide.notes_text_frame.text = notes[idx]

    out_pptx.parent.mkdir(parents=True, exist_ok=True)
    prs.save(str(out_pptx))
    return out_pptx.resolve()


def build_contact_sheet(slide_pngs: list[Path], out_sheet: Path, *, cols: int = 2) -> Path:
    try:
        from PIL import Image
    except ImportError as exc:
        raise RuntimeError("生成宫格审阅图需要安装 Pillow：pip install pillow") from exc

    thumb_w, thumb_h = 960, 540
    pad = 24
    rows = max(1, math.ceil(len(slide_pngs) / cols))
    sheet_w = cols * thumb_w + (cols + 1) * pad
    sheet_h = rows * thumb_h + (rows + 1) * pad
    sheet = Image.new("RGB", (sheet_w, sheet_h), (24, 30, 38))

    for idx, png_path in enumerate(slide_pngs):
        img = Image.open(png_path).convert("RGB").resize((thumb_w, thumb_h), Image.Resampling.LANCZOS)
        r, c = divmod(idx, cols)
        sheet.paste(img, (pad + c * (thumb_w + pad), pad + r * (thumb_h + pad)))

    out_sheet.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(str(out_sheet), optimize=True)
    return out_sheet.resolve()


def export_visuals(
    html_path: Path,
    *,
    pptx_out: Path | None,
    pptx_mode: str,
    pdf_out: Path | None,
    slides_dir: Path | None,
    contact_sheet_out: Path | None,
    notes_path: Path | None,
    scale: int = 2,
) -> dict:
    try:
        from playwright.sync_api import sync_playwright
    except ImportError as exc:
        raise RuntimeError("导出 PDF/PPTX/图片需要安装 playwright：pip install playwright") from exc

    html_path = html_path.resolve()
    notes = extract_notes(html_path, notes_path)
    temp_dir: Path | None = None
    if slides_dir:
        out_slides_dir = slides_dir.resolve()
        out_slides_dir.mkdir(parents=True, exist_ok=True)
    else:
        import tempfile
        temp_dir = Path(tempfile.mkdtemp(prefix="cs-ppt-slides-"))
        out_slides_dir = temp_dir

    slide_pngs: list[Path] = []
    text_layers: list[list[dict]] = []

    launch_kwargs: dict = {"headless": True}
    browser_bin = find_local_browser()
    if browser_bin:
        launch_kwargs["executable_path"] = browser_bin

    with sync_playwright() as p:
        browser = p.chromium.launch(**launch_kwargs)
        context = browser.new_context(viewport={"width": 1920, "height": 1080}, device_scale_factor=scale)
        page = context.new_page()
        page.goto(f"{html_path.as_uri()}?export=1", wait_until="load")
        page.evaluate("document.body.classList.add('export-mode')")
        page.wait_for_timeout(220)

        count = page.locator(".slide").count()
        if count == 0:
            browser.close()
            raise RuntimeError("未找到任何 .slide 节点，无法导出")

        for idx in range(count):
            extracted_boxes = page.evaluate(
                """({ i, hybrid }) => {
                  const slides = Array.from(document.querySelectorAll('.slide'));
                  const target = slides[i];
                  if (window.__csDeck && typeof window.__csDeck.goTo === 'function') {
                    const mb = typeof window.__csDeck.maxBeat === 'function' ? window.__csDeck.maxBeat(i) : 99;
                    window.__csDeck.goTo(i, mb, true);
                  } else {
                    slides.forEach((s, k) => {
                      s.classList.toggle('active', k === i);
                      s.classList.toggle('visible', k === i);
                    });
                  }
                  const stage = document.getElementById('stage') || document.querySelector('.deck-stage');
                  if (stage) {
                    stage.style.transform = 'scale(1)';
                    stage.style.transformOrigin = '0 0';
                    stage.style.left = '0px';
                    stage.style.top = '0px';
                  }
                  target.querySelectorAll('.beat-el').forEach((el) => el.classList.add('revealed'));
                  target.scrollIntoView({ block: 'start' });

                  const compositedStage = Boolean(stage) || getComputedStyle(target).position === 'absolute';
                  if (!hybrid) return { boxes: [], compositedStage };
                  const rootRect = target.getBoundingClientRect();
                  const boxes = [];
                  for (const el of target.querySelectorAll('*')) {
                    if (el.children.length > 0) continue;
                    const txt = (el.textContent || '').trim();
                    if (!txt) continue;
                    const st = getComputedStyle(el);
                    if (st.display === 'none' || st.visibility === 'hidden' || parseFloat(st.opacity) === 0) continue;
                    const r = el.getBoundingClientRect();
                    if (r.width < 2 || r.height < 2) continue;
                    boxes.push({
                      text: txt,
                      x: r.left - rootRect.left,
                      y: r.top - rootRect.top,
                      w: r.width,
                      h: r.height,
                      fontSize: parseFloat(st.fontSize || '18'),
                      bold: parseInt(st.fontWeight || '400', 10) >= 600,
                      color: st.color,
                      align: st.textAlign || 'left',
                    });
                    el.dataset.csHybridMuted = '1';
                    el.style.setProperty('color', 'transparent', 'important');
                    el.style.setProperty('text-shadow', 'none', 'important');
                  }
                  return { boxes, compositedStage: Boolean(stage) || getComputedStyle(target).position === 'absolute' };
                }""",
                {"i": idx, "hybrid": pptx_mode == "hybrid" and pptx_out is not None},
            )
            page.wait_for_timeout(50)
            png_file = out_slides_dir / f"slide-{idx + 1:02d}.png"
            is_composited = bool(extracted_boxes.get("compositedStage"))
            boxes_list = extracted_boxes.get("boxes", [])
            if is_composited:
                page.screenshot(path=str(png_file), type="png", clip={"x": 0, "y": 0, "width": 1920, "height": 1080})
            else:
                page.locator(".slide").nth(idx).screenshot(path=str(png_file), type="png")
            slide_pngs.append(png_file)
            text_layers.append(boxes_list)

            if pptx_mode == "hybrid" and pptx_out is not None:
                page.evaluate(
                    """() => {
                      document.querySelectorAll('[data-cs-hybrid-muted="1"]').forEach((el) => {
                        el.style.removeProperty('color');
                        el.style.removeProperty('text-shadow');
                        delete el.dataset.csHybridMuted;
                      });
                    }"""
                )
                # 若同时要求保留可读的 slides-dir 或 contact-sheet，再截一张完整含字 PNG 用于图片审阅
                if slides_dir or contact_sheet_out:
                    readable_png = out_slides_dir / f"slide-{idx + 1:02d}-full.png"
                    if is_composited:
                        page.screenshot(path=str(readable_png), type="png", clip={"x": 0, "y": 0, "width": 1920, "height": 1080})
                    else:
                        page.locator(".slide").nth(idx).screenshot(path=str(readable_png), type="png")

        if pdf_out:
            # 注入通用零边距逐页打印规则，确保任意 .slide 结构都能完整导出每页
            page.add_style_tag(
                content="""
                @media print {
                  @page { size: 1920px 1080px; margin: 0; }
                  html, body { width: 1920px !important; height: auto !important; overflow: visible !important; }
                  #viewport, .deck-viewport { position: static !important; overflow: visible !important; height: auto !important; display: block !important; }
                  #stage, .deck-stage, #slidesRoot { position: static !important; width: 1920px !important; height: auto !important; transform: none !important; overflow: visible !important; }
                  .slide { position: relative !important; inset: auto !important; width: 1920px !important; height: 1080px !important; opacity: 1 !important; visibility: visible !important; display: flex !important; transform: none !important; page-break-after: always !important; break-after: page !important; }
                  .slide:last-child { page-break-after: auto !important; break-after: auto !important; }
                  .beat-el { opacity: 1 !important; transform: none !important; visibility: visible !important; }
                  #viewerBar, .deck-controls, #hud, #ui, #notesDrawer, #overviewModal, #helpModal, #toast { display: none !important; }
                }
                """
            )
            pdf_out.parent.mkdir(parents=True, exist_ok=True)
            page.pdf(
                path=str(pdf_out),
                width="1920px",
                height="1080px",
                print_background=True,
                margin={"top": "0px", "right": "0px", "bottom": "0px", "left": "0px"},
            )

        browser.close()

    result: dict = {"slides_rendered": len(slide_pngs)}
    if pptx_out:
        built_pptx = build_pptx_file(slide_pngs, notes, pptx_out, mode=pptx_mode, text_layers=text_layers)
        result["pptx"] = str(built_pptx)
        result["pptx_mode"] = pptx_mode

    preview_sources = [
        (out_slides_dir / f"slide-{i + 1:02d}-full.png")
        if (out_slides_dir / f"slide-{i + 1:02d}-full.png").exists()
        else p
        for i, p in enumerate(slide_pngs)
    ]
    if contact_sheet_out:
        sheet_path = build_contact_sheet(preview_sources, contact_sheet_out)
        result["contact_sheet"] = str(sheet_path)
    if pdf_out:
        result["pdf"] = str(pdf_out.resolve())
    if slides_dir:
        result["slides_dir"] = str(out_slides_dir)
    elif temp_dir:
        import shutil
        shutil.rmtree(temp_dir, ignore_errors=True)
    return result


def main(argv: list[str] | None = None) -> int:
    raw_argv = list(sys.argv[1:] if argv is None else argv)
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("html", help="源 HTML 演示文件路径")
    ap.add_argument("--bundle-html", dest="bundle_html", help="输出内联 Base64 资源的零依赖单文件 HTML")
    ap.add_argument("--pptx", dest="pptx_out", help="输出 16:9 PowerPoint (.pptx) 路径")
    ap.add_argument(
        "--pptx-mode",
        choices=["visual", "hybrid"],
        default="visual",
        help="visual=2x Retina 像素锁定+备注（默认）；hybrid=无字视觉底图+PowerPoint 原生可编辑文本层+备注",
    )
    ap.add_argument("--pdf", dest="pdf_out", help="输出 1920x1080 零边距 PDF 路径")
    ap.add_argument("--slides-dir", dest="slides_dir", help="保留逐页高清 PNG 的输出目录")
    ap.add_argument("--contact-sheet", dest="contact_sheet", help="输出宫格总览审阅图 PNG 路径")
    ap.add_argument("--notes", dest="notes_path", help="可选外部演讲稿文件（.json 或 .md）")
    ap.add_argument("--scale", type=int, default=2, help="截图超采样倍率（默认 2 即 3840x2160 Retina）")
    args = ap.parse_args(raw_argv)

    html_path = Path(args.html)
    if not html_path.is_file():
        print(f"找不到 HTML 文件：{html_path}", file=sys.stderr)
        return 2

    if not any([args.bundle_html, args.pptx_out, args.pdf_out, args.slides_dir, args.contact_sheet]):
        ap.error("请至少指定一项输出参数（--bundle-html / --pptx / --pdf / --slides-dir / --contact-sheet）")

    needs_visual_deps = any([args.pptx_out, args.pdf_out, args.slides_dir, args.contact_sheet])
    if needs_visual_deps:
        try:
            import playwright  # noqa: F401
            if args.pptx_out:
                import pptx  # noqa: F401
            if args.contact_sheet:
                import PIL  # noqa: F401
        except ImportError:
            reexec_code = maybe_reexec_with_offline_uv(Path(__file__).resolve(), raw_argv)
            if reexec_code is not None:
                return reexec_code

    summary: dict = {"source": str(html_path.resolve())}
    try:
        if args.bundle_html:
            summary.update(bundle_single_file_html(html_path, Path(args.bundle_html)))
        if any([args.pptx_out, args.pdf_out, args.slides_dir, args.contact_sheet]):
            summary.update(
                export_visuals(
                    html_path,
                    pptx_out=Path(args.pptx_out) if args.pptx_out else None,
                    pptx_mode=args.pptx_mode,
                    pdf_out=Path(args.pdf_out) if args.pdf_out else None,
                    slides_dir=Path(args.slides_dir) if args.slides_dir else None,
                    contact_sheet_out=Path(args.contact_sheet) if args.contact_sheet else None,
                    notes_path=Path(args.notes_path) if args.notes_path else None,
                    scale=max(1, args.scale),
                )
            )
    except (RuntimeError, ValueError) as exc:
        print(str(exc), file=sys.stderr)
        return 2

    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
