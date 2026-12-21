#!/usr/bin/env python3
"""CS 年会视频提示词与全流程制作手册自动校验器（默认对齐 MAGI-2 4–30s 动态节点 & 9+1 模块规范）。

核心检查项：
1. 节点完整性：检测升级版 9+1 模块节点（【节点元数据】【参考素材】【整体设定】【场景】【角色】【镜头时间轴】【角色台词】【旁白】【声音设计】【约束】），同时兼容旧版 Seedance 2.0 五段式 OUTPUT；
2. 节点时长边界与闭合：单节点时长 T 必须满足 4 <= T <= 30 整数秒（实战推荐 4–30s），禁止多节点全片一律 15s 机械平分；若文档或命令行声明了目标总片长，强制校验 ∑T_i == 目标总片长；
3. S0–S5 镜头样式匹配与空景纪律：校验【节点元数据】声明 S0–S5 且与节点时长区间一致；纯空景/无人节点严禁挂载人物参考图；未出场角色严禁挂载；
4. T > 20s 长节点防漂移硬规则：时间轴分段数必须满足 K >= max(4, ceil(T/8))（严禁只粗写 3 段），必须挂载 @场景地图（俯瞰动线图），且【约束】须强化后半程防漂移；
5. 参考素材槽位纪律：从 @图1（或 @图片1）独立连续递增无跳号重号，MAGI-2 单节点硬上限 <= 10 张，零悬空引用，双造型三视图显式绑定「上半部分/下半部分」，拦截首尾帧截图接力与未裁切移动连环格；
6. 台词与旁白条件折叠及错开校验：无对白/无旁白折叠为「无」时严禁残留「口型同步」引导词；有台词/旁白时校验时间戳落在 [0, T] 内、符合自然语速，且角色台词与画外音旁白时间不重叠；
7. 【约束】置顶排雷与防污染：第 1 条必须置顶「1. 【本镜专属禁忌】」，挂载 @场景地图 时必须禁止成片出现俯视平面地图/圆点/虚线圆/箭头/标注；
8. 公域获客花字表防限流导流违禁词拦截。
"""

from __future__ import annotations

import argparse
import json
import math
import os
import re
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional, Set, Tuple

from config_paths import (
    CONFIG_DIR_LEGACY,
    CONFIG_DIR_PRIMARY,
    VIDEO_MODEL_ENV_VARS,
    find_config_file,
    get_env_value,
)
from prompt_review import review as review_sensitive
from speech_integrity import parse_speech, validate_ledger

LOCAL_PREFS_PATH = CONFIG_DIR_PRIMARY / "local-prefs.json"
LEGACY_LOCAL_PREFS_PATH = CONFIG_DIR_LEGACY / "local-prefs.json"
VIDEO_MODEL_ENV = "CS_AIGC_VIDEO_MODEL"
LEGACY_VIDEO_MODEL_ENV = "CS_NH_VIDEO_MODEL"

SHOT_STYLE_RANGES: Dict[str, Tuple[int, int]] = {
    "S0": (4, 6),
    "S1": (4, 8),
    "S2": (7, 14),
    "S3": (12, 22),
    "S4": (23, 30),
    "S5": (23, 30),
}

KNOWN_MODULES = (
    "节点元数据",
    "参考素材",
    "整体设定",
    "场景",
    "角色",
    "镜头时间轴",
    "角色台词",
    "旁白",
    "声音设计",
    "声音",
    "约束 / 限制",
    "约束/限制",
    "约束",
    "限制",
    "气泡卡片 / 台词 / 字幕",
    "执行注意",
    "衔接设计",
)

MODULE_HEADER_RE = re.compile(
    r"^\s*【(" + "|".join(re.escape(m) for m in KNOWN_MODULES) + r")】\s*(.*)$"
)

REF_DECL_RE = re.compile(r"@图(?:片)?(\d+)\s*[：:]\s*((?:(?!@图(?:片)?\d+\s*[：:])[^\t\n])+)")
REF_RANGE_RE = re.compile(r"@图(?:片)?(\d+)\s*(?:至|到|—|–|-|~|～)\s*(?:@图(?:片)?)?(\d+)")
REF_SINGLE_RE = re.compile(r"@图(?:片)?(\d+)")

LINE_TIMECODE_RE = re.compile(
    r"^\s*(?:[-*•]\s*)?(\d+(?:\.\d+)?)\s*(?:—|–|-|~|～)\s*(\d+(?:\.\d+)?)\s*(?:秒|s)\s*[｜|]\s*(.+)$",
    re.M,
)
BRACKET_TIMECODE_RE = re.compile(r"【\s*(\d+(?:\.\d+)?)\s*(?:—|–|-|~|～)\s*(\d+(?:\.\d+)?)\s*秒\s*】")

TARGET_TOTAL_RE = re.compile(
    r"(?:目标总片长|目标总时长|目标片长|全片目标时长|总时长(?:与画幅)?|总片长)\*{0,2}\s*[：:]\s*\*{0,2}\s*(\d+)\s*(?:秒|s)"
)


