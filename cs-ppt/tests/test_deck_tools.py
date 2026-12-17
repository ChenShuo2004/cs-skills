"""CS PPT 静态质检、单文件内联打包与讲稿提取回归测试（离线，零外部网络请求）。"""
from __future__ import annotations

import importlib.util
from pathlib import Path
import tempfile
import unittest

SKILL_ROOT = Path(__file__).resolve().parents[1]


def load_module(name: str, rel_path: str):
    spec = importlib.util.spec_from_file_location(name, SKILL_ROOT / rel_path)
    mod = importlib.util.module_from_spec(spec)
    assert spec and spec.loader
    spec.loader.exec_module(mod)
    return mod


deck_qa = load_module("cs_ppt_deck_qa", "scripts/deck_qa.py")
export_deck = load_module("cs_ppt_export_deck", "scripts/export_deck.py")


class DeckToolsTests(unittest.TestCase):
    def test_builtin_templates_pass_strict_static_qa(self) -> None:
        for template_name in ("stage-template.html", "editorial-template.html"):
            path = SKILL_ROOT / "assets" / template_name
            report = deck_qa.inspect_static(path, require_notes=True)
            self.assertEqual(report["slide_count"], 4, template_name)
            self.assertEqual(report["errors"], [], f"{template_name} errors: {report['errors']}")
            self.assertEqual(report["warnings"], [], f"{template_name} warnings: {report['warnings']}")

    def test_static_qa_detects_missing_assets_duplicate_ids_and_external_fonts(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            html_file = Path(tmp) / "broken.html"
            html_file.write_text(
                """<!doctype html>
                <html><head>
                  <link href="https://fonts.googleapis.com/css2?family=Inter" rel="stylesheet">
                </head><body>
                  <section class="slide" id="dup"><h2>一页标题</h2><img src="missing.png"></section>
                  <section class="slide" id="dup"><h2>二页标题</h2><p>正文</p></section>
                </body></html>""",
                encoding="utf-8",
            )
            report = deck_qa.inspect_static(html_file, require_notes=True)
            self.assertEqual(report["slide_count"], 2)
            joined_errors = " | ".join(report["errors"])
            joined_warnings = " | ".join(report["warnings"])
            self.assertIn("重复 id: #dup", joined_errors)
            self.assertIn("missing.png", joined_errors)
            self.assertIn("缺少 data-speak", joined_errors)
            self.assertIn("外网字体", joined_warnings)

    def test_bundle_single_file_html_inlines_local_images_and_css_urls(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            svg = root / "logo.svg"
            svg.write_text('<svg xmlns="http://www.w3.org/2000/svg" width="10" height="10"></svg>', encoding="utf-8")
            src_html = root / "deck.html"
            src_html.write_text(
                """<!doctype html>
                <html><head><style>.bg { background-image: url('logo.svg'); }</style></head>
                <body><section class="slide" id="slide-1" data-speak="讲稿1">
                  <h1>测试内联</h1><img src="logo.svg" alt="logo">
                </section></body></html>""",
                encoding="utf-8",
            )
            out_html = root / "out" / "bundled.html"
            res = export_deck.bundle_single_file_html(src_html, out_html)
            self.assertEqual(res["inlined_assets"], 2)
            bundled_text = out_html.read_text(encoding="utf-8")
            self.assertIn("data:image/svg+xml;base64,", bundled_text)
            self.assertNotIn('src="logo.svg"', bundled_text)

    def test_extract_notes_supports_embedded_and_markdown_override(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            html_file = root / "deck.html"
            html_file.write_text(
                """<section class="slide" id="s1" data-speak="内嵌一"></section>
                   <section class="slide" id="s2" data-speak="内嵌二"></section>""",
                encoding="utf-8",
            )
            self.assertEqual(export_deck.extract_notes(html_file), ["内嵌一", "内嵌二"])

            md_notes = root / "speech.md"
            md_notes.write_text("# 演讲稿\n\n## P1 开场\n外部讲稿第一页\n\n## P2 展开\n外部讲稿第二页\n", encoding="utf-8")
            self.assertEqual(
                export_deck.extract_notes(html_file, md_notes),
                ["外部讲稿第一页", "外部讲稿第二页"],
            )

    def test_rhythm_and_layout_diversity_warnings_trigger_on_monotonous_decks(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            html_file = Path(tmp) / "monotone.html"
            html_file.write_text(
                """<!doctype html><html><body>
                <section class="slide" id="s1" data-tone="dark" data-layout="L01" data-speak="1"><h1>一</h1></section>
                <section class="slide" id="s2" data-tone="dark" data-layout="L01" data-speak="2"><h2>二</h2></section>
                <section class="slide" id="s3" data-tone="dark" data-layout="L02" data-speak="3"><h2>三</h2></section>
                </body></html>""",
                encoding="utf-8",
            )
            report = deck_qa.inspect_static(html_file, require_notes=True)
            joined_warnings = " | ".join(report["warnings"])
            self.assertIn("连续 3 页使用相同底色", joined_warnings)
            self.assertIn("连续重复使用同一版式", joined_warnings)

    def test_native_pptx_build_and_unpack_roundtrip(self):
        import build_native_pptx
        import unpack_pptx

        spec = {
            "brand": "CS PPT V3 TEST",
            "theme": "ikb",
            "slides": [
                {
                    "layout": "cover",
                    "tone": "dark",
                    "kicker": "ROUNDTRIP",
                    "title": "纯原生可编辑 PPTX 往返验证",
                    "subtitle": "标题、KPI、表格、图表与演讲者备注全量还原",
                    "notes": "封面演讲者备注测试",
                },
                {
                    "layout": "kpi_grid",
                    "tone": "light",
                    "kicker": "METRICS",
                    "title": "交付效率提升 3.4 倍且保持零溢出",
                    "kpis": [
                        {"value": "3.4x", "label": "策划提速", "detail": "从 3 天压到 2 小时"},
                        {"value": "100%", "label": "原生可编辑", "detail": "形状表格图表均可改"},
                    ],
                    "notes": "KPI 页备注",
                },
                {
                    "layout": "table",
                    "tone": "light",
                    "kicker": "MATRIX",
                    "title": "三轨交付覆盖所有演示与客户二次编辑场景",
                    "headers": ["交付轨道", "核心优势", "适用场景"],
                    "rows": [
                        ["互动 HTML", "双屏提词+Beat 揭示", "现场发布会/路演"],
                        ["原生 PPTX", "PowerPoint 直接改字改表", "大厂汇报/咨询提案"],
                    ],
                    "notes": "表格页备注",
                },
                {
                    "layout": "bar_chart",
                    "tone": "light",
                    "kicker": "GROWTH",
                    "title": "三季度客户复购率持续攀升至 68%",
                    "chart": {
                        "categories": ["Q1", "Q2", "Q3"],
                        "series": [{"name": "复购率", "values": [32, 51, 68]}],
                    },
                    "points": ["通用内核显著降低二次定制成本", "传记与获客双线带动转介绍"],
                    "notes": "图表页备注",
                },
            ],
        }
        with tempfile.TemporaryDirectory() as tmp:
            out_pptx = Path(tmp) / "native.pptx"
            build_native_pptx.build_native_pptx(spec, out_pptx)
            self.assertTrue(out_pptx.exists() and out_pptx.stat().st_size > 10000)

            report = unpack_pptx.unpack_pptx(out_pptx)
            self.assertEqual(report["slide_count"], 4)
            self.assertEqual(report["summary"]["table_count"], 1)
            self.assertEqual(report["summary"]["missing_notes_slides"], [])
            self.assertIn("纯原生可编辑 PPTX 往返验证", report["slides"][0]["title"])
            self.assertEqual(report["slides"][2]["notes"], "表格页备注")
            md = unpack_pptx.render_markdown_report(report)
            self.assertIn("PPTX 解构与体检报告", md)


if __name__ == "__main__":
    unittest.main()
