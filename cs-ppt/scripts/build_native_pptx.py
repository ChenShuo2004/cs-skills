#!/usr/bin/env python3
"""
cs-ppt 纯原生可编辑 16:9 PPTX 构建器（Deck Spec JSON -> Native PowerPoint）

适用场景：
- 客户、高管或咨询团队要求在 PowerPoint / Keynote / WPS 中直接编辑所有标题、正文、表格、图表与备注；
- 与 HTML 互动舞台（stage/editorial）及 2x Retina 锁定版（export_deck.py）组成三轨交付体系。

支持的主题（--theme 或 spec.theme）：
- ikb（克莱因电光蓝，默认）| vermilion（信号朱砂）| emerald（瑞士翡翠）| amber（暖黑琥珀）

支持的原生版式（slide.layout）：
- cover          : 杂志双栏封面（主标题 + 副标题 + 元数据条）
- kpi_grid       : 瑞士十字发丝线 KPI 指标碑（2–4 组巨号数字 + 底部论断）
- split_compare  : 50/50 左右对比分屏（左旧范式/痛点 vs 右新方案/收益）
- table          : 编辑部无竖框高可读原生数据表（带首行强调）
- bar_chart      : 原生 PowerPoint 可编辑水平/柱状数据图表 + 右侧结论洞察
- bullets        : 结论大标题 + 编号结构化要点（可选右侧证据图）
- closing        : 居中宣言收束页 + 行动号召与署名
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

from pptx import Presentation
from pptx.chart.data import CategoryChartData
from pptx.dml.color import RGBColor
from pptx.enum.chart import XL_CHART_TYPE
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Inches, Pt

THEMES: dict[str, dict[str, tuple[int, int, int]]] = {
    "ikb": {
        "dark_bg": (7, 9, 15),
        "light_bg": (246, 245, 240),
        "accent": (20, 56, 255),
        "secondary": (245, 194, 107),
        "ink_dark": (18, 22, 31),
        "ink_light": (245, 247, 252),
        "muted_dark": (100, 108, 124),
        "muted_light": (162, 174, 196),
        "hairline_light": (214, 211, 202),
        "hairline_dark": (42, 49, 66),
    },
    "vermilion": {
        "dark_bg": (12, 13, 16),
        "light_bg": (247, 245, 240),
        "accent": (230, 57, 38),
        "secondary": (250, 204, 21),
        "ink_dark": (18, 19, 24),
        "ink_light": (248, 246, 242),
        "muted_dark": (106, 104, 99),
        "muted_light": (175, 173, 168),
        "hairline_light": (218, 214, 206),
        "hairline_dark": (48, 50, 58),
    },
    "emerald": {
        "dark_bg": (7, 16, 13),
        "light_bg": (244, 246, 243),
        "accent": (5, 150, 105),
        "secondary": (52, 211, 153),
        "ink_dark": (14, 26, 22),
        "ink_light": (242, 248, 245),
        "muted_dark": (92, 112, 104),
        "muted_light": (158, 184, 174),
        "hairline_light": (206, 216, 210),
        "hairline_dark": (36, 58, 48),
    },
    "amber": {
        "dark_bg": (11, 9, 7),
        "light_bg": (246, 242, 234),
        "accent": (217, 119, 6),
        "secondary": (253, 230, 138),
        "ink_dark": (28, 22, 16),
        "ink_light": (250, 246, 238),
        "muted_dark": (118, 106, 92),
        "muted_light": (186, 174, 158),
        "hairline_light": (220, 212, 198),
        "hairline_dark": (56, 48, 38),
    },
}

FONT_MAIN = "PingFang SC"


def _rgb(t: tuple[int, int, int]) -> RGBColor:
    return RGBColor(t[0], t[1], t[2])


def _set_bg(slide: Any, color: tuple[int, int, int]) -> None:
    fill = slide.background.fill
    fill.solid()
    fill.fore_color.rgb = _rgb(color)


def _add_rect(
    slide: Any,
    left: float,
    top: float,
    width: float,
    height: float,
    fill_color: tuple[int, int, int],
) -> Any:
    shape = slide.shapes.add_shape(
        MSO_SHAPE.RECTANGLE, Inches(left), Inches(top), Inches(width), Inches(height)
    )
    shape.fill.solid()
    shape.fill.fore_color.rgb = _rgb(fill_color)
    shape.line.fill.background()
    return shape


def _add_textbox(
    slide: Any,
    left: float,
    top: float,
    width: float,
    height: float,
    text: str,
    font_size: float,
    color: tuple[int, int, int],
    bold: bool = False,
    align: PP_ALIGN = PP_ALIGN.LEFT,
    valign: MSO_ANCHOR = MSO_ANCHOR.TOP,
) -> Any:
    tb = slide.shapes.add_textbox(Inches(left), Inches(top), Inches(width), Inches(height))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = valign
    tf.margin_left = Pt(0)
    tf.margin_right = Pt(0)
    tf.margin_top = Pt(0)
    tf.margin_bottom = Pt(0)
    p = tf.paragraphs[0]
    p.alignment = align
    run = p.add_run()
    run.text = text
    run.font.name = FONT_MAIN
    run.font.size = Pt(font_size)
    run.font.bold = bold
    run.font.color.rgb = _rgb(color)
    return tb


def _palette_for_tone(theme: dict[str, tuple[int, int, int]], tone: str) -> dict[str, tuple[int, int, int]]:
    if tone == "dark":
        return {
            "bg": theme["dark_bg"],
            "ink": theme["ink_light"],
            "muted": theme["muted_light"],
            "line": theme["hairline_dark"],
            "accent": theme["secondary"],
        }
    if tone == "accent":
        return {
            "bg": theme["accent"],
            "ink": (255, 255, 255),
            "muted": (230, 236, 255),
            "line": (255, 255, 255),
            "accent": theme["secondary"],
        }
    return {
        "bg": theme["light_bg"],
        "ink": theme["ink_dark"],
        "muted": theme["muted_dark"],
        "line": theme["hairline_light"],
        "accent": theme["accent"],
    }


def _add_chrome(
    slide: Any,
    brand: str,
    idx: int,
    total: int,
    pal: dict[str, tuple[int, int, int]],
) -> None:
    _add_textbox(slide, 0.75, 0.38, 6.0, 0.3, brand.upper(), 10.5, pal["muted"], bold=True)
    _add_textbox(
        slide, 10.5, 0.38, 2.08, 0.3, f"{idx:02d} / {total:02d}", 10.5, pal["muted"], bold=True, align=PP_ALIGN.RIGHT
    )
    _add_rect(slide, 0.75, 0.72, 11.83, 0.015, pal["line"])


def _add_header(slide: Any, kicker: str, title: str, pal: dict[str, tuple[int, int, int]]) -> None:
    if kicker:
        _add_textbox(slide, 0.75, 0.95, 11.8, 0.32, kicker.upper(), 11, pal["accent"], bold=True)
    _add_textbox(slide, 0.75, 1.28, 11.83, 0.95, title, 28, pal["ink"], bold=True)


def _add_notes(slide: Any, notes: str) -> None:
    if not notes.strip():
        return
    notes_slide = slide.notes_slide
    notes_slide.notes_text_frame.text = notes.strip()


def build_native_pptx(spec: dict[str, Any], out_path: Path) -> Path:
    theme_key = spec.get("theme", "ikb")
    theme = THEMES.get(theme_key, THEMES["ikb"])
    brand = spec.get("brand", "CS PPT · DECK")
    slides_spec: list[dict[str, Any]] = spec.get("slides", [])
    if not slides_spec:
        raise ValueError("deck-spec.json 必须包含至少 1 页 slides")

    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    blank = prs.slide_layouts[6]
    total = len(slides_spec)

    for idx, s in enumerate(slides_spec, start=1):
        slide = prs.slides.add_slide(blank)
        layout = s.get("layout", "bullets")
        tone = s.get("tone", "dark" if layout in ("cover", "closing") else "light")
        pal = _palette_for_tone(theme, tone)
        _set_bg(slide, pal["bg"])
        _add_chrome(slide, brand, idx, total, pal)

        kicker = s.get("kicker", "")
        title = s.get("title", "")
        subtitle = s.get("subtitle", "")

        if layout == "cover":
            _add_rect(slide, 0.75, 1.75, 0.8, 0.07, pal["accent"])
            if kicker:
                _add_textbox(slide, 0.75, 2.0, 11.0, 0.38, kicker.upper(), 13, pal["accent"], bold=True)
            _add_textbox(slide, 0.75, 2.48, 11.5, 2.2, title, 46, pal["ink"], bold=True)
            if subtitle:
                _add_textbox(slide, 0.75, 4.85, 10.5, 0.9, subtitle, 18, pal["muted"])
            meta = s.get("meta", "")
            if meta:
                _add_rect(slide, 0.75, 6.4, 11.83, 0.015, pal["line"])
                _add_textbox(slide, 0.75, 6.55, 11.8, 0.4, meta, 12, pal["muted"])

        elif layout == "kpi_grid":
            _add_header(slide, kicker, title, pal)
            kpis = s.get("kpis", [])[:4]
            if kpis:
                col_w = 11.83 / len(kpis)
                _add_rect(slide, 0.75, 2.45, 11.83, 0.03, pal["ink"])
                for i, k in enumerate(kpis):
                    x = 0.75 + i * col_w
                    if i > 0:
                        _add_rect(slide, x - 0.15, 2.45, 0.015, 3.6, pal["line"])
                    _add_rect(slide, x, 2.7, 0.45, 0.05, pal["accent"])
                    _add_textbox(slide, x, 2.9, col_w - 0.35, 1.15, str(k.get("value", "")), 44, pal["ink"], bold=True)
                    _add_textbox(slide, x, 4.1, col_w - 0.35, 0.45, str(k.get("label", "")), 15, pal["ink"], bold=True)
                    _add_textbox(slide, x, 4.6, col_w - 0.35, 1.2, str(k.get("detail", "")), 12.5, pal["muted"])
            if subtitle:
                _add_rect(slide, 0.75, 6.25, 11.83, 0.015, pal["line"])
                _add_textbox(slide, 0.75, 6.42, 11.83, 0.55, subtitle, 14, pal["ink"], bold=True)

        elif layout == "split_compare":
            _add_header(slide, kicker, title, pal)
            left_data = s.get("left", {})
            right_data = s.get("right", {})
            # 左侧浅底块
            _add_rect(slide, 0.75, 2.4, 5.75, 4.4, theme["light_bg"] if tone == "dark" else (238, 236, 228))
            _add_textbox(slide, 1.05, 2.65, 5.15, 0.45, left_data.get("heading", "现状 / 痛点"), 18, theme["ink_dark"], bold=True)
            for bi, item in enumerate(left_data.get("points", [])[:5]):
                _add_textbox(slide, 1.05, 3.28 + bi * 0.65, 5.15, 0.58, f"0{bi+1}  {item}", 13.5, theme["ink_dark"])
            # 右侧深底强对比块
            _add_rect(slide, 6.83, 2.4, 5.75, 4.4, theme["dark_bg"])
            _add_rect(slide, 6.83, 2.4, 5.75, 0.08, theme["accent"])
            _add_textbox(slide, 7.13, 2.65, 5.15, 0.45, right_data.get("heading", "重构 / 解法"), 18, theme["ink_light"], bold=True)
            for bi, item in enumerate(right_data.get("points", [])[:5]):
                _add_textbox(slide, 7.13, 3.28 + bi * 0.65, 5.15, 0.58, f"✓  {item}", 13.5, theme["ink_light"])

        elif layout == "table":
            _add_header(slide, kicker, title, pal)
            headers = s.get("headers", [])
            rows = s.get("rows", [])
            if headers and rows:
                n_rows = len(rows) + 1
                n_cols = len(headers)
                tbl_shape = slide.shapes.add_table(n_rows, n_cols, Inches(0.75), Inches(2.45), Inches(11.83), Inches(4.2))
                tbl = tbl_shape.table
                for ci, h in enumerate(headers):
                    cell = tbl.cell(0, ci)
                    cell.fill.solid()
                    cell.fill.fore_color.rgb = _rgb(theme["dark_bg"])
                    cell.text = str(h)
                    for p in cell.text_frame.paragraphs:
                        for r in p.runs:
                            r.font.name = FONT_MAIN
                            r.font.size = Pt(13)
                            r.font.bold = True
                            r.font.color.rgb = _rgb(theme["ink_light"])
                for ri, row in enumerate(rows, start=1):
                    bg_row = theme["light_bg"] if ri % 2 == 1 else (238, 236, 229)
                    for ci, val in enumerate(row[:n_cols]):
                        cell = tbl.cell(ri, ci)
                        cell.fill.solid()
                        cell.fill.fore_color.rgb = _rgb(bg_row)
                        cell.text = str(val)
                        for p in cell.text_frame.paragraphs:
                            for r in p.runs:
                                r.font.name = FONT_MAIN
                                r.font.size = Pt(12.5)
                                r.font.bold = ci == 0
                                r.font.color.rgb = _rgb(theme["ink_dark"])

        elif layout == "bar_chart":
            _add_header(slide, kicker, title, pal)
            chart_spec = s.get("chart", {})
            cats = chart_spec.get("categories", [])
            series_list = chart_spec.get("series", [])
            if cats and series_list:
                chart_data = CategoryChartData()
                chart_data.categories = cats
                for ser in series_list:
                    chart_data.add_series(ser.get("name", "Series"), ser.get("values", []))
                chart_shape = slide.shapes.add_chart(
                    XL_CHART_TYPE.COLUMN_CLUSTERED, Inches(0.75), Inches(2.45), Inches(7.5), Inches(4.4), chart_data
                )
                chart = chart_shape.chart
                chart.has_legend = len(series_list) > 1
            insights = s.get("points", [])[:4]
            if insights:
                _add_rect(slide, 8.6, 2.45, 0.04, 4.3, pal["accent"])
                _add_textbox(slide, 8.85, 2.45, 3.7, 0.4, "核心洞察", 16, pal["ink"], bold=True)
                for bi, pt in enumerate(insights):
                    _add_textbox(slide, 8.85, 3.0 + bi * 0.92, 3.7, 0.85, f"0{bi+1}  {pt}", 13, pal["ink"])

        elif layout == "closing":
            _add_rect(slide, 6.2, 1.9, 0.93, 0.07, pal["accent"])
            _add_textbox(slide, 1.0, 2.35, 11.33, 2.1, title, 46, pal["ink"], bold=True, align=PP_ALIGN.CENTER)
            if subtitle:
                _add_textbox(slide, 1.5, 4.55, 10.33, 0.9, subtitle, 18, pal["accent"], bold=True, align=PP_ALIGN.CENTER)
            meta = s.get("meta", "")
            if meta:
                _add_textbox(slide, 1.5, 6.2, 10.33, 0.45, meta, 12.5, pal["muted"], align=PP_ALIGN.CENTER)

        else:  # bullets
            _add_header(slide, kicker, title, pal)
            img_path = s.get("image")
            text_w = 7.1 if img_path else 11.83
            points = s.get("points", [])[:6]
            for bi, pt in enumerate(points):
                y = 2.48 + bi * 0.74
                _add_rect(slide, 0.75, y + 0.06, 0.06, 0.42, pal["accent"])
                _add_textbox(slide, 0.98, y, text_w - 0.25, 0.62, f"0{bi+1}  {pt}", 15.5, pal["ink"])
            if img_path and Path(img_path).exists():
                slide.shapes.add_picture(str(img_path), Inches(8.15), Inches(2.45), width=Inches(4.43))

        _add_notes(slide, s.get("notes", ""))

    out_path.parent.mkdir(parents=True, exist_ok=True)
    prs.save(str(out_path))
    return out_path


def main() -> int:
    parser = argparse.ArgumentParser(description="从声明式 deck-spec.json 构建纯原生可编辑 16:9 .pptx")
    parser.add_argument("spec_json", type=Path, help="输入 deck-spec.json 文件")
    parser.add_argument("-o", "--out", type=Path, required=True, help="输出 .pptx 路径")
    args = parser.parse_args()

    spec = json.loads(args.spec_json.read_text(encoding="utf-8"))
    saved = build_native_pptx(spec, args.out)
    print(f"OK: built native editable PPTX -> {saved} ({len(spec.get('slides', []))} slides)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