def detect_video_model(md_text: str, explicit: Optional[str] = None) -> str:
    """解析校验用视频模型：命令行 > 文档显式声明 > 环境变量 > 本机 local-prefs.json > magi-2（默认）。"""
    def _norm(val: str) -> str:
        low = val.strip().lower()
        if "seedance" in low:
            return "seedance-2.0"
        if "magi" in low:
            return "magi-2"
        return low or "magi-2"

    if explicit and explicit.strip():
        return _norm(explicit)
    if re.search(r"\bMAGI-?2\b", md_text, re.I):
        return "magi-2"
    if re.search(r"\bSeedance\b", md_text, re.I):
        return "seedance-2.0"
    env_val = get_env_value(VIDEO_MODEL_ENV_VARS)
    if env_val:
        return _norm(env_val)
    p = find_config_file("local-prefs.json")
    if p is not None:
        try:
            prefs = json.loads(p.read_text(encoding="utf-8"))
            raw = str(prefs.get("video_model") or prefs.get("video_model_label") or prefs.get("model") or "").strip()
            if raw:
                return _norm(raw)
        except Exception:
            pass
    return "magi-2"


def detect_target_total_duration(md_text: str, explicit: Optional[int] = None) -> Optional[int]:
    if explicit is not None and explicit > 0:
        return int(explicit)
    # 扫描文档头部前 60 行全局规格声明
    head = "\n".join(md_text.splitlines()[:60])
    m = TARGET_TOTAL_RE.search(head)
    if m:
        return int(m.group(1))
    return None


def extract_used_refs(text: str) -> Set[int]:
    used: Set[int] = set()
    for m in REF_RANGE_RE.finditer(text):
        start, end = int(m.group(1)), int(m.group(2))
        if start <= end and (end - start) <= 30:
            used.update(range(start, end + 1))
    for m in REF_SINGLE_RE.finditer(text):
        used.add(int(m.group(1)))
    return used


def count_spoken_chars(text: str) -> int:
    cjk_or_digit = len(re.findall(r"[\u4e00-\u9fff\d]", text))
    en_words = len(re.findall(r"[A-Za-z]+", text))
    return cjk_or_digit + int(math.ceil(en_words * 1.5))


def parse_modules(block_lines: List[str]) -> Dict[str, str]:
    modules: Dict[str, List[str]] = {}
    cur_key: Optional[str] = None
    for raw in block_lines:
        m = MODULE_HEADER_RE.match(raw)
        if m:
            key = m.group(1).strip()
            if key in ("约束 / 限制", "约束/限制"):
                key = "约束"
            cur_key = key
            modules.setdefault(cur_key, [])
            rest = m.group(2).strip()
            if rest:
                modules[cur_key].append(rest)
        elif cur_key is not None:
            modules[cur_key].append(raw)
    return {k: "\n".join(v).strip() for k, v in modules.items()}


def split_segments(md_text: str) -> List[Dict[str, Any]]:
    """优先提取 9+1 模块视频节点；若无则回退提取旧版『## 参考素材 + ## OUTPUT』段落。"""
    lines = md_text.splitlines()
    magi_segments: List[Dict[str, Any]] = []

    current_title = "未命名节点"
    in_fence = False
    i = 0
    n = len(lines)

    while i < n:
        raw = lines[i]
        stripped = raw.strip()

        if stripped.startswith("```"):
            in_fence = not in_fence
            i += 1
            continue

        if re.match(r"^#{1,4}\s+", stripped) and not re.match(r"^#{2,4}\s*(参考素材|OUTPUT)\b", stripped):
            current_title = re.sub(r"^#{1,4}\s+", "", stripped).strip()
            i += 1
            continue

        m_hdr = MODULE_HEADER_RE.match(raw)
        if m_hdr and m_hdr.group(1) in ("节点元数据", "参考素材"):
            start_line = i + 1
            seg_title = current_title
            started_in_fence = in_fence
            buf: List[str] = [raw]
            seen_timeline_or_setting = False
            i += 1
            while i < n:
                cur_raw = lines[i]
                cur_strip = cur_raw.strip()
                if started_in_fence and cur_strip.startswith("```"):
                    in_fence = False
                    i += 1
                    break
                if not started_in_fence:
                    if cur_strip.startswith("```") or cur_strip == "---" or re.match(r"^#{1,4}\s+", cur_strip):
                        break
                sub_m = MODULE_HEADER_RE.match(cur_raw)
                if sub_m:
                    mname = sub_m.group(1)
                    if mname in ("整体设定", "镜头时间轴"):
                        seen_timeline_or_setting = True
                    if mname == "节点元数据" or (mname == "参考素材" and seen_timeline_or_setting):
                        break
                buf.append(cur_raw)
                i += 1

            mods = parse_modules(buf)
            if "参考素材" in mods and ("整体设定" in mods or "镜头时间轴" in mods):
                magi_segments.append(
                    {
                        "format": "magi9",
                        "title": seg_title,
                        "ref_line": start_line,
                        "out_line": start_line,
                        "modules": mods,
                        "raw_text": "\n".join(buf),
                    }
                )
            continue

        i += 1

    if magi_segments:
        return magi_segments

    # 回退兼容旧版『## 参考素材』+『## OUTPUT』格式
    legacy_segments: List[Dict[str, Any]] = []
    current_title = "未命名段落"
    i = 0
    while i < n:
        line = lines[i].strip()
        if re.match(r"^#{1,3}\s+", line) and not re.match(r"^#{2,3}\s*(参考素材|OUTPUT)\b", line):
            current_title = re.sub(r"^#{1,3}\s+", "", line).strip()

        if re.match(r"^#{2,3}\s*参考素材", line):
            ref_start_line = i + 1
            ref_lines: List[str] = []
            i += 1
            while i < n and not re.match(r"^#{1,3}\s+", lines[i].strip()):
                ref_lines.append(lines[i])
                i += 1
            if i < n and re.match(r"^#{2,3}\s*OUTPUT", lines[i].strip()):
                out_start_line = i + 1
                out_lines: List[str] = []
                i += 1
                while i < n and not re.match(r"^#{1,3}\s+", lines[i].strip()):
                    out_lines.append(lines[i])
                    i += 1
                legacy_segments.append(
                    {
                        "format": "legacy_output",
                        "title": current_title,
                        "ref_line": ref_start_line,
                        "out_line": out_start_line,
                        "ref_text": "\n".join(ref_lines),
                        "out_text": "\n".join(out_lines),
                    }
                )
                continue
        i += 1
    return legacy_segments


