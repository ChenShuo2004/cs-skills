"""Unit tests for lint_skill.py, config_paths.py, and validate_gala_sop --check-sensitive."""

from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import config_paths
from lint_skill import lint_skill
from validate_gala_sop import validate_markdown

LINT_SCRIPT = Path(__file__).resolve().parent / "lint_skill.py"


def _create_valid_skill(root: Path) -> None:
    """Build a minimal valid cs-aigc-video skill tree in a temporary directory."""
    (root / "agents").mkdir(parents=True)
    (root / "core" / "scripts").mkdir(parents=True)
    (root / "core" / "references" / "master-prompts").mkdir(parents=True)
    (root / "core" / "templates").mkdir(parents=True)
    (root / "packs" / "biography" / "scripts").mkdir(parents=True)
    (root / "packs" / "biography" / "templates").mkdir(parents=True)

    (root / "agents" / "openai.yaml").write_text(
        'interface:\n'
        '  display_name: "测试 Skill"\n'
        '  short_description: "测试描述"\n'
        '  default_prompt: "测试默认提示词"\n',
        encoding="utf-8",
    )

    (root / "core" / "scripts" / "tool_a.py").write_text("print('ok')\n", encoding="utf-8")
    (root / "core" / "scripts" / "test_tool_a.py").write_text("# test\n", encoding="utf-8")
    (root / "core" / "scripts" / "config_paths.py").write_text("# internal helper\n", encoding="utf-8")
    (root / "core" / "scripts" / "video_risk.py").write_text("# internal helper\n", encoding="utf-8")
    (root / "core" / "scripts" / "__init__.py").write_text("", encoding="utf-8")

    (root / "core" / "references" / "guide.md").write_text(
        "# Guide\n\n"
        "See [Doc With Space](doc%20with%20space.md) and [Template](../templates/sample.json).\n"
        "Run `python3 core/scripts/tool_a.py` and `python3 packs/biography/scripts/bio_srt_cleaner.py`.\n"
        "External: [Example](https://example.com) [Mail](mailto:test@example.com) [Top](#guide)\n",
        encoding="utf-8",
    )
    (root / "core" / "references" / "doc with space.md").write_text("# Space Doc\n", encoding="utf-8")

    # master-prompts is a one-way synced directory and must be skipped by link & bare-path checks
    (root / "core" / "references" / "master-prompts" / "legacy.md").write_text(
        "Broken [link](missing.md) and bare `scripts/old.py` and `templates/old.json`\n",
        encoding="utf-8",
    )

    (root / "core" / "templates" / "sample.json").write_text('{"ok": true}\n', encoding="utf-8")
    (root / "core" / "templates" / "node.md").write_text("# Node\n", encoding="utf-8")
    (root / "packs" / "biography" / "scripts" / "bio_srt_cleaner.py").write_text("# bio\n", encoding="utf-8")
    (root / "packs" / "biography" / "templates" / "fact.md").write_text("# Fact\n", encoding="utf-8")
    (root / "packs" / "biography" / "pack.md").write_text(
        "See [fact](templates/fact.md) and `packs/biography/scripts/bio_srt_cleaner.py`.\n",
        encoding="utf-8",
    )

    (root / "SKILL.md").write_text(
        "# Test Skill\n\n"
        "- [Guide](core/references/guide.md)\n"
        "- [Doc With Space](core/references/doc%20with%20space.md)\n"
        "- `core/scripts/tool_a.py`\n"
        "- `core/templates/sample.json`\n",
        encoding="utf-8",
    )


