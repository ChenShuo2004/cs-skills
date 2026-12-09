#!/usr/bin/env python3
"""9:16 竖屏真人口播 Remotion 工程脚手架初始化器（MIT Clean-Room）

功能：
  - 从 assets/remotion-starter 复制干净的 MIT TypeScript/Remotion 工程骨架；
  - 写入封存视觉母版与陈硕视觉规范配色的 art-direction.json；
  - 初始化 glossary.tsv、gate/ 目录与 MIT 本地合成微音效 public/sfx/*.wav；
  - 支持 --clone-modules <已有 node_modules>：在 macOS APFS 上用 `cp -cR` 零磁盘占用秒级克隆依赖。
"""
from __future__ import annotations

import argparse
import json
import platform
import shutil
import subprocess
import sys
from pathlib import Path

SKILL_ROOT = Path(__file__).resolve().parents[1]
STARTER_DIR = SKILL_ROOT / "assets" / "remotion-starter"

sys.path.insert(0, str(SKILL_ROOT / "scripts"))
from pack_gate import synthesize_mit_sfx  # noqa: E402

PALETTE_PRESETS = {
    "obsidian-amber": {
        "referenceIds": ["P03", "P05"],
        "name": "曜石暖琥珀",
        "canvasBg": "#0D1015",
        "cardBg": "#161B24",
        "primaryText": "#F5F5F0",
        "mutedText": "#94A3B8",
        "accent": "#F5C451",
        "danger": "#E04F3E",
    },
    "paper-vermilion": {
        "referenceIds": ["P04", "F02"],
        "name": "宣纸信号朱砂",
        "canvasBg": "#161412",
        "cardBg": "#F6F1E7",
        "primaryText": "#FFFFFF",
        "mutedText": "#A8A29E",
        "accent": "#E04F3E",
        "danger": "#DC2626",
    },
    "slate-emerald": {
        "referenceIds": ["F01", "F06"],
        "name": "青岩瑞士翡翠",
        "canvasBg": "#0B1319",
        "cardBg": "#13202B",
        "primaryText": "#F1F5F9",
        "mutedText": "#64748B",
        "accent": "#34D399",
        "danger": "#F43F5E",
    },
}


def parse_title_spec(raw_title: str) -> dict:
    parts = [p.strip() for p in raw_title.split("|")]
    return {
        "line1": parts[0] if len(parts) >= 1 and parts[0] else "核心判断第一行",
        "line2": parts[1] if len(parts) >= 2 else "",
        "english": (parts[2].lower() if len(parts) >= 3 else ""),
        "durationSec": 7.5,
    }


def clone_node_modules(src_modules: Path, dst_modules: Path) -> str:
    if not src_modules.exists() or not src_modules.is_dir():
        raise FileNotFoundError(f"指定的共享 node_modules 不存在: {src_modules}")
    if dst_modules.exists():
        return "already_exists"
    if platform.system() == "Darwin":
        res = subprocess.run(["cp", "-cR", str(src_modules), str(dst_modules)], capture_output=True, text=True)
        if res.returncode == 0:
            return "apfs_cow_cloned"
    shutil.copytree(src_modules, dst_modules, symlinks=True)
    return "copied"


def scaffold_project(
    target_dir: Path,
    mode: str,
    palette_id: str,
    title_raw: str,
    clone_modules: Path | None = None,
) -> dict:
    if target_dir.exists() and any(target_dir.iterdir()):
        raise FileExistsError(f"目标目录已存在且非空，拒绝覆盖: {target_dir}")

    shutil.copytree(STARTER_DIR, target_dir)
    for sub_name in ("_work", "gate", "out", "public/img", "public/sfx"):
        (target_dir / sub_name).mkdir(parents=True, exist_ok=True)

    palette = PALETTE_PRESETS[palette_id]
    title_obj = parse_title_spec(title_raw)
    art_direction = {
        "schemaVersion": 1,
        "visualMode": mode,
        "canvas": {"width": 1080, "height": 1920, "fps": 30},
        "paletteId": palette_id,
        "palette": palette,
        "fonts": {
            "displaySerif": '"Source Han Serif SC", "Noto Serif CJK SC", "Songti SC", "STSong", serif',
            "bodySans": '"PingFang SC", "Source Han Sans SC", "Noto Sans CJK SC", "Microsoft YaHei", sans-serif',
            "mono": '"JetBrains Mono", "SF Mono", "Menlo", monospace',
        },
        "safeZones": {
            "topEvidenceY": [120, 720],
            "behindKeywordY": [420, 880],
            "pipCircleRect": [716, 320, 296, 296],
            "captionTopY": 1445,
        },
        "openingTitle": title_obj,
    }
    (target_dir / "art-direction.json").write_text(json.dumps(art_direction, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (target_dir / "src" / "project-config.json").write_text(json.dumps(art_direction, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    glossary_path = target_dir / "glossary.tsv"
    if not glossary_path.exists():
        glossary_path.write_text("# 错词\t正词\t英文约定\n作品级\t作品集\tportfolio\n", encoding="utf-8")

    sfx_report = synthesize_mit_sfx(target_dir / "public" / "sfx")
    modules_state = "not_installed"
    if clone_modules:
        modules_state = clone_node_modules(clone_modules, target_dir / "node_modules")

    return {
        "status": "scaffolded",
        "project": str(target_dir),
        "mode": mode,
        "palette": palette_id,
        "sfx": list(sfx_report["files"].keys()),
        "nodeModules": modules_state,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="创建 MIT 版 9:16 竖屏真人口播 Remotion 包装工程")
    parser.add_argument("project", type=Path)
    parser.add_argument("--mode", choices=["behind-keyword", "pip-graph", "stage-overlay"], default="behind-keyword")
    parser.add_argument("--palette", choices=list(PALETTE_PRESETS.keys()), default="obsidian-amber")
    parser.add_argument("--title", type=str, default="核心判断第一行|补充语境第二行|core judgment")
    parser.add_argument("--clone-modules", type=Path, default=None, help="可选：从现有 Remotion 工程 APFS 秒级克隆 node_modules")
    args = parser.parse_args()

    res = scaffold_project(args.project, args.mode, args.palette, args.title, args.clone_modules)
    print(json.dumps(res, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