def _parse_duration_token(text: str) -> Optional[Tuple[str, float]]:
    m = re.search(r"时长\s*[：:]\s*([+-]?\d+(?:\.\d+)?)\s*(?:秒|s)\b", text, re.I)
    if not m:
        m = re.search(r"(?:严格\s*)?([+-]?\d+(?:\.\d+)?)\s*(?:秒|s)\b", text, re.I)
    if not m:
        return None
    raw = m.group(1)
    return raw, float(raw)


def _check_common_ref_rules(
    tag: str,
    ref_text: str,
    body_text: str,
    limit_text: str,
    is_magi: bool,
    errors: List[str],
    warnings: List[str],
) -> Dict[int, str]:
    if re.search(r"尾帧|首帧截图|起止帧截图", ref_text):
        errors.append(f"{tag} 参考素材不得使用首尾帧截图接力，请改用已审场景/角色参考。")
    if re.search(r"移动连环格|未裁切.{0,10}(?:连环|宫格|分镜)|motion_sheet|连环分镜格", ref_text, re.I):
        errors.append(f"{tag} 未裁切的移动连环格不得直接喂给视频模型，请先用 blocking_map.py split-grid 裁切去缝为独立单张图再上传。")

    for line in body_text.splitlines():
        if any(neg in line for neg in ["不使用", "不采用", "禁止", "严禁", "不绑定", "不依赖", "无需", "不导出", "无尾帧"]):
            continue
        if re.search(r"(?:导出|截取|承接|上传|作为).{0,25}尾帧|尾帧.{0,25}(?:接力|作为|上传)|(?:采用|使用|启用)首尾帧", line):
            errors.append(f"{tag} 检测到首尾帧模式或尾帧接力依赖，请使用起幅承接与结束画面自然剪辑。")

    decls = [(int(m.group(1)), m.group(2).strip()) for m in REF_DECL_RE.finditer(ref_text)]
    if not decls:
        errors.append(f"{tag} 参考素材未声明任何『@图N：描述』（或『@图片N：描述』）条目。")
        return {}

    nums = [d[0] for d in decls]
    expected = list(range(1, len(nums) + 1))
    if nums != expected:
        errors.append(f"{tag} 参考素材编号必须从 @图1 连续递增无跳号/重号，当前为：{nums}。")

    decl_map = {num: desc for num, desc in decls}
    if is_magi and len(decls) > 10:
        errors.append(f"{tag} 目标模型为 MAGI-2，单节点 refImages 硬上限为 10 张，当前声明了 {len(decls)} 张，请精简或拆节点。")

    used_all = extract_used_refs(body_text)
    dangling = sorted(u for u in used_all if u not in decl_map)
    if dangling:
        errors.append(f"{tag} 正文引用了本节点未声明的参考图：{['@图' + str(x) for x in dangling]}。")

    unused = sorted(k for k in decl_map if k not in used_all)
    if unused:
        warnings.append(f"{tag} 参考素材中已声明但未在正文显式点名的参考图：{['@图' + str(x) for x in unused]}。")

    has_dual = any(("双造型" in desc or "换装三视图" in desc) for desc in decl_map.values())
    if has_dual and not ("上半部分" in (ref_text + "\n" + body_text) or "下半部分" in (ref_text + "\n" + body_text)):
        errors.append(f"{tag} 参考素材包含『双造型/换装三视图』，但未显式写明『上半部分』或『下半部分』服装绑定，易导致串衣。")

    has_blocking_map = any(
        re.search(r"场景地图|俯瞰|俯视.{0,8}(?:动线|启动|调度|布局)|圆形.{0,6}(?:启动|动线|参照)|动线启动图|blocking", desc, re.I)
        for desc in decl_map.values()
    )
    if has_blocking_map:
        if not any(
            re.search(r"仅作|参照|不可.{0,6}出现|不直接入成片|不入成片|空间布局", desc)
            for desc in decl_map.values()
            if re.search(r"场景地图|俯瞰|俯视|启动图|动线|blocking", desc, re.I)
        ):
            warnings.append(f"{tag} 参考素材含 @场景地图/俯瞰动线图，建议在描述中注明『仅作空间布局与走位参照，不直接入成片』。")
        if not re.search(r"(?:禁止|严禁|不得|不出现|不可).{0,30}(?:俯视|俯瞰|平面地图|平面图|圆点|虚线圆|箭头|标注)", limit_text):
            errors.append(
                f"{tag} 参考素材挂载了 @场景地图（俯瞰圆形动线启动图），但【约束/限制】未写明禁止成片出现俯视图/平面地图/圆点/虚线圆/箭头/标注，极易污染视频画面。"
            )

    motion_kf_count = sum(
        1 for desc in decl_map.values() if re.search(r"移动关键帧|移动点位|起点态|途中态|落点态|_m\d+", desc, re.I)
    )
    if motion_kf_count > 3:
        warnings.append(
            f"{tag} 单节点挂载了 {motion_kf_count} 张移动关键帧，默认建议 2 张（起点+落点），复杂转折最多 3 张，避免挤占全能参考槽位。"
        )

    return decl_map


