# -*- coding: utf-8 -*-
"""本机私有配置文件路径统一解析工具。

优先查找 `~/.config/cs-aigc-video/<filename>`，若不存在则自动向后兼容回退到
`~/.config/cs-nh-skill/<filename>`；同时支持显式路径参数与环境变量覆盖。
"""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any, Dict, Optional, Sequence, Tuple

CONFIG_DIR_PRIMARY = Path("~/.config/cs-aigc-video")
CONFIG_DIR_LEGACY = Path("~/.config/cs-nh-skill")

VIDEO_MODEL_ENV_VARS: Tuple[str, ...] = ("CS_AIGC_VIDEO_MODEL", "CS_NH_VIDEO_MODEL")
BUSINESS_RULES_ENV_VARS: Tuple[str, ...] = ("CS_AIGC_BUSINESS_RULES", "CS_NH_BUSINESS_RULES")


def get_env_value(env_vars: Sequence[str]) -> str:
    """按优先级返回第一个非空环境变量值。"""
    for key in env_vars:
        val = os.environ.get(key, "").strip()
        if val:
            return val
    return ""


def find_config_file(
    filename: str,
    explicit: Optional[str] = None,
    env_vars: Sequence[str] = (),
) -> Optional[Path]:
    """按优先级查找本机私有配置文件。

    优先级：
    1. explicit 显式路径（传 "none" 表示禁用读取）
    2. env_vars 中的环境变量路径
    3. ~/.config/cs-aigc-video/<filename>
    4. ~/.config/cs-nh-skill/<filename>（向后兼容旧目录）
    """
    if explicit and explicit.strip().lower() == "none":
        return None

    candidates: list[Optional[str]] = [explicit]
    for key in env_vars:
        candidates.append(os.environ.get(key))
    candidates.append(str(CONFIG_DIR_PRIMARY / filename))
    candidates.append(str(CONFIG_DIR_LEGACY / filename))

    for cand in candidates:
        if not cand or not str(cand).strip():
            continue
        p = Path(str(cand).strip()).expanduser()
        if p.is_file():
            return p
    return None


def load_json_config(
    filename: str,
    explicit: Optional[str] = None,
    env_vars: Sequence[str] = (),
) -> Tuple[Optional[Dict[str, Any]], Optional[Path]]:
    """查找并读取 JSON 配置文件，返回 (dict_or_none, path_or_none)。"""
    path = find_config_file(filename, explicit=explicit, env_vars=env_vars)
    if not path:
        return None, None
    return json.loads(path.read_text(encoding="utf-8")), path
