#!/usr/bin/env python3
"""cs-nh-skill 自检回归套件：测试多风格资产建档、生图提示词编译、SOP 正负样本校验与 DOCX 导出。"""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
SCRIPTS_DIR = BASE_DIR / "scripts"
EXAMPLES_DIR = BASE_DIR / "examples"


def run_cmd(cmd: list[str], expect_code: int = 0) -> subprocess.CompletedProcess:
    proc = subprocess.run(cmd, capture_output=True, text=True)
    if proc.returncode != expect_code:
        raise AssertionError(
            f"命令退出码不符（期望 {expect_code}，实际 {proc.returncode}）：{' '.join(cmd)}\n"
            f"STDOUT:\n{proc.stdout}\nSTDERR:\n{proc.stderr}"
        )
    return proc


def main() -> int:
    print("1. 检查核心文件完整性...")
    required_files = [
        BASE_DIR / "SKILL.md",
        BASE_DIR / "agents" / "openai.yaml",
        BASE_DIR / "references" / "style-matrix.md",
        BASE_DIR / "references" / "scene-production.md",
        BASE_DIR / "references" / "industry-archetypes.md",
        BASE_DIR / "references" / "leadgen-hot-playbooks.md",
        BASE_DIR / "references" / "sop-yangguang-standard.md",
        BASE_DIR / "references" / "pdf-delivery-standard.md",
        SCRIPTS_DIR / "export_pdf_bible.py",
        EXAMPLES_DIR / "leadgen-hot-sample.md",
        EXAMPLES_DIR / "delivery-sop-sample.md",
    ]
    for rf in required_files:
        assert rf.exists() and rf.stat().st_size > 100, f"缺失或空文件：{rf}"

    print("2. 测试 S1-S5 多风格与行业资产建档 + 提示词编译...")
    with tempfile.TemporaryDirectory() as tmp:
        tmp_path = Path(tmp)
        for style in ["S1", "S2", "S3", "S4", "S5"]:
            pack_file = tmp_path / f"pack_{style}.json"
            md_file = tmp_path / f"prompts_{style}.md"
            run_cmd(
                [
                    sys.executable,
                    str(SCRIPTS_DIR / "gala_prompt_builder.py"),
                    "init",
                    "--project",
                    f"测试年会_{style}",
                    "--plan",
                    "B2",
                    "--style",
                    style,
                    "--industry",
                    "trade" if style == "S2" else "tech",
                    "--out",
                    str(pack_file),
                ]
            )
            data = json.loads(pack_file.read_text(encoding="utf-8"))
            assert data["style"] == style and len(data["characters"]) >= 4
            run_cmd(
                [
                    sys.executable,
                    str(SCRIPTS_DIR / "gala_prompt_builder.py"),
                    "render-prompts",
                    str(pack_file),
                    "--out",
                    str(md_file),
                ]
            )
            data["shots"] = [{"id":"SH01", "scene_id": data["scenes"][0]["id"],
                              "character_ids":[data["characters"][0]["id"]], "costume":"work",
                              "blocking":"老板居左看向右侧门口", "action":"放下文件起身", "camera":"平视中景", "file":"sh01_v1.png"}]
            pack_file.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
            run_cmd([sys.executable, str(SCRIPTS_DIR / "gala_prompt_builder.py"), "render-prompts", str(pack_file), "--out", str(md_file)])
            rendered = md_file.read_text(encoding="utf-8")
            assert "3:4 竖版上下双栏角色换装三视图" in rendered
            assert "后期三行定格文案" in rendered
            assert "老板居左看向右侧门口" in rendered and "sh01_v1.png" in rendered
            assert data["video_mode"] == "multimodal_reference"
            # 缺少真实依赖必须报错，不能静默编译悬空人物图。
            data["shots"][0]["scene_id"] = "missing_scene"
            pack_file.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
            run_cmd([sys.executable, str(SCRIPTS_DIR / "gala_prompt_builder.py"), "render-prompts", str(pack_file), "--out", str(md_file)], expect_code=1)

        print("3. 测试方案 A 与方案 B 基准样例的 SOP 自动校验（正样本必须 0 Error）...")
        for sample in [EXAMPLES_DIR / "leadgen-hot-sample.md", EXAMPLES_DIR / "delivery-sop-sample.md"]:
            res = run_cmd([sys.executable, str(SCRIPTS_DIR / "validate_gala_sop.py"), str(sample), "--json"])
            report = json.loads(res.stdout)
            assert report["status"] == "PASS" and report["error_count"] == 0, f"正样本未通过校验：{report}"

        print("3b. 验证首尾帧接力拦截与自然衔接完整性...")
        from validate_gala_sop import validate_markdown
        sample_text = (EXAMPLES_DIR / "delivery-sop-sample.md").read_text(encoding="utf-8")
        errors, _, _ = validate_markdown(sample_text.replace("办公室金光氛围与站位参考图", "上一幕实际尾帧截图"))
        assert any("截图接力" in e for e in errors), errors
        errors, _, _ = validate_markdown(sample_text.replace("【衔接设计】", "【其他说明】"))
        assert any("缺少【衔接设计】" in e for e in errors), errors

        print("4. 测试负样本拦截能力（跳号、悬空引用、双造型漏写上下半区、超时、违禁导流词）...")
        bad_md = tmp_path / "bad_sop.md"
        bad_md.write_text(
            "# 错误测试幕\n"
            "## 参考素材｜按本段编号上传\n"
            "@图片1：办公室全景\t@图片3：老板双造型三视图\n"
            "## OUTPUT｜可复制生成指令\n"
            "【基础规格】20秒，9:16竖屏。\n"
            "【0—10秒】@图片3老板走出来，切@图片9。\n"
            "【声音】音乐。\n"
            "| 0-3s | 扫码领优惠价加微信 | 导流 |\n",
            encoding="utf-8",
        )
        neg_res = run_cmd([sys.executable, str(SCRIPTS_DIR / "validate_gala_sop.py"), str(bad_md), "--json"], expect_code=1)
        neg_report = json.loads(neg_res.stdout)
        assert neg_report["status"] == "FAIL" and neg_report["error_count"] >= 5, f"负样本拦截不足：{neg_report}"

        print("5. 测试 .docx Word 制作手册导出...")
        out_docx = tmp_path / "羊光之下样例手册.docx"
        run_cmd(
            [
                sys.executable,
                str(SCRIPTS_DIR / "export_docx.py"),
                str(EXAMPLES_DIR / "delivery-sop-sample.md"),
                "--out",
                str(out_docx),
            ]
        )
        assert out_docx.exists() and out_docx.stat().st_size > 2000
        with zipfile.ZipFile(out_docx, "r") as zf:
            xml_text = zf.read("word/document.xml").decode("utf-8", errors="ignore")
            assert "羊光之下" in xml_text and "OUTPUT" in xml_text

        print("6. 测试 A4 客户审校与制作手册 PDF 三件套导出、双主题与防漏改负样本拦截...")
        for theme in ["editorial-warm", "luxury-noir"]:
            bible_json = tmp_path / f"bible_{theme}.json"
            out_md = tmp_path / f"bible_{theme}.md"
            out_html = tmp_path / f"bible_{theme}.html"
            out_pdf = tmp_path / f"bible_{theme}.pdf"
            out_sheet = tmp_path / f"bible_{theme}_sheet.jpg"
            run_cmd(
                [
                    sys.executable,
                    str(SCRIPTS_DIR / "export_pdf_bible.py"),
                    "init",
                    "--title",
                    "智启新程，共赴华章",
                    "--org",
                    "星辰科技 · 2027 迎春年会",
                    "--theme",
                    theme,
                    "--version",
                    "v1.0",
                    "--out",
                    str(bible_json),
                ]
            )
            cmd = [
                sys.executable,
                str(SCRIPTS_DIR / "export_pdf_bible.py"),
                "build",
                str(bible_json),
                "--out-md",
                str(out_md),
                "--out-html",
                str(out_html),
            ]
            if theme == "editorial-warm":
                cmd += ["--out-pdf", str(out_pdf), "--contact-sheet", str(out_sheet), "--cols", "4"]
            else:
                cmd += ["--skip-pdf"]
            run_cmd(cmd)
            assert out_md.exists() and "智启新程，共赴华章" in out_md.read_text(encoding="utf-8")
            assert out_html.exists() and "img-placeholder" in out_html.read_text(encoding="utf-8")
            if theme == "editorial-warm":
                assert out_pdf.exists() and out_pdf.read_bytes().startswith(b"%PDF-") and out_pdf.stat().st_size > 10000
                assert out_sheet.exists() and out_sheet.stat().st_size > 5000

        bad_json = tmp_path / "bad_bible.json"
        bad_payload = json.loads((tmp_path / "bible_editorial-warm.json").read_text(encoding="utf-8"))
        bad_payload["meta"]["brief"] += " 残留旧词TODO_REPLACE_ME"
        bad_json.write_text(json.dumps(bad_payload, ensure_ascii=False), encoding="utf-8")
        bad_proc = run_cmd(
            [sys.executable, str(SCRIPTS_DIR / "export_pdf_bible.py"), "build", str(bad_json), "--skip-pdf"],
            expect_code=1,
        )
        assert "命中禁止残留规则" in bad_proc.stderr

    print("[ALL PASS] cs-nh-skill 全部自测回归通过！")
    return 0


if __name__ == "__main__":
    sys.exit(main())