def _validate_magi9_segment(
    seg: Dict[str, Any],
    is_magi: bool,
    errors: List[str],
    warnings: List[str],
) -> Optional[float]:
    tag = f"[{seg['title']} (L{seg['ref_line']})]"
    mods: Dict[str, str] = seg["modules"]

    required_mods = [
        "节点元数据",
        "参考素材",
        "整体设定",
        "场景",
        "角色",
        "镜头时间轴",
        "角色台词",
        "旁白",
        "声音设计",
        "约束",
    ]
    for mname in required_mods:
        if mname not in mods:
            # 兼容旧命名回退检查
            if mname == "声音设计" and "声音" in mods:
                continue
            if mname == "约束" and "限制" in mods:
                continue
            errors.append(f"{tag} 缺少 9+1 标准镜头提示词必填模块：【{mname}】。")

    meta_text = mods.get("节点元数据", "")
    ref_text = mods.get("参考素材", "")
    setting_text = mods.get("整体设定", "")
    role_text = mods.get("角色", "")
    tl_text = mods.get("镜头时间轴", "")
    dlg_text = mods.get("角色台词", "")
    nar_text = mods.get("旁白", "")
    constraint_text = mods.get("约束") or mods.get("限制", "")

    body_without_ref = "\n".join(v for k, v in mods.items() if k != "参考素材")
    decl_map = _check_common_ref_rules(tag, ref_text, body_without_ref, constraint_text, is_magi, errors, warnings)

    # 1. 解析时长 T（4 <= T <= 30 整数秒）与镜头样式 S0–S5
    dur_setting = _parse_duration_token(setting_text)
    dur_meta = _parse_duration_token(meta_text)
    target_dur: Optional[float] = None

    chosen_tok = dur_setting or dur_meta
    if not chosen_tok:
        errors.append(f"{tag} 【整体设定】/【节点元数据】未写明节点时长（MAGI-2 需写明 4–30 秒整数时长）。")
    else:
        raw_dur, val_dur = chosen_tok
        target_dur = val_dur
        if "." in raw_dur or abs(val_dur - round(val_dur)) > 1e-6:
            errors.append(f"{tag} 节点时长必须为整数秒，检测到非整数时长：{raw_dur} 秒。")
        int_dur = int(round(val_dur))
        if is_magi:
            if not (4 <= int_dur <= 30):
                errors.append(f"{tag} MAGI-2 单节点时长必须满足 4 <= T <= 30 整数秒（本机规格 4–30s，实战推荐 4–30s），当前为 {int_dur} 秒。")
        else:
            if int_dur != 15:
                errors.append(f"{tag} Seedance 2.0 模式下单段标准时长需为 15 秒，当前为 {int_dur} 秒。")

    if dur_setting and dur_meta and abs(dur_setting[1] - dur_meta[1]) > 0.05:
        errors.append(
            f"{tag} 【节点元数据】时长（{dur_meta[0]}秒）与【整体设定】时长（{dur_setting[0]}秒）不一致。"
        )

    # 镜头样式 S0–S5 校验
    if meta_text:
        style_m = re.search(r"镜头样式\s*[：:]\s*(S[0-5])\b", meta_text, re.I) or re.search(r"\b(S[0-5])\s*[｜|]", meta_text)
        if not style_m:
            errors.append(f"{tag} 【节点元数据】未标明镜头样式档位（S0–S5）。")
        elif target_dur is not None and 4 <= target_dur <= 30:
            scode = style_m.group(1).upper()
            lo, hi = SHOT_STYLE_RANGES[scode]
            int_d = int(round(target_dur))
            if not (lo <= int_d <= hi):
                errors.append(
                    f"{tag} 镜头样式 {scode} 推荐时长区间为 {lo}–{hi} 秒，与当前节点时长 {int_d} 秒不匹配，请调整镜头样式或时长。"
                )
        if "衔接" not in meta_text:
            warnings.append(f"{tag} 【节点元数据】建议写明『前后衔接』承接与交接关系。")

    # 画幅与 9:16 安全区检查
    combined_spec = meta_text + "\n" + setting_text
    if not re.search(r"(?:16:9|9:16|21:9|4:3|3:4|1:1)", combined_spec):
        errors.append(f"{tag} 未在【节点元数据】或【整体设定】写明画幅（支持 16:9/9:16/21:9/4:3/3:4/1:1）。")
    if "9:16" in combined_spec and not ("3:4" in combined_spec or "22%" in combined_spec):
        warnings.append(f"{tag} 采用 9:16 竖屏但未注明『纵向中间 3:4 安全区（22%–78%）』，多平台分发可能被裁切。")

    # 2. 纯空景节点禁挂人物参考图 & 未出场角色检查
    def _is_char_ref_desc(desc: str) -> bool:
        cleaned = re.sub(r"[（(][^）)]*(?:严禁|禁止|不含|无人物|零人物)[^）)]*[）)]", "", desc)
        if re.search(r"空景|空镜|无人|主视觉|海报|道具|场景地图|俯瞰|俯视", cleaned) and not re.search(r"双造型|换装三视图", cleaned):
            return False
        return bool(re.search(r"双造型|换装三视图|角色|形象设定|形象参考|人物定妆", cleaned))

    is_empty_role = bool(re.match(r"^\s*无(?:\b|[（(。，])", role_text)) or ("纯空景" in role_text or "无人出场" in role_text or "纯主视觉" in role_text)
    if is_empty_role and decl_map:
        char_refs = [
            f"@图{num}({desc})"
            for num, desc in decl_map.items()
            if _is_char_ref_desc(desc)
        ]
        if char_refs:
            errors.append(f"{tag} 纯空景/无人出场节点严禁挂载人物参考图（防模型误塞人物），当前误挂了：{char_refs}。")
    elif decl_map and role_text:
        role_and_tl_refs = extract_used_refs(role_text + "\n" + tl_text)
        unmounted_cast = [
            f"@图{num}({desc})"
            for num, desc in decl_map.items()
            if _is_char_ref_desc(desc) and num not in role_and_tl_refs
        ]
        if unmounted_cast:
            errors.append(f"{tag} 未在本节点【角色】或【镜头时间轴】出场的人物严禁挂载参考图：{unmounted_cast}。")

    # 3. 【镜头时间轴】动态分段、起幅承接/结束画面、以及 T > 20s 防漂移硬规则
    tcs = [(float(m.group(1)), float(m.group(2)), m.group(3)) for m in LINE_TIMECODE_RE.finditer(tl_text)]
    if not tcs:
        tcs = [(float(m.group(1)), float(m.group(2)), "") for m in BRACKET_TIMECODE_RE.finditer(tl_text)]

    if not tcs:
        errors.append(f"{tag} 【镜头时间轴】未检测到形如『0–4 秒｜...』的分段精确时码。")
    else:
        if abs(tcs[0][0] - 0.0) > 1e-6:
            errors.append(f"{tag} 【镜头时间轴】首段未从 0 秒起算（当前起点：{tcs[0][0]}秒）。")
        if target_dur is not None and abs(tcs[-1][1] - target_dur) > 0.05:
            errors.append(
                f"{tag} 【镜头时间轴】末尾时间段终点（{tcs[-1][1]}秒）与节点设定时长（{int(round(target_dur))}秒）不一致。"
            )
        for idx in range(1, len(tcs)):
            if abs(tcs[idx][0] - tcs[idx - 1][1]) > 0.05:
                errors.append(
                    f"{tag} 【镜头时间轴】在 {tcs[idx - 1][1]}秒 与 {tcs[idx][0]}秒 之间断裂或重叠，时间轴必须连续闭合。"
                )

        if "起幅" not in tl_text:
            warnings.append(f"{tag} 【镜头时间轴】首段建议标明『起幅承接』（说明如何承接上一节点末帧动势或开篇起幅）。")
        if "结束画面" not in tl_text:
            errors.append(f"{tag} 【镜头时间轴】末段缺少『结束画面』（须明确最后一帧构图、角色姿态与环境状态以便跨节点衔接）。")

        if target_dur is not None and target_dur > 20:
            min_stages = max(4, int(math.ceil(target_dur / 8.0)))
            if len(tcs) < min_stages:
                errors.append(
                    f"{tag} 长节点（{int(round(target_dur))}秒 > 20秒）防漂移铁律：【镜头时间轴】严禁只粗写少段，"
                    f"阶段数必须满足 K >= max(4, ceil(T/8)) = {min_stages} 段（每 5–8 秒一个明确锚点），当前仅 {len(tcs)} 段。"
                )
            has_map = any(
                re.search(r"场景地图|俯瞰|俯视|动线|blocking", desc, re.I) for desc in decl_map.values()
            )
            if not is_empty_role and not has_map:
                errors.append(
                    f"{tag} 长节点（{int(round(target_dur))}秒 > 20秒）必须挂载 @场景地图（俯视布局点位与机位动线图）锁死空间防跳轴。"
                )

    # 4. 发声全文、区间、容量和同声/跨声道重叠检查。
    speech_records = []
    for channel, speech_text, label, max_rate in (
        ("dialogue", dlg_text, "角色台词", 5.2),
        ("narration", nar_text, "旁白", 5.0),
    ):
        records, speech_errors = parse_speech(speech_text, channel)
        errors.extend(f"{tag} {err}" for err in speech_errors)
        if re.match(r"^\s*无(?:\b|[（(。，])", speech_text) and re.search(r"口型.{0,10}同步", speech_text):
            errors.append(f"{tag} 无声节点【{label}】残留『口型同步』引导词。")
        for record in records:
            d0, d1 = record["start"], record["end"]
            if d0 < 0 or d0 >= d1 or (target_dur is not None and d1 > target_dur + 0.001):
                errors.append(f"{tag} 【{label}】时间区间 {d0}–{d1}秒 越界（节点时长 {target_dur}秒）。")
            chars_cnt = count_spoken_chars(record["text"])
            if d1 > d0:
                cps = chars_cnt / (d1 - d0)
                if cps > max_rate:
                    errors.append(f"{tag} 【{label}】{d0}–{d1}秒 共 {chars_cnt} 字（约 {cps:.1f} 字/秒），超过容量上限 {max_rate}，存在吞字截断风险；延长、拆段或提交精简稿确认。")
            if target_dur is not None and 0 <= target_dur - d1 < 0.3:
                warnings.append(f"{tag} 【{label}】尾句距节点结束不足 0.3 秒，建议预留 0.5–1 秒尾音缓冲。")
            if channel == "dialogue" and "多子镜头" in tl_text:
                for cp in [tc[1] for tc in tcs[:-1]]:
                    if d0 < cp - 0.15 and d1 > cp + 0.15:
                        warnings.append(f"{tag} 【角色台词】{d0}–{d1}秒 跨越子镜头切镜点（{cp}秒），请人工确认说话者可见与口型连续。")
            speech_records.append(record)
        if any(records[i]["start"] < records[i - 1]["start"] for i in range(1, len(records))):
            errors.append(f"{tag} 【{label}】时间行未按播出顺序排列。")
    speech_records.sort(key=lambda r: r["start"])
    for index, record in enumerate(speech_records):
        for earlier in speech_records[:index]:
            if min(record["end"], earlier["end"]) > max(record["start"], earlier["start"]) + 0.001:
                errors.append(f"{tag} 人声时间段重叠：{earlier['speaker']} {earlier['start']}–{earlier['end']}秒 与 {record['speaker']} {record['start']}–{record['end']}秒；接力分行错开，齐声使用一条群体台词。")

    # 5. 【约束】模块：置顶【本镜专属禁忌】+ 核心防崩 + 长镜头防漂移
    if constraint_text:
        if not re.search(r"^\s*1[\.、]\s*【本镜专属禁忌】", constraint_text, re.M):
            errors.append(f"{tag} 【约束】第 1 条必须置顶『1. 【本镜专属禁忌】：…』对齐 MAGI-2 正文排除机制。")
        for label, pat in [
            ("一致性锁定", r"一致"),
            ("无字幕/水印/额外文字", r"水印"),
            ("防闪烁/变形/穿模/瞬移", r"闪烁|变形|穿模|瞬移"),
            ("结尾画面保持与衔接预留", r"结尾|后续"),
        ]:
            if not re.search(pat, constraint_text):
                warnings.append(f"{tag} 【约束】建议保留硬约束项：{label}。")
        if target_dur is not None and target_dur > 20 and not is_empty_role:
            if not re.search(r"后半程|漂移|长镜头", constraint_text):
                errors.append(
                    f"{tag} 长节点（{int(round(target_dur))}秒 > 20秒）【约束】必须专门强化『长镜头后半程严禁发生脸部、体型与服装漂移』。"
                )

    return target_dur


