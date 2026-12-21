#!/usr/bin/env python3
"""cs-aigc-video Skill 静态体检脚本（零第三方依赖）。

校验项：
1. 全库 `.md` 文件（跳过 `core/references/master-prompts/`）中的内部相对链接存在性（支持 `%20` URL 解码，忽略 `http(s)://`、`#anchor`、`mailto:`）。
2. 全库 `.md` 文件（跳过 `core/references/master-prompts/`）禁止残留裸 `scripts/*.py`（未带 `core/` 或 `packs/biography/` 前缀）或裸 `templates/*.json` / `templates/*.md`（未带 `core/` 或 `../` 前缀）。
3. `SKILL.md` 索引完整性：覆盖 `core/scripts/` 下所有非测试入口 `.py` 脚本与 `core/references/` 下的核心参考文档。
4. `core/templates/*.json` 全部为合法 JSON。
5. `agents/openai.yaml` 存在、非空且包含基础字段。
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import urllib.parse
from pathlib import Path
from typing import Any, Dict, List, Tuple

DEFAULT_SKILL_ROOT = Path(__file__).resolve().parents[2]

INTERNAL_HELPER_SCRIPTS = {
    "__init__.py",
    "config_paths.py",
    "video_risk.py",
}

MD_LINK_RE = re.compile(r"!?\[[^\]]*\]\(([^)\n]+)\)")
INLINE_CODE_RE = re.compile(r"`[^`]*`")
SCRIPT_PATH_RE = re.compile(r"(?P<prefix>(?:[A-Za-z0-9_.-]+/)*)scripts/(?P<file>[A-Za-z0-9_.-]+\.py)\b")
TEMPLATE_PATH_RE = re.compile(r"(?P<prefix>(?:[A-Za-z0-9_.-]+/)*)templates/(?P<file>[A-Za-z0-9_.-]+\.(?:json|md))\b")

IGNORED_SCHEMES = ("http://", "https://", "mailto:", "tel:", "data:", "javascript:")
REQUIRED_OPENAI_YAML_KEYS = ("interface:", "display_name:", "short_description:", "default_prompt:")


def _is_skipped_md(md_path: Path, root: Path) -> bool:
    rel_parts = md_path.relative_to(root).parts
    if any(part.startswith(".") for part in rel_parts):
        return True
    if len(rel_parts) >= 3 and rel_parts[:3] == ("core", "references", "master-prompts"):
        return True
    return False


def _iter_markdown_files(root: Path) -> List[Path]:
    return sorted(
        p for p in root.rglob("*.md")
        if p.is_file() and not _is_skipped_md(p, root)
    )


def _extract_link_target(raw_target: str) -> str:
    target = raw_target.strip()
    if not target:
        return ""
    if target.startswith("<") and ">" in target:
        return target[1 : target.index(">")].strip()
    # 去除可选链接标题，如 path/to/file.md "title"
    parts = target.split()
    return parts[0] if parts else ""


def check_markdown_links(root: Path) -> List[str]:
    errors: List[str] = []
    for md_path in _iter_markdown_files(root):
        rel_md = md_path.relative_to(root).as_posix()
        in_fence = False
        for line_no, raw_line in enumerate(md_path.read_text(encoding="utf-8").splitlines(), 1):
            stripped = raw_line.strip()
            if stripped.startswith("```"):
                in_fence = not in_fence
                continue
            if in_fence:
                continue
            line = INLINE_CODE_RE.sub("", raw_line)
            for match in MD_LINK_RE.finditer(line):
                target = _extract_link_target(match.group(1))
                if not target or target.startswith("#"):
                    continue
                low = target.lower()
                if low.startswith(IGNORED_SCHEMES):
                    continue
                path_part = target.split("#", 1)[0].split("?", 1)[0]
                if not path_part:
                    continue
                decoded = urllib.parse.unquote(path_part)
                resolved = (md_path.parent / decoded).resolve()
                if not resolved.exists():
                    errors.append(
                        f"[LINK] {rel_md}:L{line_no} 失效相对链接：({target}) -> 解析路径不存在（{decoded}）"
                    )
    return errors


def check_bare_paths(root: Path) -> List[str]:
    errors: List[str] = []
    for md_path in _iter_markdown_files(root):
        rel_md = md_path.relative_to(root).as_posix()
        for line_no, raw_line in enumerate(md_path.read_text(encoding="utf-8").splitlines(), 1):
            for match in SCRIPT_PATH_RE.finditer(raw_line):
                prefix = match.group("prefix")
                fname = match.group("file")
                # 忽略绝对路径（如 /Users/.../scripts/foo.py）
                if match.start() > 0 and raw_line[match.start() - 1] == "/":
                    continue
                if prefix.endswith("core/") or prefix.endswith("packs/biography/") or "../" in prefix:
                    continue
                errors.append(
                    f"[BARE_PATH] {rel_md}:L{line_no} 禁止残留裸脚本路径 `{prefix}scripts/{fname}`"
                    "（请改为 `core/scripts/...` 或 `packs/biography/scripts/...`）"
                )

            for match in TEMPLATE_PATH_RE.finditer(raw_line):
                prefix = match.group("prefix")
                fname = match.group("file")
                if match.start() > 0 and raw_line[match.start() - 1] == "/":
                    continue
                if prefix.endswith("core/") or "../" in prefix or prefix.startswith("packs/"):
                    continue
                # 允许题材包目录内指向本包真实存在的相对模板链接（如 packs/biography/pack.md -> ./templates/biography-fact-sheet.md）
                if prefix in ("", "./") and md_path.parent != root and (md_path.parent / "templates" / fname).exists():
                    continue
                errors.append(
                    f"[BARE_PATH] {rel_md}:L{line_no} 禁止残留裸模板路径 `{prefix}templates/{fname}`"
                    "（请改为 `core/templates/...` 或相对 `../templates/...`）"
                )
    return errors


def check_skill_index(root: Path) -> List[str]:
    errors: List[str] = []
    skill_md = root / "SKILL.md"
    if not skill_md.is_file():
        return ["[INDEX] 缺少根目录 SKILL.md 文件"]

    skill_text = skill_md.read_text(encoding="utf-8")

    scripts_dir = root / "core" / "scripts"
    if scripts_dir.is_dir():
        for py_file in sorted(scripts_dir.glob("*.py")):
            name = py_file.name
            if name.startswith("test_") or name in INTERNAL_HELPER_SCRIPTS:
                continue
            if name not in skill_text:
                errors.append(f"[INDEX] SKILL.md 未索引入口脚本：core/scripts/{name}")

    refs_dir = root / "core" / "references"
    if refs_dir.is_dir():
        for ref_file in sorted(refs_dir.glob("*.md")):
            name = ref_file.name
            if name not in skill_text and urllib.parse.quote(name) not in skill_text:
                errors.append(f"[INDEX] SKILL.md 未索引核心参考文档：core/references/{name}")

    return errors


def check_template_json(root: Path) -> List[str]:
    errors: List[str] = []
    templates_dir = root / "core" / "templates"
    if not templates_dir.is_dir():
        return errors
    for json_file in sorted(templates_dir.glob("*.json")):
        rel = json_file.relative_to(root).as_posix()
        try:
            json.loads(json_file.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            errors.append(f"[JSON] {rel} 不是合法 JSON：{exc}")
    return errors


def check_openai_yaml(root: Path) -> List[str]:
    yaml_path = root / "agents" / "openai.yaml"
    if not yaml_path.is_file():
        return ["[YAML] 缺少 agents/openai.yaml 文件"]
    content = yaml_path.read_text(encoding="utf-8")
    if not content.strip():
        return ["[YAML] agents/openai.yaml 内容为空"]
    errors: List[str] = []
    for key in REQUIRED_OPENAI_YAML_KEYS:
        if not re.search(rf"^\s*{re.escape(key)}", content, re.M):
            errors.append(f"[YAML] agents/openai.yaml 缺少基础字段：{key}")
    return errors


def lint_skill(root: Path) -> Tuple[List[str], Dict[str, Any]]:
    root = root.resolve()
    checks = {
        "markdown_links": check_markdown_links(root),
        "bare_paths": check_bare_paths(root),
        "skill_index": check_skill_index(root),
        "template_json": check_template_json(root),
        "openai_yaml": check_openai_yaml(root),
    }
    errors = [err for errs in checks.values() for err in errs]
    summary = {
        "root": str(root),
        "status": "PASS" if not errors else "FAIL",
        "error_count": len(errors),
        "checks": {name: len(errs) for name, errs in checks.items()},
        "errors": errors,
    }
    return errors, summary


def main() -> int:
    parser = argparse.ArgumentParser(description="cs-aigc-video Skill 静态体检脚本")
    parser.add_argument(
        "--root",
        type=Path,
        default=DEFAULT_SKILL_ROOT,
        help="Skill 根目录路径（默认指向 cs-aigc-video/）",
    )
    parser.add_argument("--json", action="store_true", help="以 JSON 格式输出体检报告")
    args = parser.parse_args()

    if not args.root.exists():
        print(f"[ERROR] 目录不存在：{args.root}", file=sys.stderr)
        return 2

    errors, summary = lint_skill(args.root)
    if args.json:
        print(json.dumps(summary, ensure_ascii=False, indent=2))
    else:
        print(f"=== Skill 静态体检报告：{summary['root']} ===")
        for name, count in summary["checks"].items():
            mark = "PASS" if count == 0 else f"FAIL ({count})"
            print(f"  - {name}: {mark}")
        for err in errors:
            print(f"  [ERROR] {err}")
        print(f"结论：{summary['status']}（Error={summary['error_count']}）")
    return 0 if not errors else 1


if __name__ == "__main__":
    sys.exit(main())