class LintSkillTests(unittest.TestCase):
    def test_valid_fixture_passes_and_cli_exit_zero(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _create_valid_skill(root)
            errors, summary = lint_skill(root)
            self.assertEqual(errors, [])
            self.assertEqual(summary["status"], "PASS")

            proc = subprocess.run(
                [sys.executable, str(LINT_SCRIPT), "--root", str(root), "--json"],
                capture_output=True,
                text=True,
            )
            self.assertEqual(proc.returncode, 0, proc.stderr)
            payload = json.loads(proc.stdout)
            self.assertEqual(payload["status"], "PASS")
            self.assertEqual(payload["error_count"], 0)

    def test_broken_relative_link_and_url_encoded_link(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _create_valid_skill(root)
            (root / "core" / "references" / "guide.md").write_text(
                "# Guide\n\n[Missing](no%20such%20file.md#sec)\n",
                encoding="utf-8",
            )
            errors, summary = lint_skill(root)
            self.assertEqual(summary["status"], "FAIL")
            self.assertEqual(summary["checks"]["markdown_links"], 1)
            self.assertTrue(any("no such file.md" in e for e in errors), errors)

    def test_bare_scripts_and_templates_paths_flagged(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _create_valid_skill(root)
            (root / "core" / "references" / "guide.md").write_text(
                "# Guide\n\n"
                "Run `python3 scripts/tool_a.py`.\n"
                "Use `templates/sample.json` and `templates/node.md`.\n",
                encoding="utf-8",
            )
            errors, summary = lint_skill(root)
            self.assertEqual(summary["status"], "FAIL")
            self.assertEqual(summary["checks"]["bare_paths"], 3, errors)
            self.assertTrue(any("scripts/tool_a.py" in e for e in errors))
            self.assertTrue(any("templates/sample.json" in e for e in errors))
            self.assertTrue(any("templates/node.md" in e for e in errors))

    def test_missing_skill_index_entries(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _create_valid_skill(root)
            (root / "core" / "scripts" / "unindexed_tool.py").write_text("# cli\n", encoding="utf-8")
            (root / "core" / "references" / "unindexed-ref.md").write_text("# ref\n", encoding="utf-8")

            errors, summary = lint_skill(root)
            self.assertEqual(summary["status"], "FAIL")
            self.assertEqual(summary["checks"]["skill_index"], 2, errors)
            self.assertTrue(any("unindexed_tool.py" in e for e in errors))
            self.assertTrue(any("unindexed-ref.md" in e for e in errors))

    def test_invalid_template_json(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _create_valid_skill(root)
            (root / "core" / "templates" / "broken.json").write_text("{bad json", encoding="utf-8")

            errors, summary = lint_skill(root)
            self.assertEqual(summary["status"], "FAIL")
            self.assertEqual(summary["checks"]["template_json"], 1, errors)
            self.assertTrue(any("broken.json" in e for e in errors))

    def test_invalid_or_missing_openai_yaml(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _create_valid_skill(root)
            yaml_path = root / "agents" / "openai.yaml"
            yaml_path.unlink()
            errors, summary = lint_skill(root)
            self.assertEqual(summary["checks"]["openai_yaml"], 1, errors)

            yaml_path.write_text("interface:\n  display_name: only\n", encoding="utf-8")
            errors, summary = lint_skill(root)
            self.assertEqual(summary["checks"]["openai_yaml"], 2, errors)
            self.assertTrue(any("short_description:" in e for e in errors))
            self.assertTrue(any("default_prompt:" in e for e in errors))


class ConfigPathsAndSensitiveTests(unittest.TestCase):
    def test_config_lookup_priority_and_legacy_fallback(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            primary_dir = base / "cs-aigc-video"
            legacy_dir = base / "cs-nh-skill"
            primary_dir.mkdir()
            legacy_dir.mkdir()

            legacy_file = legacy_dir / "local-prefs.json"
            legacy_file.write_text('{"video_model": "seedance-2.0"}', encoding="utf-8")

            with mock.patch.object(config_paths, "CONFIG_DIR_PRIMARY", primary_dir), \
                 mock.patch.object(config_paths, "CONFIG_DIR_LEGACY", legacy_dir), \
                 mock.patch.dict(os.environ, {}, clear=False):
                # Fallback to legacy when primary does not exist
                self.assertEqual(config_paths.find_config_file("local-prefs.json"), legacy_file)

                # Primary overrides legacy once present
                primary_file = primary_dir / "local-prefs.json"
                primary_file.write_text('{"video_model": "magi-2"}', encoding="utf-8")
                self.assertEqual(config_paths.find_config_file("local-prefs.json"), primary_file)

                # Explicit "none" disables lookup
                self.assertIsNone(config_paths.find_config_file("local-prefs.json", explicit="none"))

                # Env var overrides primary
                env_file = base / "custom.json"
                env_file.write_text('{"video_model": "magi-2"}', encoding="utf-8")
                with mock.patch.dict(os.environ, {"TEST_CFG_ENV": str(env_file)}):
                    self.assertEqual(
                        config_paths.find_config_file("local-prefs.json", env_vars=("TEST_CFG_ENV",)),
                        env_file,
                    )

    def test_validate_gala_sop_check_sensitive_opt_in(self) -> None:
        sample = (
            "### 节点 N01\n```text\n"
            "【节点元数据】\n节点编号：N01\n镜头样式：S1｜定场空景\n模型与规格：MAGI-2｜1080p 25fps｜16:9｜时长：5 秒\n前后衔接：开篇→下段\n"
            "【参考素材】\n@图1：办公室空景\n"
            "【整体设定】\n风格：S1\n画幅：16:9\n时长：5 秒\n"
            "【场景】\n参照 @图1，画面保证收益百分百通过。\n"
            "【角色】\n无（纯空景）。\n"
            "【镜头时间轴】\n0–5 秒｜起幅承接：开篇｜推镜 / 结束画面：定格\n"
            "【角色台词】\n无。\n【旁白】\n无。\n【声音设计】\n轻音乐。\n"
            "【约束】\n1. 【本镜专属禁忌】：无人。 2. 一致、无水印、无闪烁、结尾保持。\n```\n"
        )
        # Default mode: check_sensitive=False does not emit sensitive warnings
        errs_off, warns_off, summ_off = validate_markdown(sample)
        self.assertEqual(errs_off, [])
        self.assertNotIn("sensitive_checked", summ_off)
        self.assertFalse(any("敏感词预检" in w for w in warns_off))

        # Opt-in mode: check_sensitive=True detects marketing claim as warning
        errs_on, warns_on, summ_on = validate_markdown(sample, check_sensitive=True, source_name="sample.md")
        self.assertEqual(errs_on, [])
        self.assertTrue(summ_on.get("sensitive_checked"))
        self.assertGreaterEqual(len(summ_on.get("sensitive_hits", [])), 1)
        self.assertTrue(any("敏感词预检复核" in w for w in warns_on), warns_on)

        # Severe hit triggers error when check_sensitive=True
        severe = sample.replace("画面保证收益百分百通过", "未成年人性暗示")
        errs_sev, _, _ = validate_markdown(severe, check_sensitive=True, source_name="severe.md")
        self.assertTrue(any("敏感词预检暂停" in e for e in errs_sev), errs_sev)


if __name__ == "__main__":
    unittest.main()