def _validate_legacy_segment(
    seg: Dict[str, Any],
    is_magi: bool,
    errors: List[str],
    warnings: List[str],
) -> Optional[float]:
    tag = f"[{seg['title']} (L{seg['ref_line']})]"
    ref_text = seg["ref_text"]
    out_text = seg["out_text"]

    if is_magi:
        warnings.append(f"{tag} 检测到旧版五段式 OUTPUT，建议升级为 MAGI-2 标准 9+1 模块镜头提示词模板（core/templates/magi2-node-prompt.md）。")

    if "【衔接设计】" not in out_text:
        errors.append(f"{tag} 缺少【衔接设计】：需说明动作、方向、机位与声音的自然接续。")

    limit_match = re.search(r"【限制】([^\n【]+)", out_text)
    lim_text = limit_match.group(1) if limit_match else ""
    _check_common_ref_rules(tag, ref_text, out_text, lim_text, is_magi, errors, warnings)

    required_blocks = ["【基础规格】", "【声音】", "【限制】", "【执行注意】"]
    for blk in required_blocks:
        if blk not in out_text:
            errors.append(f"{tag} 缺少必填指令模块：{blk}。")

    spec_match = re.search(r"【基础规格】([^\n【]+)", out_text)
    target_dur = 15.0
    if spec_match:
        spec_line = spec_match.group(1)
        dur_tok = _parse_duration_token(spec_line)
        if is_magi:
            if not dur_tok:
                errors.append(f"{tag} 【基础规格】未写明单节点时长（MAGI-2 支持 4–30 秒能力上限、实战 4–30 秒整数秒）。")
            else:
                raw_d, target_dur = dur_tok
                if "." in raw_d or abs(target_dur - round(target_dur)) > 1e-6:
                    errors.append(f"{tag} 【基础规格】节点时长须为整数秒，当前为 {raw_d} 秒。")
                elif not (4 <= int(round(target_dur)) <= 30):
                    errors.append(f"{tag} 【基础规格】MAGI-2 单节点时长需满足 4 <= T <= 30 整数秒，当前为 {int(round(target_dur))} 秒。")
            if not re.search(r"(?:16:9|9:16|21:9|4:3|3:4|1:1)", spec_line):
                errors.append(f"{tag} 【基础规格】未写明画幅（MAGI-2 支持 16:9/9:16/21:9/4:3/3:4/1:1）。")
        else:
            if "15秒" not in spec_line:
                errors.append(f"{tag} 【基础规格】未写明『严格15秒』标准单段时长。")
            if not re.search(r"(?:16:9|9:16|21:9)", spec_line):
                errors.append(f"{tag} 【基础规格】未写明『16:9』『9:16』或『21:9』画幅。")
        if "9:16" in spec_line and not ("3:4" in spec_line or "22%" in spec_line):
            warnings.append(f"{tag} 采用 9:16 竖屏但未注明『纵向中间 3:4 安全区（22%–78%）』。")

    tcs = [(float(m.group(1)), float(m.group(2))) for m in BRACKET_TIMECODE_RE.finditer(out_text)]
    if not tcs:
        errors.append(f"{tag} 未检测到分段精确时码。")
    else:
        if tcs[0][0] != 0.0:
            errors.append(f"{tag} 首个时间段未从 0 秒起算（当前起点：{tcs[0][0]}秒）。")
        if abs(tcs[-1][1] - target_dur) > 0.05:
            errors.append(f"{tag} 末尾时间段未在 {int(round(target_dur))} 秒收口（当前终点：{tcs[-1][1]}秒）。")
        for idx in range(1, len(tcs)):
            if abs(tcs[idx][0] - tcs[idx - 1][1]) > 0.05:
                warnings.append(f"{tag} 时码在 {tcs[idx - 1][1]}秒 与 {tcs[idx][0]}秒 之间不连续。")

    if limit_match:
        for kw in ["真实运动", "静态轮播", "瞬移", "水印"]:
            if kw not in lim_text:
                warnings.append(f"{tag} 【限制】模块建议补齐防崩约束词：『{kw}』。")

    return target_dur


def validate_markdown(
    md_text: str,
    video_model: Optional[str] = None,
    target_duration: Optional[int] = None,
    speech_ledger: Optional[Dict[str, Any]] = None,
    check_sensitive: bool = False,
    source_name: str = "markdown",
) -> Tuple[List[str], List[str], Dict[str, Any]]:
    errors: List[str] = []
    warnings: List[str] = []
    active_model = detect_video_model(md_text, video_model)
    is_magi = active_model == "magi-2"
    expected_total = detect_target_total_duration(md_text, target_duration)

    segments = split_segments(md_text)
    if not segments:
        errors.append("未检测到任何完整的视频节点提示词段落（9+1 模块节点或 参考素材+OUTPUT 段落）。")

    node_durations: List[float] = []
    for seg in segments:
        if seg["format"] == "magi9":
            dur = _validate_magi9_segment(seg, is_magi, errors, warnings)
        else:
            dur = _validate_legacy_segment(seg, is_magi, errors, warnings)
        if dur is not None:
            node_durations.append(dur)

    # 独立原稿清单覆盖检查，不从待校验提示词反推“审定原文”。
    coverage = "not_checked"
    if speech_ledger is not None:
        actual_speech = []
        node_ids = set()
        for seg in segments:
            if seg["format"] != "magi9":
                errors.append("台词清单核对须使用 9+1 节点，旧 OUTPUT 请先迁移。")
                continue
            mods = seg["modules"]
            node_match = re.search(r"节点编号\s*[：:]\s*([^\s｜|]+)", mods.get("节点元数据", ""))
            node = node_match.group(1) if node_match else ""
            if not node or node in node_ids:
                errors.append(f"台词清单核对要求节点编号非空且唯一：{node!r}。")
            node_ids.add(node)
            records = []
            for channel, module in (("dialogue", "角色台词"), ("narration", "旁白")):
                parsed, _ = parse_speech(mods.get(module, ""), channel)
                records.extend({**r, "node": node} for r in parsed)
            actual_speech.extend(sorted(records, key=lambda r: r["start"]))
        ledger_errors = validate_ledger(speech_ledger, actual_speech)
        errors.extend(ledger_errors)
        coverage = "verified" if not ledger_errors and not errors else "failed"

    # 全局动态时长反一刀切校验 + 总时长严格闭合校验
    if is_magi and len(node_durations) >= 2 and all(abs(d - 15.0) < 1e-6 for d in node_durations):
        errors.append(
            f"检测到全片 {len(node_durations)} 个视频节点全部机械固定为 15 秒平分！"
            "MAGI-2 模式下必须按具体剧本场景、语速与空间连通性动态设置 S0–S5 节点时长（4–30s 整数）。"
        )

    actual_total = int(round(sum(node_durations))) if node_durations else 0
    if expected_total is not None and len(node_durations) == len(segments):
        if actual_total != expected_total:
            errors.append(
                f"全片节点时长未闭合：各视频节点时长之和 ∑T_i = {actual_total} 秒（{[int(round(x)) for x in node_durations]}），"
                f"与目标总片长 {expected_total} 秒不一致！"
            )

    # 公域获客花字表硬导流违禁词检查（忽略“严禁写…”说明行）
    for line_no, raw_line in enumerate(md_text.splitlines(), 1):
        if "|" in raw_line and not any(neg in raw_line for neg in ["严禁", "禁止", "不要写", "防限流"]):
            for banned in ["加微信", "加我微信", "扫码领", "私信下单", "优惠价"]:
                if banned in raw_line:
                    errors.append(f"[L{line_no}] 后期花字表格中出现易触发平台限流的导流违禁词：『{banned}』。")

    # 可选：调用 prompt_review.review() 执行敏感词与平台风险预检
    sensitive_hits: Optional[List[Dict[str, Any]]] = None
    if check_sensitive and md_text.strip():
        sensitive_hits = review_sensitive(md_text, source_name)
        for hit in sensitive_hits:
            msg = (
                f"[L{hit['line']}] 敏感词预检{hit['level']}（{hit['category']}）："
                f"命中『{hit['term']}』[{hit['context']}]，建议：{hit['action']}。"
            )
            if hit["level"] == "暂停":
                errors.append(msg)
            else:
                warnings.append(msg)

    summary = {
        "video_model": active_model,
        "segment_count": len(segments),
        "segments": [s["title"] for s in segments],
        "node_durations_sec": [int(round(d)) for d in node_durations],
        "total_duration_sec": actual_total,
        "target_duration_sec": expected_total,
        "speech_coverage": coverage,
        "duration_closed": (expected_total is None or actual_total == expected_total),
        "error_count": len(errors),
        "warning_count": len(warnings),
        "status": "PASS" if not errors else "FAIL",
    }
    if check_sensitive:
        summary["sensitive_checked"] = True
        summary["sensitive_hits"] = sensitive_hits or []
    return errors, warnings, summary


def main() -> int:
    parser = argparse.ArgumentParser(description="校验年会视频提示词与制作手册是否符合 MAGI-2 动态节点 SOP")
    parser.add_argument("markdown_file", help="待校验的 Markdown 手册路径")
    parser.add_argument("--video-model", default="", help="显式指定校验模型（默认 magi-2；可选 seedance-2.0）")
    parser.add_argument("--target-duration", type=int, default=0, help="显式指定全片目标总时长（秒），强制核验 ∑T_i == 目标总时长")
    parser.add_argument("--speech-ledger", help="独立原稿台词清单 JSON，核对全文、说话者、节点、时间与顺序")
    parser.add_argument("--check-sensitive", action="store_true", help="可选：调用 prompt_review.review() 对分镜/提示词文本执行敏感词与平台风险预检")
    parser.add_argument("--json", action="store_true", help="输出 JSON 报告")
    args = parser.parse_args()

    path = Path(args.markdown_file)
    if not path.exists():
        print(f"[ERROR] 文件不存在：{path}", file=sys.stderr)
        return 2

    text = path.read_text(encoding="utf-8")
    ledger = None
    if args.speech_ledger:
        try:
            ledger = json.loads(Path(args.speech_ledger).read_text(encoding="utf-8"))
            if not isinstance(ledger, dict):
                raise ValueError("台词清单须为 JSON 对象")
        except (OSError, ValueError) as exc:
            print(f"[ERROR] 台词清单无法读取：{exc}", file=sys.stderr)
            return 2
    errors, warnings, summary = validate_markdown(
        text,
        speech_ledger=ledger,
        video_model=args.video_model or None,
        target_duration=args.target_duration if args.target_duration > 0 else None,
        check_sensitive=args.check_sensitive,
        source_name=path.name,
    )

    if args.json:
        summary["errors"] = errors
        summary["warnings"] = warnings
        print(json.dumps(summary, ensure_ascii=False, indent=2))
    else:
        print(f"=== SOP 校验报告：{path.name}（模型={summary['video_model']}） ===")
        print(f"检测节点数：{summary['segment_count']} ({', '.join(summary['segments'])})")
        target_note = f" / 目标总片长 {summary['target_duration_sec']}s" if summary["target_duration_sec"] else ""
        print(f"各节点时长：{summary['node_durations_sec']} -> 合计 ∑T_i = {summary['total_duration_sec']}s{target_note}")
        for w in warnings:
            print(f"  [WARN]  {w}")
        for e in errors:
            print(f"  [ERROR] {e}")
        print(f"原稿台词覆盖：{summary.get('speech_coverage', 'not_checked')}（未提供清单时仅核对结构，不能声称全文已核验）")
        if args.check_sensitive:
            print(f"敏感词与平台风险预检：已启用（命中 {len(summary.get('sensitive_hits', []))} 条）")
        print(f"结论：{summary['status']}（Error={len(errors)}, Warning={len(warnings)}）")

    return 0 if not errors else 1


if __name__ == "__main__":
    sys.exit(main())
