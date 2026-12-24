#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""通用 AIGC 视频项目（通用 / 传记 / 公域获客 / 企业年会）· A4 审校与制作手册 PDF 生成器。

子命令：
  init          生成一个结构完整的通用 JSON 剧本/分镜手册模板（不触发任何生图）
  build         执行内容正负正则自检，同步导出可复制 MD、内联图片离线 HTML、
                A4 竖版高清 PDF（Headless Chrome）及整本缩略验收图（macOS Swift PDFKit）
  contact-sheet 将任意 PDF 渲染为带页码标签的整本缩略总览图，用于检查孤页与排版
"""

from __future__ import annotations

import argparse
import base64
import html
import io
import json
import math
import mimetypes
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any, Dict, List, Optional

sys.path.insert(0, str(Path(__file__).resolve().parent))
from client_qa import (  # noqa: E402
    CSS as CLIENT_QA_CSS,
    load_rules,
    render_client_qa_html,
    render_client_qa_md,
    resolve_rules,
    validate_client_qa,
)
from validate_gala_sop import validate_markdown  # noqa: E402

try:
    from PIL import Image  # type: ignore
except ImportError:
    Image = None

CHROME_CANDIDATES = [
    "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
    "/Applications/Chromium.app/Contents/MacOS/Chromium",
    "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
]

THEMES: Dict[str, Dict[str, str]] = {
    "editorial-warm": {
        "cover_bg": "linear-gradient(168deg, #FBF7F0 0%, #F5ECE0 56%, #F0E1CC 100%)",
        "cover_border_outer": "rgba(182, 132, 43, 0.48)",
        "cover_border_inner": "rgba(169, 35, 27, 0.28)",
        "cover_org": "#A9231B",
        "cover_title": "#7B1510",
        "cover_sub": "#4F4A45",
        "cover_muted": "#7C756D",
        "cover_kicker": "#0F6E6E",
        "cover_chip_bg": "#FFFFFF",
        "cover_chip_txt": "#4F4A45",
        "cover_chip_b": "#A9231B",
        "cover_brief_bg": "rgba(255, 255, 255, 0.90)",
        "cover_brief_txt": "#4F4A45",
        "cover_toc_bg": "rgba(255, 255, 255, 0.74)",
        "cover_toc_name": "#1E1C1A",
        "cover_toc_desc": "#7C756D",
        "cover_ver_bg": "rgba(238, 247, 246, 0.92)",
        "cover_ver_txt": "#0B4F4F",
        "cover_ver_border": "rgba(15, 110, 110, 0.35)",
        "accent": "#A9231B",
        "accent_deep": "#7B1510",
        "accent_tint": "#FDF2F0",
        "gold": "#B6842B",
        "gold_tint": "#FBF5E8",
        "teal": "#0F6E6E",
        "teal_deep": "#0B4F4F",
        "teal_tint": "#EEF7F6",
        "th_bg": "#7B1510",
    },
    "luxury-noir": {
        "cover_bg": "linear-gradient(165deg, #101319 0%, #19151B 58%, #281316 100%)",
        "cover_border_outer": "rgba(209, 166, 84, 0.62)",
        "cover_border_inner": "rgba(169, 35, 27, 0.45)",
        "cover_org": "#E6BE70",
        "cover_title": "#F9E9C8",
        "cover_sub": "#D9CEBD",
        "cover_muted": "#A99F92",
        "cover_kicker": "#5AD2C8",
        "cover_chip_bg": "rgba(255, 255, 255, 0.08)",
        "cover_chip_txt": "#EADFCB",
        "cover_chip_b": "#E6BE70",
        "cover_brief_bg": "rgba(20, 23, 29, 0.84)",
        "cover_brief_txt": "#E6DDD0",
        "cover_toc_bg": "rgba(255, 255, 255, 0.06)",
        "cover_toc_name": "#F7EBD5",
        "cover_toc_desc": "#B8AEA0",
        "cover_ver_bg": "rgba(209, 166, 84, 0.16)",
        "cover_ver_txt": "#F1CF86",
        "cover_ver_border": "rgba(209, 166, 84, 0.50)",
        "accent": "#9E1F1A",
        "accent_deep": "#1D1A20",
        "accent_tint": "#FDF2F0",
        "gold": "#B8872E",
        "gold_tint": "#FBF5E8",
        "teal": "#0F6E6E",
        "teal_deep": "#0B4F4F",
        "teal_tint": "#EEF7F6",
        "th_bg": "#1B1E26",
    },
}


def esc(text: Any) -> str:
    return html.escape("" if text is None else str(text), quote=True)


def strip_html(text: str) -> str:
    s = text.replace("<br>", "\n").replace("<br/>", "\n").replace("<br />", "\n")
    s = re.sub(r"<[^>]+>", "", s)
    return html.unescape(s)


def find_chrome(explicit: Optional[str] = None) -> Optional[str]:
    if explicit and Path(explicit).is_file():
        return explicit
    for env_key in ("CHROME_BIN", "GOOGLE_CHROME_BIN"):
        val = os.environ.get(env_key)
        if val and Path(val).is_file():
            return val
    for cand in CHROME_CANDIDATES:
        if Path(cand).is_file():
            return cand
    for name in ("google-chrome", "chromium", "chromium-browser"):
        found = shutil.which(name)
        if found:
            return found
    return None


def encode_image(path_str: str, base_dir: Path, max_w: int = 1200, quality: int = 83) -> Optional[str]:
    if not path_str or not path_str.strip():
        return None
    p = Path(path_str).expanduser()
    if not p.is_absolute():
        p = (base_dir / p).resolve()
    if not p.is_file():
        return None
    if Image is not None:
        with Image.open(p) as im:
            if im.mode in ("RGBA", "P", "LA"):
                bg = Image.new("RGB", im.size, (246, 242, 236))
                if im.mode == "P":
                    im = im.convert("RGBA")
                mask = im.split()[-1] if im.mode in ("RGBA", "LA") else None
                bg.paste(im, mask=mask)
                im = bg
            else:
                im = im.convert("RGB")
            w, h = im.size
            if w > max_w:
                nh = max(1, int(round(h * (max_w / w))))
                im = im.resize((max_w, nh), Image.Resampling.LANCZOS)
            buf = io.BytesIO()
            im.save(buf, format="JPEG", quality=quality, optimize=True, progressive=True)
            b64 = base64.b64encode(buf.getvalue()).decode("ascii")
            return f"data:image/jpeg;base64,{b64}"
    mime, _ = mimetypes.guess_type(str(p))
    mime = mime or "image/png"
    b64 = base64.b64encode(p.read_bytes()).decode("ascii")
    return f"data:{mime};base64,{b64}"


def render_img_or_placeholder(
    path_str: str,
    base_dir: Path,
    alt: str,
    max_w: int,
    quality: int,
    height_css: str = "46mm",
    fit: str = "cover",
    obj_pos: str = "center",
    placeholder_text: str = "待甲方提供 / 待授权出图后填入",
) -> str:
    uri = encode_image(path_str, base_dir, max_w=max_w, quality=quality)
    if uri:
        return (
            f'<img src="{uri}" alt="{esc(alt)}" '
            f'style="width:100%;height:{height_css};object-fit:{fit};object-position:{obj_pos};display:block;border-radius:3pt;">'
        )
    hint = f"<div class='ph-path'>{esc(path_str)}</div>" if path_str else ""
    return (
        f'<div class="img-placeholder" style="height:{height_css};">'
        f'<div class="ph-title">{esc(alt)}</div>'
        f'<div class="ph-sub">{esc(placeholder_text)}</div>'
        f"{hint}</div>"
    )


def status_class(text: str) -> str:
    if any(k in text for k in ("已修改", "已更新", "已到位", "已完成", "已就绪", "已改", "保留", "必留", "PASS", "通过")):
        return "st-ok"
    if any(k in text for k in ("可选", "备选", "待定")):
        return "st-opt"
    return "st-wait"


def _build_closed_sample_shots(title: str, sb_rows: List[List[str]]) -> List[Dict[str, Any]]:
    """根据已闭合的 storyboard_rows 生成一一对应、总时长严格闭合的 PART 05 9+1 模块逐节点示例卡片。"""
    shots: List[Dict[str, Any]] = []
    total = len(sb_rows)
    for idx, row in enumerate(sb_rows):
        code = row[0]
        dur_sec = int(re.match(r"^(\d+)", row[2].strip()).group(1))  # type: ignore[union-attr]
        style_line = row[3].splitlines()[0].strip()
        style_code_m = re.match(r"^(S[0-5])", style_line)
        style_code = style_code_m.group(1) if style_code_m else "S3"
        is_empty = style_code == "S1"
        prev_hint = "开篇首镜起幅" if idx == 0 else f"承接 {sb_rows[idx - 1][0]} 末帧动作与光影余韵"
        next_hint = "全片黑屏出品优雅收官" if idx == total - 1 else f"交接 {sb_rows[idx + 1][0]} 起幅承接"

        min_k = max(4, int(math.ceil(dur_sec / 8.0))) if dur_sec > 20 else (2 if dur_sec >= 5 else 1)
        step = dur_sec / min_k
        bounds = [0] + [int(round(step * k)) for k in range(1, min_k)] + [dur_sec]
        # 确保单调递增锚点
        for k in range(1, len(bounds)):
            if bounds[k] <= bounds[k - 1]:
                bounds[k] = min(dur_sec, bounds[k - 1] + 1)
        bounds[-1] = dur_sec

        if is_empty:
            refs = [f"<code>@图1</code>：{row[4][:16]}无人空景/主视觉母版（锁定空间结构与光向，纯空景严禁挂人物图）"]
            chars = "无（纯空景/主视觉落版节点，全程无人出场）。"
            tl = []
            for k in range(len(bounds) - 1):
                t0, t1 = bounds[k], bounds[k + 1]
                head = f"<b>{t0}–{t1} 秒｜起幅承接：</b>{prev_hint}" if k == 0 else f"<b>{t0}–{t1} 秒｜衔接方式：</b>一镜连续缓推"
                tail = f"｜<b>结束画面：</b>稳定保持参照 <code>@图1</code> 的端正构图与留白，{next_hint}。" if k == len(bounds) - 2 else f"｜参照 <code>@图1</code> 展现空间层次与柔和光束。"
                tl.append(head + "｜全景平滑运镜" + tail)
            dlg = "无（纯空景无人镜头，全程无角色人声）。"
            nar = "无（全程无画外音旁白）。"
            constraint = (
                "1. 【本镜专属禁忌】：纯空景/落版无人节点，全程严禁出现任何人物或手部入画；严禁生成随机乱码字块。 "
                "2. 空间布局与主光源全程一致；不出现平台水印或多余字幕；避免画面闪烁变形；结尾稳定保持指定画面预留衔接空间。"
            )
        else:
            refs = [
                "<code>@图1</code>：核心出场代表双造型三视图（严格绑定本节点对应上半部分工装 / 下半部分盛典礼服）",
                "<code>@图2</code>：当前场次主空间空景母版（锁定建筑结构与主光源方向）",
                "<code>@图3</code>：当前空间 <code>@场景地图</code> 纯净版（90°俯视标注 A→B→C 点位与 Cam 轨迹；仅作空间调度参照，不直接入成片）",
            ]
            chars = "核心出场角色外形严格参照 <code>@图1</code> 对应半区（前半程上半部分工装，变装后下半部分盛典礼服），情绪饱满自然，普通话清晰。"
            tl = []
            for k in range(len(bounds) - 1):
                t0, t1 = bounds[k], bounds[k + 1]
                pt = chr(ord("A") + min(k, 3))
                head = f"<b>{t0}–{t1} 秒｜起幅承接：</b>{prev_hint}" if k == 0 else f"<b>{t0}–{t1} 秒｜衔接方式：</b>同轴顺接跟拍"
                tail = (
                    f"｜<b>结束画面：</b><code>@图1</code> 角色在 <code>@图2</code> 空间点位 {pt} 稳定收束动势，{next_hint}。"
                    if k == len(bounds) - 2
                    else f"｜沿 <code>@图3</code> 推向点位 {pt}，展现 <code>@图1</code> 角色在 <code>@图2</code> 中的核心戏剧动作。"
                )
                tl.append(head + "｜中景平视稳定推进" + tail)
            if dur_sec >= 18:
                t_end_dlg = min(dur_sec - 2, 16)
                dlg = (
                    f"语言：普通话<br>{1}–{t_end_dlg} 秒｜领航代表 / 对全场伙伴 / "
                    "台词：“这是一份凝聚着每位伙伴专注与热爱的年度答卷，新的一年让我们携手再创佳绩！” / "
                    "语气：温暖笃定 / 表达：沉稳自然语速 / 表演：真挚微笑致意 / 对方反应：同伴微笑颔首鼓掌。"
                )
            else:
                dlg = "无（画面内所有角色全程闭口不说话，仅做自然肢体与神态表演）。"
            nar = "无（全程无画外音旁白）。"
            long_rule = f"{dur_sec} 秒长镜头后半程严禁发生角色脸部、体型与礼服漂移；" if dur_sec > 20 else ""
            constraint = (
                "1. 【本镜专属禁忌】：<code>@图3</code> 场景地图仅作空间点位与机位参照，成片中严禁出现俯视平面地图、彩色圆点、虚线圆、箭头或编号标注；严禁服装上下半区串换或生成伪文字乱码。 "
                f"2. {long_rule}角色面部、发型、体型与声音全程一致；空间光源一致不跳轴；不出现水印、Logo 或多余字幕；避免画面闪烁、穿模与瞬移；结尾保持指定结束画面预留衔接。"
            )

        shots.append({
            "code": code,
            "name": f"{style_line} · {row[4][:18]}",
            "dur": f"{dur_sec} 秒",
            "duration_sec": dur_sec,
            "shot_style": style_line,
            "node_meta": (
                f"节点编号：{code} ｜ 戏剧段落：{row[3].replace(chr(10), ' · ')} ｜ "
                f"镜头样式：{style_line} ｜ 模型与规格：MAGI-2（1080p 25fps · 16:9 · 时长：{dur_sec} 秒） ｜ "
                f"前后衔接：{prev_hint} → {next_hint}"
            ),
            "badge": f"{style_code} 动态节点 · {min_k}段锚点",
            "badge_cls": "pill-teal" if is_empty or idx < 2 else "pill-red",
            "card_cls": "shot-card-teal" if is_empty or idx < 2 else "",
            "refs": refs,
            "setting": f"<b>风格：</b>电影级 3D 触感 × 现代盛典　<b>画幅：</b>16:9　<b>时长：</b>{dur_sec} 秒<br><b>色调与光线：</b>通透电影体积光　<b>整体氛围：</b>专业真挚、渐次昂扬。",
            "space": (
                f"{row[4]}。空间布局严格参照 <code>@图1</code>，全程保持同一物理空间与固定光源方向。"
                if is_empty
                else f"{row[4]}。空间布局严格参照 <code>@图2</code> 与 <code>@图3</code>（@场景地图），全程保持同一物理空间与固定光源方向。"
            ),
            "characters": chars,
            "timeline": tl,
            "dialogue": dlg,
            "narration": nar,
            "sound_design": f"<b>背景音乐 / 环境音 / 拟音：</b>{row[6].replace(chr(10), '；')}，所有声音随摄影机位置自然变化，无杂音。",
            "constraint": constraint,
        })
    return shots


def _build_closed_sample_rows(title: str, target_sec: int) -> List[List[str]]:
    if target_sec == 15:
        return [
            ["N01", "0:00–0:04", "4s", "S0｜极速闪切\n霸气定调", "老板扶镜开口痛点金句并重拳拍桌激起金色涟漪", "角色台词：老板金句", "低频重拍 + 砸桌拟音", "已就绪"],
            ["N02", "0:04–0:15", "11s", "S2｜高燃蒙太奇\n破壁冲锋", "响指召唤场记板穿越胶片隧道，全员冲锋撞出主视觉片名", f"定版片名：{title}", "高燃放克铜管鼓点", "已就绪"],
        ]
    if target_sec == 30:
        return [
            ["N01", "0:00–0:04", "4s", "S0｜极速闪切\n痛点暴击", "冷灰白墙尴尬拜年喊停，金光劈裂墙面瞬间反转", "前 3.8s 痛点吐槽花字", "冷场底噪 → 重鼓破壁", "已就绪"],
            ["N02", "0:04–0:30", "26s", "S4｜完整戏剧场\n变装举杯", "四宫格换高定礼服，沿红毯步出连通摩天露台烟花举杯（4段锚点）", f"齐喊口号 + 错开旁白\n主标：{title}", "高燃贺岁管弦 + 礼花轰鸣", "已就绪"],
        ]
    # 默认 60s（或其他自定义秒数按比例弹性闭合至 4–30s 整数）
    base = [4, 6, 12, 8, 24, 6]  # 合计 60s
    diff = target_sec - sum(base)
    idx_order = [4, 2, 3, 1, 5, 0]
    guard = 0
    while diff != 0 and guard < 500:
        guard += 1
        progressed = False
        for ix in idx_order:
            if diff > 0 and base[ix] < 30:
                step = min(diff, 30 - base[ix])
                base[ix] += step
                diff -= step
                progressed = True
                break
            if diff < 0 and base[ix] > 4:
                step = min(-diff, base[ix] - 4)
                base[ix] -= step
                diff += step
                progressed = True
                break
        if not progressed:
            break

    def _fmt_mmss(sec: int) -> str:
        return f"{sec // 60}:{sec % 60:02d}"

    def _pick_style(d: int, empty: bool = False) -> str:
        if empty and 4 <= d <= 8:
            return "S1｜定场/落版"
        if d <= 4:
            return "S0｜极速闪切"
        if d <= 8:
            return "S1｜过渡空景" if empty else "S2｜紧凑蒙太奇"
        if d <= 14:
            return "S2｜高燃蒙太奇"
        if d <= 22:
            return "S3｜标准叙事"
        if d <= 34:
            return "S4｜完整戏剧场"
        return "S5｜史诗长镜头"

    templates = [
        (False, "深蓝科技", "背影起幅缓拉远展露数字星海；交互锁定微光衔接片名弹出", f"气泡卡：林明\n片名：{title}", "片名前虚幻乐\n片名后切正式 BGM", "已修改"),
        (True, "纯净空间", "温暖现代办公与研发空间无人空景推进定场（纯空景零人物参考）", "无对白 / 无旁白", "正式 BGM 轻柔铺入", "已就绪"),
        (False, "真实一线", "实景岗位操作（戴手套不戴口罩）与审验盖章装入年度礼盒", "气泡卡：周远 / 赵宁\n报告印文：合格", "正式 BGM 推进\n仪器与盖章拟音", "待补实景"),
        (False, "穿梭变装", "单段护送直切推门，流光穿梭工装变礼服，抵达黑金红主会场巨幕前", "无对白（纯动作变装）", "开门轰鸣 + 穿梭\n+ 变装风铃", "已更新"),
        (False, "黑金红巨幕", "同一会场空间：领导致辞同步 + 反打全员礼服仰望微笑鼓掌（>=4段锚点）", "名条：公司职务 姓名\n致辞同步字幕", "BGM 压低 -15dB\n清晰原声", "待补音频"),
        (True, "烟花落版", "礼盒开盖绽放黑金红烟花主视觉定格，最终黑屏优雅淡出出品方", f"定版：{title}\n黑屏淡出：公司出品", "烟花高潮尾奏\n→ 静默落幕", "必留落版"),
    ]
    rows: List[List[str]] = []
    cur = 0
    for idx, (d, tpl) in enumerate(zip(base, templates), 1):
        nxt = cur + d
        empty_flag, mood, visual, overlay, audio, st = tpl
        rows.append([
            f"N0{idx}",
            f"{_fmt_mmss(cur)}–{_fmt_mmss(nxt)}",
            f"{d}s",
            f"{_pick_style(d, empty_flag)}\n{mood}",
            visual,
            overlay,
            audio,
            st,
        ])
        cur = nxt
    return rows


def validate_bible_durations(data: Dict[str, Any]) -> List[str]:
    """校验 PDF 手册 JSON 中的分镜节点时长（4 <= T <= 30 整数秒、反机械 15s 平分、总时长闭合、T>20s 分段锚点密度）。"""
    errors: List[str] = []
    meta = data.get("meta", {})
    vmodel = str(meta.get("video_model", "MAGI-2")).strip().lower()
    is_magi = "seedance" not in vmodel
    target_total = meta.get("target_duration_sec")

    sb_rows = data.get("part4", {}).get("storyboard_rows", [])
    # 历史年会手册按 SHOT 列剪辑分镜，另按 V 列生成任务。
    rows_are_cuts = bool(sb_rows and data.get("shots")) and all(
        len(row) >= 3 and re.fullmatch(r"SHOT-\d+", str(row[0])) for row in sb_rows
    ) and all(re.fullmatch(r"V\d+", str(sc.get("code", ""))) for sc in data["shots"])
    interval = re.compile(r"^\s*(\d+)\s*[–—~-]\s*(\d+)\s*(?:s|秒)?(?:\s*/\s*严格\s*(\d+)\s*(?:s|秒))?\s*$", re.I)
    cuts, node_cursor = {0}, 0
    row_durs: List[int] = []
    for idx, row in enumerate(sb_rows, 1):
        if len(row) < 3:
            continue
        code = str(row[0]).strip() or f"Row#{idx}"
        raw_dur = str(row[2]).strip()
        m = re.match(r"^([+-]?\d+(?:\.\d+)?)\s*(?:s|秒)?$", raw_dur, re.I)
        if not m:
            errors.append(
                f"PART 04 分镜总表 [{code}] 时长格式非法：{raw_dur!r}（须为 4–30 精确整数秒如 '12s'，禁止写模糊估值或非数字）。"
            )
            continue
        tok = m.group(1)
        val = float(tok)
        if "." in tok or abs(val - round(val)) > 1e-6:
            errors.append(f"PART 04 分镜总表 [{code}] 时长必须为整数秒，当前为 {raw_dur!r}。")
            continue
        ival = int(round(val))
        if rows_are_cuts:
            span = interval.fullmatch(str(row[1]))
            if not span or ival <= 0 or int(span[1]) != sum(row_durs) or int(span[2]) != sum(row_durs)+ival:
                errors.append(f"{code} 剪辑时码与分镜时长不符")
            cuts.add(sum(row_durs)+ival)
        elif is_magi and not (4 <= ival <= 30):
            errors.append(f"PART 04 分镜总表 [{code}] MAGI-2 单节点时长必须满足 4 <= T <= 30 整数秒，当前为 {ival} 秒。")
        row_durs.append(ival)

    if is_magi and not rows_are_cuts and len(row_durs) >= 2 and all(d == 15 for d in row_durs):
        errors.append(
            f"PART 04 分镜总表共 {len(row_durs)} 个节点全部机械设为 15 秒平分，违反 MAGI-2 场景驱动动态时长（S0–S5，4–30s）规范。"
        )

    if target_total is not None and int(target_total) > 0 and len(row_durs) == len(sb_rows) and row_durs:
        if sum(row_durs) != int(target_total):
            errors.append(
                f"PART 04 分镜总表节点时长未闭合：各节点之和 ∑T_i = {sum(row_durs)} 秒（{row_durs}） != 目标总片长 {int(target_total)} 秒。"
            )

    for idx, sc in enumerate(data.get("shots", []), 1):
        code = sc.get("code") or f"Shot#{idx}"
        if "duration_sec" in sc and sc["duration_sec"] is not None:
            sdur_raw = str(sc["duration_sec"]).strip()
        else:
            sdur_raw = str(sc.get("dur", "")).strip()
        span = interval.fullmatch(sdur_raw)
        if span:
            length = int(span[2]) - int(span[1])
            if int(span[1]) != node_cursor or (span[3] and int(span[3]) != length):
                errors.append(f"{code} 视频区间不连续或标注秒数不符")
            sdur_raw = str(length)
        m = re.search(r"([+-]?\d+(?:\.\d+)?)\s*(?:s|秒)?", sdur_raw, re.I)
        if not m:
            errors.append(f"PART 05 逐镜脚本 [{code}] 未标注有效节点时长：{sdur_raw!r}。")
            continue
        tok = m.group(1)
        val = float(tok)
        if "." in tok or abs(val - round(val)) > 1e-6:
            errors.append(f"PART 05 逐镜脚本 [{code}] 时长必须为整数秒，当前为 {sdur_raw!r}。")
            continue
        ival = int(round(val))
        if is_magi and not (4 <= ival <= 30):
            errors.append(f"PART 05 逐镜脚本 [{code}] MAGI-2 单节点时长必须满足 4 <= T <= 30 整数秒，当前为 {ival} 秒。")
        node_cursor += ival
        if rows_are_cuts and node_cursor not in cuts:
            errors.append(f"{code} 视频结束点未对齐分镜")
        tl = sc.get("timeline", [])
        if is_magi and ival > 20:
            min_k = max(4, int(math.ceil(ival / 8.0)))
            if len(tl) < min_k:
                errors.append(
                    f"PART 05 逐镜脚本 [{code}] 时长 {ival}s > 20s，【镜头时间轴】严禁只粗写少段，至少需 {min_k} 段锚点（当前 {len(tl)} 段）。"
                )
    if rows_are_cuts and node_cursor != sum(row_durs):
        errors.append("视频与剪辑分镜总时长不符")
    return errors


def make_sample_data(
    title: str,
    org: str,
    theme: str,
    version: str,
    target_duration_sec: int = 60,
    pack: str = "general",
) -> Dict[str, Any]:
    sb_rows = _build_closed_sample_rows(title, target_duration_sec)
    return {
        "theme": theme,
        "meta": {
            "title": title,
            "former_title": "",
            "org": org,
            "version": version,
            "video_model": "MAGI-2",
            "target_duration_sec": target_duration_sec,
            "version_badge": f"修订版 {version} · 客户审校与制作手册",
            "date": "2027-01-01",
            "kicker": "ANNUAL GALA OPENING SHORT FILM BIBLE · MAGI-2 DYNAMIC NODES",
            "subtitle": "修改对照 · 完整剧本 · 角色与场景地图母版 · 动态闭合分镜总表 · 9+1 模块逐节点脚本",
            "footer_left": f"{version} · 企业年会定制成交交付手册（MAGI-2 动态节点版）",
            "output_filename": f"{title}_年会暖场视频_{version}.mp4",
            "specs": [
                {"label": "模型", "value": "MAGI-2（1080p·25fps）"},
                {"label": "总片长", "value": f"{target_duration_sec}s（∑T_i 严格闭合）"},
                {"label": "画幅", "value": "16:9 横屏（支持多画幅）"},
                {"label": "架构", "value": f"{len(sb_rows)} 个 S0–S5 动态节点"},
            ],
            "hero_image": "",
            "hero_placeholder": "主视觉 / 全员定妆合集占位（按需生图，授权后再填入路径）",
            "hero_captions": [
                "研发部 · <b>林明</b>（架构破局师）",
                "制造部 · <b>周远</b>（精度控场王）",
                "市场部 · <b>陈夏</b>（提案永动机）",
                "交付部 · <b>赵宁</b>（零延误守门人）",
            ],
            "brief_title": f"报送用创意简介（{version} · 可直接粘贴）",
            "brief": (
                f"本片为 {org} 定制暖场短片《{title}》，以“真实职场 → 盛典华章”的视觉反差串联全年核心业务节点。"
                "前半段还原真实、专业的办公与一线协作场景，通过人物左上/右上角统一气泡卡片自然介绍各部门代表，不做生硬单独举牌；"
                "中段通过光影穿梭转场实现工装到年会礼服的一键变装，步入高级感黑金红色调主会场（非传统国风背景）；"
                "后半段由领导致辞点亮核心礼物/成果，绽放烟花并完成接力拜年，全片最终以黑屏淡出“公司出品”优雅收尾。"
            ),
            "toc": [
                {"num": "PART 00", "name": "客户疑问", "desc": "待确认问题、答疑与制作规则"},
                {"num": "PART 01", "name": "修改与状态", "desc": "修订对照、镜号映射与待补清单"},
                {"num": "PART 02", "name": "完整剧本", "desc": "故事阅读版顺叙全稿"},
                {"num": "PART 03", "name": "母版与气泡卡", "desc": "角色/实景参考与卡片总表"},
                {"num": "PART 04", "name": "分镜与视听", "desc": "总表、音乐切点、致辞与规范"},
                {"num": "PART 05", "name": "逐镜脚本", "desc": "@图多参时间轴与三方签核"},
            ],
        },
        "client_qa": {
            "meta_right": "依据：客户来稿与沟通记录",
            "use_business_rules": True,
            "show_rework_fees": False,
            "questions": [
                {
                    "id": "Q1", "topic": "片长与发言", "blocking": True,
                    "quote": "整片 60 秒；四位代表都要有完整台词；领导致辞约 300 字",
                    "question": "60 秒内放不下全部完整台词与 300 字致辞，请确认优先哪项？",
                    "options": ["A 保持 60 秒，代表台词与致辞精简为短句", "B 保留完整发言，片长放宽到约 90 秒", "C 正片 60 秒，完整致辞另做附片"],
                    "recommend": "A", "recommend_note": "大屏暖场节奏更紧凑；请标出必须保留的原句。",
                    "impact": "总时长、镜头数与报价", "status": "待回答", "answer": "",
                },
                {
                    "id": "Q2", "topic": "屏幕规格", "blocking": True,
                    "quote": "现场大屏播放（未写比例与分辨率）",
                    "question": "现场屏幕的比例和播放分辨率是多少？如方便请发一张屏幕照片。",
                    "options": ["A 16:9 · 1080P（标准）", "B 21:9 宽屏", "C 异形屏（需确认填充或裁剪）"],
                    "recommend": "A", "impact": "构图、适配方式与报价", "status": "待回答", "answer": "",
                },
                {
                    "id": "Q3", "topic": "视觉参照",
                    "quote": "整体要大气",
                    "question": "您更接近“真实盛典现场”还是“电影感虚构场景”？请指出最喜欢的参考画面。",
                    "options": ["A 真实盛典现场", "B 电影感虚构场景"],
                    "impact": "风格样图与场景设计", "status": "已回答待确认",
                    "answer": "偏电影感，参考上次发的黑金红会场图", "confirmed_by": "", "date": "",
                },
            ],
            "faq": [
                {"q": "能改几次？", "a": "成片先交带水印版本，提供约定范围内的集中修改；每轮请完整观看后一次性汇总意见。", "basis": "以报价单 / 团队 SOP 为准"},
                {"q": "多久能拿到？", "a": "主要资产确认并同意投产后开始计算制作周期，具体日期在成交前按排期确认。", "basis": "以报价单 / 团队 SOP 为准"},
            ],
            "change_log": [],
        },
        "part1": {
            "meta_right": "依据：客户沟通纪要与首轮意见<br>状态：文稿已更新，待补项如右表",
            "global_banner": (
                "<strong>三大全局制作铁律：</strong>① <b>取消生硬单独举牌</b>，各部门场景适时于人物左上/右上角浮现统一样式气泡卡片；"
                "② <b>真实职场/实验段保持专业洁净</b>，喜庆氛围集中于推门变装后的主会场；"
                "③ <b>文字与画面解耦</b>，气泡卡、片名、领导名条与片尾黑屏落版统一后期叠字防乱码。"
            ),
            "latest_highlights_title": f"★ 本轮（{version}）重点修订摘要",
            "latest_highlights": [
                "<b>1）着装规范：</b>一线岗位统一按行业安全规范着装（示例：戴手套、不戴口罩露全脸）；",
                "<b>2）领导名条：</b>致辞镜头人物旁加极简介绍条；",
                "<b>3）会场色调：</b>采用现代高级感黑金红（不用传统国风背景）；",
                "<b>4）片尾落版：</b>最终统一黑屏淡出出品落款。",
            ],
            "revisions": [
                ["1. 影片主标题", "暂定工作代号", f"统一确立为《{title}》，同步封面、片名与定版字幕", "全片 / 已更新"],
                ["2. 人物介绍方式", "每站单独停顿举名牌", "改为工作场景内人物左上/右上角弹出统一气泡卡片", "S01–S03 / 已修改"],
                ["3. 职场实景还原", "纯概念空泛背景", "基于客户实拍环境图建模，不堆砌杂乱节日贴纸", "S01–S03 / 待补实景"],
                ["4. 会场与结尾", "传统大红国风背景", "切换为现代高级黑金红盛典会场；末屏黑屏淡出出品方", "S04–S06 / 已更新"],
            ],
            "structure_map": [
                ["v0.9 部门串联（多段）", "S01–S03 核心部门实景（21s）", "合并冗余过场，节奏紧凑"],
                ["v0.9 走廊重复步行", "S04 推门穿梭与礼服变装（6s）", "去重并突出工装→礼服亮点"],
                ["v0.9 领导致辞+结尾", "S05 致辞 + S06 烟花拜年与黑屏落版", "强衔接尾音与最终出品字卡"],
            ],
            "duration_note": "总时长预估：正片约 55–65 秒（精确时长以领导致辞实拍/录音为准）。",
            "received_summary": "✓ 已到位：核心主标题、4 位代表气泡卡文案、领导致辞初稿。",
            "pending_items": [
                ["核心场景实景照片", "用于 S02/S03 场景还原建模"],
                ["角色正面半身参考照", "光线均匀、自然微笑，用于双造型三视图"],
                ["领导致辞终稿与音/视频", "建议横屏 1080P+ 领夹麦收音"],
                ["企业矢量 Logo 与出品字样", "用于片尾定版及最终黑屏淡出落版"],
            ],
            "pending_note": "注：缺图阶段仅交付脚本与占位 PDF，不擅自触发付费生图或生视频。",
        },
        "screenplay_arc": (
            "<strong>三幕式情感弧线：</strong><b>第一幕·启程</b>（开场宏大意象与片名音乐切换） → "
            "<b>第二幕·实干</b>（真实专业岗位接力与 AI 协助） → "
            "<b>第三幕·盛典</b>（推门穿梭礼服变装、领导致辞、烟花绽放与黑屏出品落版）。"
        ),
        "screenplay_pages": [
            {
                "title": "完整剧本（故事阅读版 · 顺叙）",
                "meta_right": "第一至三幕 · 第 1–4 场<br>按实际项目可自由拆分为 2–3 页",
                "scenes": [
                    {
                        "num": "第 1 场",
                        "title": f"开场 · 宏大启程与片名《{title}》",
                        "dur": "约 8 秒",
                        "mood": "深蓝科技 · 两段式音乐",
                        "mood_cls": "pill-teal",
                        "bubble": "统一气泡卡（右上角）｜ 研发部 · 林明 ｜ 核心架构师 ｜ 技能：架构破局师",
                        "paras": [
                            "空灵虚幻的氛围音乐缓缓铺开。镜头从 <b>研发部林明</b> 的背影特写平稳拉远，展露无边际的数字星海背景墙。",
                            f"林明与 AI 助手交互锁定年度核心成果微光；一道清透光轨横扫画面，衔接主片名 <b>《{title}》</b> 居中弹出，音乐同步切换为正式主 BGM。"
                        ],
                        "pills": [f"片名弹出：{title}"],
                        "audio": "片名前＝空灵虚幻氛围乐；片名弹出瞬间＝切换正式主 BGM；拟音：锁定提示「叮」、光轨扫频。",
                    },
                    {
                        "num": "第 2 场",
                        "title": "核心协作 · 一线专业攻坚（实景还原）",
                        "dur": "约 12 秒",
                        "mood": "真实职场 · 零杂乱年味",
                        "mood_cls": "pill-teal",
                        "bubble": "统一气泡卡（左上/右上角）｜ 制造部 · 周远 / 市场部 · 陈夏 / 交付部 · 赵宁",
                        "paras": [
                            "镜头伴随轻快节拍依次切过核心业务场景（以客户实景图为底图，人物按行业规范着装、完整露脸）。",
                            "各站代表在合适时机于人物肩侧浮现统一气泡卡片，与 AI 工具顺畅协作，将年度核心成果打磨定型并封入礼盒。"
                        ],
                        "pills": ["关键原则：产品/道具形态演变严格按业务真实顺序"],
                        "audio": "正式 BGM 稳定推进；叠加清脆仪器、确认提示与合盒拟音。",
                    },
                    {
                        "num": "第 3 场",
                        "title": "推门穿梭 · 工装变装礼服入场",
                        "dur": "约 6 秒",
                        "mood": "穿梭转场 → 黑金红盛典",
                        "mood_cls": "pill-red",
                        "bubble": "",
                        "paras": [
                            "全员护送礼盒仅保留单段前行，直切合力推开大门。镜头顺势冲入香槟金与深酒红交织的光影穿梭通道，众人身上的日常工装瞬间化作光尘，丝滑变装为正式年会礼服。",
                            "视野豁然开朗，抵达现代高级感黑金红色调主会场（曜石黑穹顶、拉丝香槟金灯带、克制深酒红光幕，不使用传统国风背景），舞台巨幕缓缓亮起。"
                        ],
                        "pills": ["视觉转折点：日常工装 → 正式礼服 ｜ 冷白职场 → 黑金红盛典"],
                        "audio": "开门低频轰鸣 + 穿梭扫频 + 变装闪耀风铃 → 巨幕亮起 BGM 柔落。",
                    },
                    {
                        "num": "第 4 场",
                        "title": "领导致辞、烟花贺岁与黑屏出品落版",
                        "dur": "约 28 秒（含致辞）",
                        "mood": "黑金红盛典 · 圆满落幕",
                        "mood_cls": "pill-red",
                        "bubble": "",
                        "paras": [
                            "巨幕呈现领导致辞（实拍嵌入或音频口型同步），人物旁优雅浮现极简黑金介绍条：<b>「公司职务 姓名」</b>。",
                            "尾音落下衔接舞台礼盒跳动开盖，璀璨烟花于曜石黑穹顶盛放；全员礼服接力拜年并定格主标题后，画面转入纯黑屏，优雅淡出居中字样 <b>「公司出品」</b>。"
                        ],
                        "speech": "这是一份无比珍贵的年度礼物，/\n凝聚着每一位伙伴的专注与热爱。/\n新的一年，/让我们继续携手前行，/再创佳绩！",
                        "speech_note": "以上为示例占位致辞，斜杠「/」标定停顿气口，最终时长随实际录音/实拍确定。",
                        "pills": [f"定版主标：{title}", "最终黑屏淡出：公司出品"],
                        "audio": "致辞段主 BGM 压低 -15 dB；尾音接入礼盒跳动与烟花高潮，黑屏落版渐隐至静默。",
                    },
                ],
            }
        ],
        "gallery_pages": [
            {
                "kicker": "PART 03 · CHARACTERS, REFERENCES & BUBBLE CARDS",
                "title": "角色母版、参考实景与统一气泡卡片",
                "meta_right": "未授权出图时自动显示占位框<br>填入本地图片路径即可自动压缩内联",
                "blocks": [
                    {
                        "type": "wide",
                        "label": "1. 全员统一 3D 身份母版合集（双造型 / 工装态）",
                        "hint": "填入相对或绝对路径后自动嵌入",
                        "path": "",
                        "height": "46mm",
                        "fit": "cover",
                        "placeholder": "待填入全员定妆合集参考图路径",
                    },
                    {
                        "type": "two_col",
                        "items": [
                            {"label": "2. 核心道具 / 成果原型参考", "hint": "确保形态不跳级", "path": "", "height": "36mm", "badge": "关键锚点", "badge_cls": "pill-red", "caption": "在此嵌入甲方确认的产品/晶体/成果原型图。"},
                            {"label": "3. 真实场景 / 数据图表对比", "hint": "实拍参考或美化版", "path": "", "height": "36mm", "badge": "待补实景", "badge_cls": "pill-teal", "caption": "可切换 three_col（3 联实景）或 grid_2x2（原图+3 版美化）。"},
                        ],
                    },
                ],
                "bubble_cards": [
                    {"dept": "研发部", "name": "林明", "role": "核心架构师", "skill": "架构破局师"},
                    {"dept": "制造部", "name": "周远", "role": "工艺工程师", "skill": "精度控场王"},
                    {"dept": "市场部", "name": "陈夏", "role": "资深策划", "skill": "提案永动机"},
                    {"dept": "交付部", "name": "赵宁", "role": "质量经理", "skill": "零延误守门人"},
                ],
                "bubble_note": "所有人物共用同一套磨砂圆角气泡样式，后期统一叠于人物左上角或右上角，停留约 1.8–2.2 秒。",
                "station_matrix": [
                    ["研发部", "林明", "核心架构师", "架构破局师", "常规工装", "数字宇宙背景", "初始灵感 → 核心蓝图", "严禁单独举牌"],
                    ["制造部", "周远", "工艺工程师", "精度控场王", "工装+手套（不戴口罩）", "客户实景（待补）", "蓝图 → 成型半成品", "严禁提前变终态"],
                    ["市场部", "陈夏", "资深策划", "提案永动机", "常规工装", "现代展示区", "半成品 → 检验/方案定稿", "严禁杂乱贴纸"],
                    ["交付部", "赵宁", "质量经理", "零延误守门人", "常规工装", "QA 审验区", "签批放行 → 成品礼盒", "章须盖在报告上"],
                ],
                "asset_index": [
                    ["全员合集母版", "待生成 / 填入实际路径"],
                    ["场景实景照片", "04_原始素材/（待客户回传）"],
                ],
            }
        ],
        "part4": {
            "meta_right": f"共 {len(sb_rows)} 个 S0–S5 动态视频节点<br>全片节点时长严格闭合 ∑T_i == {target_duration_sec}s",
            "storyboard_rows": sb_rows,
            "duration_banner": (
                f"<strong>* MAGI-2 动态节点闭合铁律：</strong>单节点按剧本场景与语速动态设定 4–30s 整数秒（严禁一律 15s 平分），"
                f"当前 {len(sb_rows)} 个节点总和严格等于 <b>{target_duration_sec} 秒</b>；超过 20s 的长节点时间轴锚点数满足 K &gt;= max(4, ceil(T/8))。"
            ),
            "contrast_left": {
                "title": "前半段｜真实职场 × 纯净科技",
                "body": "还原真实、可信、洁净的现代业务环境，避免满屏传统贴纸削弱专业感；用克制的青蓝微光体现 AI 赋能。",
            },
            "contrast_right": {
                "title": "后半段｜现代高级黑金红盛典（非国风）",
                "body": "推门穿梭完成工装 → 礼服变装，曜石黑建筑、拉丝香槟金灯带与克制深酒红光幕集中释放，反差强烈。",
                "dark": True,
            },
            "music_segments": [
                {"tag": "S01 前段", "name": "虚幻氛围乐", "desc": "空灵铺底，无强鼓点", "cls": "m-ethereal"},
                {"tag": "片名 → S03", "name": "切换正式 BGM", "desc": "片名弹出瞬间踩点起势", "cls": "m-main"},
                {"tag": "S04", "name": "推门穿梭爆发", "desc": "轰鸣+扫频+变装闪耀", "cls": "m-warp"},
                {"tag": "S05", "name": "压低垫乐", "desc": "压低 -15 dB 托举原声", "cls": "m-duck"},
                {"tag": "S06", "name": "高潮与落幕", "desc": "烟花峰值收拍转静默", "cls": "m-peak"},
            ],
            "music_note": "单镜 AI 生成时建议关 BGM 仅留环境拟音，剪辑端统一铺设双段配乐确保切点利落。",
            "speech_card_title": "2. 领导致辞定稿文案（带「/」节奏停顿）",
            "speech_card_lines": [
                "这是一份无比珍贵的年度礼物，/",
                "凝聚着每一位伙伴的专注与热爱。/",
                "新的一年，/让我们继续携手前行，/再创佳绩！",
            ],
            "speech_card_note": "最终镜头时长严格对齐实际录音/实拍，尾句后留 0.3 秒呼吸拍衔接开盒。",
            "relay_card_title": "3. 结尾接力拜年词（礼服出镜，每人一句）",
            "relay_lines": [
                ["研发部 · 林明", "新的一年——"],
                ["制造部 · 周远", "和 AI 一起——"],
                ["市场部 · 陈夏", "把每一份作品——"],
                ["交付部 · 赵宁", "做得更稳、更出色！新春快乐！"],
            ],
            "endcard_summary": f"主标题：<b>{title}</b><br>最终黑屏淡出（必留）：<b>公司出品</b>",
            "egg_changes": [
                ["单独举牌介绍", "已升级", "取消举牌停顿，改为后期在人物肩侧叠统一气泡卡片。"],
                ["推门穿梭礼服变装", "核心亮点", "一镜完成工装→礼服华丽切换，形成强烈记忆点。"],
                ["片尾黑屏出品落版", "必留", "全片最末画面统一黑屏淡出居中出品方字样。"],
            ],
            "postprod_note": (
                "<b>① 后期统一叠加：</b>人物统一气泡卡片、开场主片名、真实数据图表/谱图动效、报告锐化印文、领导介绍名条、致辞同步字幕、定版主标与最终黑屏出品落版。<br>"
                "<b>② 资产投喂纪律：</b>严格按当前镜头所处业务阶段挂载参考图，杜绝把终态成品提前连入前序环节。"
            ),
        },
        "shots_per_page": 2,
        "shots": _build_closed_sample_shots(title, sb_rows),
        "signoff": {
            "global_rules": [
                "<b>MAGI-2 动态节点与闭合铁律：</b>单视频节点按剧本场景、台词字数与空间连通性动态设定 4–30s 整数秒（严禁一律 15s 平分），全片节点总和严格等于目标总片长；T &gt; 20s 节点时间轴至少 K &gt;= max(4, ceil(T/8)) 段锚点。",
                "<b>角色一致性与按需挂载（refImages ≤ 10）：</b>严格锚定双造型三视图上下半区；未出场角色严禁挂载，S1 纯空景节点严禁挂载任何人物参考图。",
                "<b>空间防跳轴与 @场景地图 防污染：</b>多子镜头及长调度必挂无汉字纯净版 <code>@场景地图</code>，并在【约束】第 1 条置顶禁止俯视图/圆点/箭头入成片。",
                "<b>台词与旁白物理隔离及条件折叠：</b>角色口型同步对白与独立画外音旁白时间错开；无对白或无旁白时直接折叠写“无”，清除残留口型引导词。",
                f"<b>文字约束无冲突与成片规格：</b>16:9 横屏 1080p（25fps）原生同步音频，建议命名 <code>{title}_年会暖场视频_{version}.mp4</code>。",
            ],
            "template_text": (
                "【节点元数据】节点编号：{Nxx} ｜ 戏剧段落：{…} ｜ 镜头样式：{S0–S5} ｜ 模型与规格：MAGI-2（1080p 25fps · {画幅} · 时长：{T 秒}） ｜ 前后衔接：{承接上节点 → 交接下节点}\n"
                "【参考素材】@图1…@图N（1–10 张按需动态挂载：出场角色双造型上/下半区 + 按需道具 + 空景/入景基准 + @场景地图；未出场角色与纯空景人物图禁挂）\n"
                "【整体设定】风格：{S1–S6 画风} ｜ 画幅：{16:9/9:16} ｜ 时长：{T 秒整数} ｜ 色调与光线：{…} ｜ 整体氛围：{…}\n"
                "【场景】{地点/时间/陈设/前中后景}；空间布局参照 @场景地图，全程保持同一或物理连通空间。\n"
                "【角色】{出场角色外形参照 @图X 上/下半区、服装、初始点位、声音；纯空景写“无”}\n"
                "【镜头时间轴】调度模式：{一镜到底 / 多子镜头} ｜ 0–t1 秒｜起幅承接：{…} … t_k–T 秒｜{…} / 结束画面：{末帧构图与动势}（T>20s 必须 K>=max(4,ceil(T/8)) 段）\n"
                "【角色台词】{语言 + 起–止秒｜说话角色/对象/台词/语气/表演/反应；无对白写“无（全程闭口不说话）”并删口型引导词}\n"
                "【旁白】{声音特征 + 起–止秒｜旁白：“…”（与角色台词错开，不触发口型）；无旁白写“无（全程无画外音旁白）”}\n"
                "【声音设计】背景音乐 / 环境音 / 动作拟音 / 特殊音效 / 声音空间与层次\n"
                "【约束】1. 【本镜专属禁忌】：{置顶排雷}；2–15. 完整保留 14 条硬约束 + 20–30s 长镜头后半程防脸部/体型/服装漂移。"
            ),
            "workflow_steps": (
                "<b>第 1 步（素材齐套与来稿确认）：</b>收齐甲方实景照、人物照、定稿文案/致辞录音及矢量 Logo，锁死目标总片长与 S0–S5 动态节点闭合表。<br>"
                "<b>第 2 步（关键静帧与 @场景地图 锁样）：</b>按授权分批确认角色双造型定妆、空景母版、<code>@场景地图</code>（俯瞰圆形动线启动图）与人物入景分镜图。<br>"
                "<b>第 3 步（入画布待确认与后期合成）：</b>将审定素材与 MAGI-2 9+1 模块指令摆放入画布（不用首尾帧、严禁自动触发视频生成），人工确认出片后在剪辑端叠加气泡卡、片名、字幕与最终落版。"
            ),
            "signers": ["甲方内容审核", "专业细节复核", f"视频制作执行方（{version}）"],
        },
        "sanity_checks": {
            "must_contain": [title, "公司出品"],
            "must_not_match": ["TODO_REPLACE_ME"],
        },
    }


def render_markdown(data: Dict[str, Any], rules: Optional[List[Dict[str, Any]]] = None) -> str:
    meta = data["meta"]
    p1 = data.get("part1", {})
    p4 = data.get("part4", {})
    lines: List[str] = [
        f"# 《{meta['title']}》完整剧本与分镜脚本（{meta.get('version', 'v1.0')}）\n",
        f"> **报送 / 客户单位**：{meta.get('org', '')}  ",
        f"> **版本说明**：{meta.get('version_badge', '')}（{meta.get('date', '')}）  ",
        "> **核心规格**：" + " ｜ ".join(f"{s['label']}：{s['value']}" for s in meta.get("specs", [])) + "\n",
    ]
    if meta.get("brief"):
        lines += [f"## {meta.get('brief_title', '创意简介')}\n", strip_html(meta["brief"]) + "\n"]
    lines += render_client_qa_md(data.get("client_qa"), rules or [])

    if p1:
        lines.append("## PART 01｜修改意见落实与结构对照\n")
        if p1.get("latest_highlights"):
            lines.append(f"**{strip_html(p1.get('latest_highlights_title', '本轮修订摘要'))}**")
            for h in p1["latest_highlights"]:
                lines.append(f"- {strip_html(h)}")
            lines.append("")
        if p1.get("revisions"):
            lines += ["| 修改项 | 旧版现状 | 新版修订方案 | 镜号 / 状态 |", "|---|---|---|---|"]
            for row in p1["revisions"]:
                lines.append("| " + " | ".join(strip_html(c).replace("\n", "；") for c in row) + " |")
            lines.append("")
        if p1.get("structure_map"):
            lines += ["### 镜号结构映射\n", "| 旧版 | 新版 | 调整说明 |", "|---|---|---|"]
            for row in p1["structure_map"]:
                lines.append("| " + " | ".join(strip_html(c) for c in row) + " |")
            lines.append("")
        if p1.get("pending_items"):
            lines.append("### 待甲方提供 / 确认清单\n")
            for idx, (k, v) in enumerate(p1["pending_items"], 1):
                lines.append(f"{idx}. **{strip_html(k)}**：{strip_html(v)}")
            lines.append("")

    if data.get("screenplay_pages"):
        lines.append("---\n\n## PART 02｜完整剧本（故事阅读版）\n")
        for pg in data["screenplay_pages"]:
            for sc in pg.get("scenes", []):
                lines.append(f"### {sc['num']}｜{sc['title']}（{sc.get('dur', '')} · {sc.get('mood', '')}）")
                if sc.get("bubble"):
                    lines.append(f"- **气泡卡片**：{strip_html(sc['bubble'])}")
                for para in sc.get("paras", []):
                    lines.append(strip_html(para))
                if sc.get("speech"):
                    lines.append("")
                    for sl in sc["speech"].splitlines():
                        lines.append(f"> {sl}  ")
                    if sc.get("speech_note"):
                        lines.append(f"\n*注：{strip_html(sc['speech_note'])}*")
                    lines.append("")
                if sc.get("pills"):
                    lines.append("- **字卡 / 备注**：" + " ｜ ".join(strip_html(x) for x in sc["pills"]))
                if sc.get("audio"):
                    lines.append(f"- **音乐与音效**：{strip_html(sc['audio'])}")
                lines.append("")

    for gp in data.get("gallery_pages", []):
        if gp.get("station_matrix"):
            lines += [
                "---\n\n## PART 03｜角色着装、气泡卡片与严控总表\n",
                "| 部门 | 姓名 | 职位 | 技能 | 着装 / PPE | 场景背景 | 形态演变 | 严禁事项 |",
                "|---|---|---|---|---|---|---|---|",
            ]
            for row in gp["station_matrix"]:
                lines.append("| " + " | ".join(strip_html(c) for c in row) + " |")
            lines.append("")

    if p4.get("storyboard_rows"):
        lines += [
            "---\n\n## PART 04｜完整分镜制作总表\n",
            "| 镜号 | 参考时码 | 时长 | 阶段与氛围 | 画面核心 | 气泡卡 / 台词 / 字幕 | 音乐与音效 | 状态 |",
            "|---|---|---|---|---|---|---|---|",
        ]
        for row in p4["storyboard_rows"]:
            lines.append("| " + " | ".join(strip_html(c).replace("\n", "；") for c in row) + " |")
        lines.append("")
        if p4.get("speech_card_lines"):
            lines += ["### 领导致辞定稿\n", "```text", *p4["speech_card_lines"], "```\n"]
        if p4.get("relay_lines"):
            lines.append("### 结尾接力拜年词\n")
            for who, text in p4["relay_lines"]:
                lines.append(f"- **{who}**：{text}")
            lines.append("")

    if data.get("shots"):
        lines.append("---\n\n## PART 05｜逐节点 MAGI-2 执行脚本（9+1 模块）\n")
        for sc in data["shots"]:
            lines.append(f"### {sc['code']}｜{sc['name']}（{sc.get('dur', '')}）\n")
            lines.append("```text")
            if sc.get("node_meta") or sc.get("shot_style"):
                lines.append("【节点元数据】")
                if sc.get("node_meta"):
                    lines.append(strip_html(sc["node_meta"]))
                else:
                    lines.append(f"节点编号：{sc['code']} ｜ 镜头样式：{sc.get('shot_style', 'S3')} ｜ 时长：{sc.get('dur', '')} ｜ 前后衔接：自然动作衔接")
                lines.append("")
            lines.append("【参考素材】")
            lines.extend(strip_html(r) for r in sc.get("refs", []))
            lines.append("\n【整体设定】\n" + strip_html(sc.get("setting", "")))
            lines.append("\n【场景】\n" + strip_html(sc.get("space", "")))
            if sc.get("characters"):
                lines.append("\n【角色】\n" + strip_html(sc["characters"]))
            lines.append("\n【镜头时间轴】")
            lines.extend(strip_html(t) for t in sc.get("timeline", []))
            if sc.get("dialogue") or sc.get("narration"):
                lines.append("\n【角色台词】\n" + strip_html(sc.get("dialogue", "")))
                lines.append("\n【旁白】\n" + strip_html(sc.get("narration", "")))
                if sc.get("overlay"):
                    lines.append("\n【执行注意】\n后期叠字：" + strip_html(sc["overlay"]))
            else:
                lines.append("\n【气泡卡片 / 台词 / 字幕】\n" + strip_html(sc.get("overlay", "无")))
            snd_label = "【声音设计】" if sc.get("sound_design") else "【声音】"
            lines.append(f"\n{snd_label}\n" + strip_html(sc.get("sound_design") or sc.get("sound", "")))
            lines.append("\n【约束】\n" + strip_html(sc.get("constraint", "")))
            lines.append("```\n")

    return "\n".join(lines)


def render_gallery_block(blk: Dict[str, Any], base_dir: Path, quality: int) -> str:
    btype = blk.get("type", "wide")
    if btype == "wide":
        img = render_img_or_placeholder(
            blk.get("path", ""),
            base_dir,
            blk.get("label", "主图"),
            max_w=blk.get("max_w", 1350),
            quality=quality,
            height_css=blk.get("height", "50mm"),
            fit=blk.get("fit", "cover"),
            obj_pos=blk.get("obj_pos", "center"),
            placeholder_text=blk.get("placeholder", "待甲方提供 / 待授权出图"),
        )
        note = f'<div class="small-note">{blk["note"]}</div>' if blk.get("note") else ""
        return (
            f'<div class="gallery-block">'
            f'<div class="gallery-label">{esc(blk.get("label", ""))}<span>{esc(blk.get("hint", ""))}</span></div>'
            f'<div class="gallery-frame">{img}</div>{note}</div>'
        )
    if btype == "two_col":
        cols = []
        for it in blk.get("items", []):
            badge = f'<span class="pill {esc(it.get("badge_cls", "pill-teal"))}">{esc(it["badge"])}</span>' if it.get("badge") else f'<span>{esc(it.get("hint", ""))}</span>'
            img = render_img_or_placeholder(
                it.get("path", ""),
                base_dir,
                it.get("label", ""),
                max_w=it.get("max_w", 900),
                quality=quality,
                height_css=it.get("height", "40mm"),
                fit=it.get("fit", "cover"),
                placeholder_text=it.get("placeholder", "待补素材"),
            )
            cap = f'<div class="fix-cap">{it["caption"]}</div>' if it.get("caption") else ""
            cols.append(
                f'<div class="tile-box"><div class="gallery-label">{esc(it.get("label", ""))}{badge}</div>'
                f'<div class="gallery-frame">{img}</div>{cap}</div>'
            )
        sub = f'<div class="sub-h">{esc(blk["heading"])}</div>' if blk.get("heading") else ""
        return f'{sub}<div class="gallery-2col">{"".join(cols)}</div>'
    if btype == "three_col":
        cols = []
        for it in blk.get("items", []):
            img = render_img_or_placeholder(
                it.get("path", ""),
                base_dir,
                it.get("label", ""),
                max_w=it.get("max_w", 860),
                quality=quality,
                height_css=it.get("height", "48mm"),
                fit=it.get("fit", "cover"),
                placeholder_text=it.get("placeholder", "待补实景图"),
            )
            cap = f'<div class="lab-cap"><b>{esc(it.get("label", ""))}</b><br>{it.get("caption", "")}</div>'
            cols.append(f'<div class="lab-tile">{img}{cap}</div>')
        ratios = blk.get("columns", "1fr 1fr 1fr")
        sub = f'<div class="sub-h">{esc(blk["heading"])}</div>' if blk.get("heading") else ""
        return f'{sub}<div class="lab-3col" style="grid-template-columns:{ratios};">{"".join(cols)}</div>'
    if btype == "grid_2x2":
        cells = []
        for it in blk.get("items", []):
            rec = " rec" if it.get("highlight") else ""
            badge = f'<span class="pill {esc(it.get("badge_cls", "pill-gray"))}">{esc(it["badge"])}</span>' if it.get("badge") else ""
            img = render_img_or_placeholder(
                it.get("path", ""),
                base_dir,
                it.get("label", ""),
                max_w=it.get("max_w", 960),
                quality=quality,
                height_css=it.get("height", "48mm"),
                fit=it.get("fit", "cover"),
                placeholder_text=it.get("placeholder", "待补图样"),
            )
            note = f'<div class="chrom-note">{it["caption"]}</div>' if it.get("caption") else ""
            cells.append(f'<div class="chrom-tile{rec}"><div class="chrom-head"><span>{esc(it.get("label", ""))}</span>{badge}</div>{img}{note}</div>')
        sub = f'<div class="sub-h">{esc(blk["heading"])}</div>' if blk.get("heading") else ""
        return f'{sub}<div class="chrom-2x2">{"".join(cells)}</div>'
    if btype == "banner":
        return f'<div class="info-banner" style="margin:3pt 0 5pt;padding:4pt 8pt;font-size:6.9pt;">{blk.get("html", "")}</div>'
    return ""


def render_html(
    data: Dict[str, Any], base_dir: Path, quality: int = 83, rules: Optional[List[Dict[str, Any]]] = None
) -> str:
    t = THEMES.get(data.get("theme", "editorial-warm"), THEMES["editorial-warm"])
    meta = data["meta"]
    title = meta["title"]
    org = meta.get("org", "")
    version = meta.get("version", "v1.0")
    footer_left = meta.get("footer_left", f"{version} · 客户审校与制作手册")

    specs_html = "".join(
        f'<div class="spec-chip">{esc(s["label"])}：<b>{esc(s["value"])}</b></div>'
        for s in meta.get("specs", [])
    )
    hero_img = render_img_or_placeholder(
        meta.get("hero_image", ""),
        base_dir,
        f"{title} 主视觉",
        max_w=1450,
        quality=min(88, quality + 2),
        height_css=meta.get("hero_height", "96mm"),
        fit="cover",
        placeholder_text=meta.get("hero_placeholder", "主视觉 / 全员定妆合集占位（按需生图）"),
    )
    hero_caps = "".join(f"<span>{c}</span>" for c in meta.get("hero_captions", []))
    toc_items = meta.get("toc", [])
    toc_cols = max(1, min(6, len(toc_items)))
    toc_html = "".join(
        f'<div class="toc-item"><div class="toc-num">{esc(x["num"])}</div>'
        f'<div class="toc-name">{esc(x["name"])}</div>'
        f'<div class="toc-desc">{esc(x["desc"])}</div></div>'
        for x in toc_items
    )
    former_html = f'<div class="cover-former">{esc(meta["former_title"])}</div>' if meta.get("former_title") else ""

    # PART 00 客户疑问与需求确认
    p0_html = render_client_qa_html(data.get("client_qa"), rules or [], meta.get("date", ""))

    # PART 01
    p1 = data.get("part1")
    p1_html = ""
    if p1:
        hi_html = ""
        if p1.get("latest_highlights"):
            hi_html = (
                '<div class="hi-strip">'
                f'<b class="hi-title">{p1.get("latest_highlights_title", "本轮重点修订")}：</b> '
                + " ".join(p1["latest_highlights"])
                + "</div>"
            )
        rev_rows = "".join(
            f'<tr><td class="td-strong">{esc(r[0])}</td><td class="td-muted">{esc(r[1])}</td>'
            f'<td>{r[2]}</td><td class="td-center"><span class="st-badge {status_class(r[3])}">{esc(r[3])}</span></td></tr>'
            for r in p1.get("revisions", [])
        )
        map_rows = "".join(
            f'<tr><td class="td-muted">{esc(r[0])}</td><td class="td-strong">{esc(r[1])}</td><td>{esc(r[2])}</td></tr>'
            for r in p1.get("structure_map", [])
        )
        rec_box = f'<div class="rec-strip">{p1["received_summary"]}</div>' if p1.get("received_summary") else ""
        pend_li = "".join(f'<li><b>{esc(k)}：</b>{esc(v)}</li>' for k, v in p1.get("pending_items", []))
        pend_note = f'<div class="small-note pend-note">{esc(p1["pending_note"])}</div>' if p1.get("pending_note") else ""
        p1_html = f"""
        <div class="section-break">
          <div class="sec-header">
            <div>
              <span class="sec-kicker">PART 01 · REVISION LOG &amp; STRUCTURE MAPPING</span>
              <h2 class="sec-title">修改意见落实与项目状态对照</h2>
            </div>
            <div class="sec-meta">{p1.get("meta_right", "")}</div>
          </div>
          <div class="info-banner compact-banner">{p1.get("global_banner", "")}</div>
          {hi_html}
          <table class="rev-tbl">
            <thead><tr>
              <th style="width:16%;">修改项</th>
              <th style="width:24%;">旧版现状</th>
              <th style="width:47%;">新版修订方案</th>
              <th style="width:13%;text-align:center;">镜号 / 状态</th>
            </tr></thead>
            <tbody>{rev_rows}</tbody>
          </table>
          <div class="two-col-asym">
            <div>
              <div class="sub-h" style="margin-top:2pt;">镜号结构映射</div>
              <table class="compact-tbl">
                <thead><tr><th style="width:30%;">旧版</th><th style="width:37%;">新版</th><th style="width:33%;">调整说明</th></tr></thead>
                <tbody>{map_rows}</tbody>
              </table>
              <div class="small-note">{p1.get("duration_note", "")}</div>
            </div>
            <div class="pending-box">
              <h4>素材到位与待甲方确认清单</h4>
              {rec_box}
              <ol>{pend_li}</ol>
              {pend_note}
            </div>
          </div>
        </div>"""

    # PART 02 Screenplay pages
    sp_pages_html = []
    sp_pages = data.get("screenplay_pages", [])
    for idx, pg in enumerate(sp_pages):
        banner = f'<div class="info-banner">{data["screenplay_arc"]}</div>' if idx == 0 and data.get("screenplay_arc") else ""
        cards = []
        for sc in pg.get("scenes", []):
            bubble = f'<div class="bubble-tag">{esc(sc["bubble"])}</div>' if sc.get("bubble") else ""
            paras = "".join(f"<p>{p}</p>" for p in sc.get("paras", []))
            speech = ""
            if sc.get("speech"):
                sl = "<br>".join(esc(x) for x in sc["speech"].splitlines())
                sn = f'<div class="speech-note">注：{esc(sc["speech_note"])}</div>' if sc.get("speech_note") else ""
                speech = f'<div class="real-audio-box"><div class="box-kicker">领导致辞定稿（带「/」节奏停顿）</div><p class="speech-lines">{sl}</p>{sn}</div>'
            pills = '<div class="pill-row">' + "".join(f'<span class="subtitle-pill">{esc(x)}</span>' for x in sc.get("pills", [])) + "</div>" if sc.get("pills") else ""
            audio = f'<div class="scene-audio"><b>音乐与音效：</b>{esc(sc["audio"])}</div>' if sc.get("audio") else ""
            cards.append(
                f'<div class="scene-card"><div class="scene-head">'
                f'<div class="scene-head-l"><span class="scene-num">{esc(sc["num"])}</span><h3 class="scene-title">{esc(sc["title"])}</h3></div>'
                f'<div class="scene-head-r"><span class="pill {esc(sc.get("mood_cls", "pill-teal"))}">{esc(sc.get("mood", ""))}</span>'
                f'<span class="scene-dur-tag">{esc(sc.get("dur", ""))}</span></div>'
                f'</div><div class="scene-body">{bubble}{paras}{speech}{pills}{audio}</div></div>'
            )
        end_mark = f'<div class="end-mark">—— 全 剧 终 · {esc(version)} ——</div>' if idx == len(sp_pages) - 1 else ""
        sp_pages_html.append(
            f'<div class="section-break"><div class="sec-header"><div>'
            f'<span class="sec-kicker">PART 02 · FULL SCREENPLAY</span>'
            f'<h2 class="sec-title">{esc(pg.get("title", "完整剧本"))}</h2>'
            f'</div><div class="sec-meta">{pg.get("meta_right", "")}</div></div>'
            f'{banner}{"".join(cards)}{end_mark}</div>'
        )

    # PART 03 Gallery pages
    gp_pages_html = []
    for gp in data.get("gallery_pages", []):
        blks = "".join(render_gallery_block(b, base_dir, quality) for b in gp.get("blocks", []))
        bubbles_html = ""
        bcards = gp.get("bubble_cards", [])
        if bcards:
            cols = max(1, min(6, len(bcards)))
            items = "".join(
                f'<div class="bm-card"><div class="bm-top"><span class="bm-dept">{esc(b["dept"])}</span><span class="bm-ai-dot">ID CARD</span></div>'
                f'<div class="bm-name">{esc(b["name"])}</div><div class="bm-role">{esc(b["role"])}</div>'
                f'<div class="bm-skill"><span>技能</span>{esc(b["skill"])}</div><div class="bm-tail"></div></div>'
                for b in bcards
            )
            bnote = f'<div class="small-note" style="margin:-2pt 0 6pt;">{gp["bubble_note"]}</div>' if gp.get("bubble_note") else ""
            bubbles_html = f'<div class="sub-h">统一气泡人设卡片视觉示意（后期统一叠字，非手持名牌）</div><div class="bubble-grid" style="grid-template-columns:repeat({cols},1fr);">{items}</div>{bnote}'
        matrix_html = ""
        if gp.get("station_matrix"):
            mrows = "".join(
                f'<tr><td class="c-code">{esc(r[0])}</td><td><b>{esc(r[1])}</b><br><span class="sub-cell">{esc(r[2])}</span></td>'
                f'<td>{esc(r[3])}</td><td>{esc(r[4])}</td><td>{esc(r[5])}</td><td class="teal-txt"><b>{esc(r[6])}</b></td>'
                f'<td class="warn-cell">{esc(r[7])}</td></tr>'
                for r in gp["station_matrix"]
            )
            matrix_html = (
                '<div class="sub-h">角色着装（PPE）、场景来源与核心形态严控总表</div>'
                '<table class="compact-tbl"><thead><tr>'
                '<th style="width:8%;text-align:center;">部门</th><th style="width:11%;">姓名/职位</th>'
                '<th style="width:12%;">气泡技能</th><th style="width:15%;">着装 / PPE</th>'
                '<th style="width:15%;">场景来源</th><th style="width:18%;">形态演变</th><th style="width:21%;">严禁事项</th>'
                f'</tr></thead><tbody>{mrows}</tbody></table>'
            )
        idx_html = ""
        if gp.get("asset_index"):
            a_items = "".join(f'<div><b>{esc(k)}：</b><code>{esc(v)}</code></div>' for k, v in gp["asset_index"])
            idx_html = f'<div class="detail-card" style="margin-top:6pt;"><h4>本地资产路径索引</h4><div class="egg-grid">{a_items}</div></div>'
        foot_note = f'<div class="common-footer-box" style="margin:4pt 0 0;">{gp["footer_html"]}</div>' if gp.get("footer_html") else ""
        gp_pages_html.append(
            f'<div class="section-break"><div class="sec-header" style="margin-bottom:6pt;padding-bottom:4pt;"><div>'
            f'<span class="sec-kicker">{esc(gp.get("kicker", "PART 03 · VISUAL ASSETS"))}</span>'
            f'<h2 class="sec-title">{esc(gp.get("title", "角色与参考素材"))}</h2>'
            f'</div><div class="sec-meta">{gp.get("meta_right", "")}</div></div>'
            f'{blks}{bubbles_html}{matrix_html}{idx_html}{foot_note}</div>'
        )

    # PART 04 Storyboard & Audio
    p4 = data.get("part4")
    p4_html = ""
    if p4:
        sb_rows = "".join(
            f'<tr><td class="c-code">{esc(r[0])}<div class="c-time-sub">{esc(r[1])}</div></td>'
            f'<td class="c-dur">{esc(r[2])}</td>'
            f'<td class="td-mood">{esc(r[3]).replace(chr(10), "<br>")}</td>'
            f'<td>{esc(r[4])}</td>'
            f'<td>{esc(r[5]).replace(chr(10), "<br>")}</td>'
            f'<td>{esc(r[6]).replace(chr(10), "<br>")}</td>'
            f'<td class="td-center"><span class="st-badge {status_class(r[7])}">{esc(r[7]).replace(chr(10), "<br>")}</span></td></tr>'
            for r in p4.get("storyboard_rows", [])
        )
        cl = p4.get("contrast_left")
        cr = p4.get("contrast_right")
        contrast_html = ""
        if cl and cr:
            cr_cls = "detail-card dark-card" if cr.get("dark") else "detail-card red-card"
            contrast_html = (
                '<div class="sub-h">视觉色彩与氛围叙事对比</div><div class="two-cards">'
                f'<div class="detail-card teal-card"><h4>{esc(cl["title"])}</h4>{cl["body"]}</div>'
                f'<div class="{cr_cls}"><h4>{esc(cr["title"])}</h4>{cr["body"]}</div>'
                '</div>'
            )
        msegs = p4.get("music_segments", [])
        mstrip = "".join(
            f'<div class="m-seg {esc(m.get("cls", "m-main"))}"><div class="m-tag">{esc(m["tag"])}</div>'
            f'<div class="m-name">{esc(m["name"])}</div><div class="m-desc">{esc(m["desc"])}</div></div>'
            for m in msegs
        )
        speech_br = "<br>".join(esc(x) for x in p4.get("speech_card_lines", []))
        relay_li = "".join(f'<li><b>{esc(w)}：</b>{esc(tx)}</li>' for w, tx in p4.get("relay_lines", []))
        egg_rows = "".join(
            f'<tr><td class="td-strong">{esc(r[0])}</td>'
            f'<td class="td-center"><span class="st-badge {status_class(r[1])}">{esc(r[1])}</span></td>'
            f'<td>{esc(r[2])}</td></tr>'
            for r in p4.get("egg_changes", [])
        )
        p4_html = f"""
        <div class="section-break">
          <div class="sec-header"><div>
            <span class="sec-kicker">PART 04 · MASTER STORYBOARD TABLE</span>
            <h2 class="sec-title">完整分镜制作总表</h2>
          </div><div class="sec-meta">{p4.get("meta_right", "")}</div></div>
          <table class="sb-tbl"><thead><tr>
            <th style="width:8.5%;text-align:center;">镜号/时码</th><th style="width:6%;text-align:center;">时长</th>
            <th style="width:10.5%;">阶段与氛围</th><th style="width:31.5%;">画面核心与转化动作</th>
            <th style="width:18.5%;">气泡卡/台词/字幕</th><th style="width:15%;">音乐与音效</th>
            <th style="width:10%;text-align:center;">状态</th>
          </tr></thead><tbody>{sb_rows}</tbody></table>
          <div class="info-banner compact-banner">{p4.get("duration_banner", "")}</div>
          {contrast_html}
        </div>
        <div class="section-break">
          <div class="sec-header"><div>
            <span class="sec-kicker">PART 04 · AUDIO DESIGN, SPEECH &amp; RULES</span>
            <h2 class="sec-title">音乐声景方案、定稿致辞与制作规范</h2>
          </div><div class="sec-meta">双段音乐切点 · 后期叠字分工</div></div>
          <div class="sub-h" style="margin-top:0;">1. 全片音乐声景结构</div>
          <div class="music-strip" style="grid-template-columns:repeat({max(1, len(msegs))},1fr);">{mstrip}</div>
          <div class="small-note" style="margin-bottom:7pt;">{esc(p4.get("music_note", ""))}</div>
          <div class="two-cards">
            <div class="detail-card teal-card">
              <h4>{esc(p4.get("speech_card_title", "领导致辞定稿"))}</h4>
              <div class="speech-card-body">{speech_br}</div>
              <div class="small-note" style="margin-top:4pt;">{esc(p4.get("speech_card_note", ""))}</div>
            </div>
            <div class="detail-card red-card">
              <h4>{esc(p4.get("relay_card_title", "结尾接力拜年词"))}</h4>
              <ul class="relay-ul">{relay_li}</ul>
              <div class="endcard-box">{p4.get("endcard_summary", "")}</div>
            </div>
          </div>
          <div class="sub-h">4. 细节彩蛋保留与调整对照</div>
          <table class="compact-tbl"><thead><tr>
            <th style="width:20%;">项目</th><th style="width:13%;text-align:center;">处理方式</th><th style="width:67%;">落实方案</th>
          </tr></thead><tbody>{egg_rows}</tbody></table>
          <div class="common-footer-box" style="margin-top:6pt;"><h4>5. AI 生成与后期叠字分工建议</h4>{p4.get("postprod_note", "")}</div>
        </div>"""

    # PART 05 Shots + Signoff
    shots = data.get("shots", [])
    per_page = max(1, int(data.get("shots_per_page", 2)))
    shot_pages_html = []
    for start in range(0, len(shots), per_page):
        chunk = shots[start : start + per_page]
        hdr = ""
        if start == 0:
            hdr = (
                f'<div class="sec-header" style="margin-bottom:6pt;padding-bottom:4pt;"><div>'
                f'<span class="sec-kicker">PART 05 · MAGI-2 DYNAMIC NODE PROMPTS ({len(shots)} NODES)</span>'
                f'<h2 class="sec-title">逐节点执行脚本（9+1 模块动态时长模板）</h2>'
                f'</div><div class="sec-meta">可直接复制录入画布或 MAGI-2 视频生成节点</div></div>'
            )
        cards = []
        for sc in chunk:
            meta_strip_html = (
                f'<div class="shot-block" style="background:var(--gold-tint);border:0.45pt solid rgba(182,132,43,0.38);padding:2.8pt 6pt;margin-bottom:3.6pt;">'
                f'<div class="mini-text" style="font-size:6.45pt;color:#5D4110;"><b>节点元数据：</b>{sc["node_meta"]}</div></div>'
                if sc.get("node_meta")
                else ""
            )
            char_html = (
                f'<div class="mini-sep"></div><div class="mini-label">出场角色</div><div class="mini-text">{sc["characters"]}</div>'
                if sc.get("characters")
                else ""
            )
            if sc.get("dialogue") or sc.get("narration"):
                dlg_block = (
                    f'<div class="shot-block {esc(sc.get("dialogue_cls", "dialogue-red"))}">'
                    f'<div class="mini-label">角色台词 &amp; 画外音旁白（物理隔离 / 条件折叠）</div>'
                    f'<div class="mini-text"><b>【角色台词】</b>{sc.get("dialogue", "无")}<br>'
                    f'<b>【旁白】</b>{sc.get("narration", "无")}'
                    + (f'<br><b>【后期字卡】</b>{sc["overlay"]}' if sc.get("overlay") else "")
                    + "</div></div>"
                )
            else:
                dlg_block = (
                    f'<div class="shot-block {esc(sc.get("dialogue_cls", "dialogue-red"))}">'
                    f'<div class="mini-label">气泡卡片 · 台词 · 字幕</div><div class="mini-text">{sc.get("overlay", "")}</div></div>'
                )
            snd_html = sc.get("sound_design") or sc.get("sound", "")
            cards.append(
                f'<div class="shot-card {esc(sc.get("card_cls", ""))}">'
                f'<div class="shot-head"><div class="shot-head-left">'
                f'<span class="shot-code">{esc(sc["code"])}</span>'
                f'<h3 class="shot-name">{esc(sc["name"])}</h3>'
                f'<span class="pill {esc(sc.get("badge_cls", "pill-red"))}">{esc(sc.get("badge", ""))}</span>'
                f'</div><div class="shot-dur">{esc(sc.get("dur", ""))}</div></div>'
                f'{meta_strip_html}'
                f'<div class="shot-grid">'
                f'<div class="shot-col"><div class="mini-label">参考素材（refImages ≤ 10）</div><div class="mini-text">{"<br>".join(sc.get("refs", []))}</div></div>'
                f'<div class="shot-col"><div class="mini-label">整体设定</div><div class="mini-text">{sc.get("setting", "")}</div>'
                f'<div class="mini-sep"></div><div class="mini-label">场景空间</div><div class="mini-text">{sc.get("space", "")}</div>{char_html}</div>'
                f'</div>'
                f'<div class="shot-block timeline-block"><div class="mini-label">镜头时间轴</div><div class="mini-text">{"<br>".join(sc.get("timeline", []))}</div></div>'
                f'{dlg_block}'
                f'<div class="shot-sound"><strong>声音设计：</strong>{snd_html}</div>'
                f'<div class="shot-constraint-inline"><strong>约束与排雷：</strong>{sc.get("constraint", "")}</div>'
                f'</div>'
            )
        shot_pages_html.append(f'<div class="section-break">{hdr}{"".join(cards)}</div>')

    so = data.get("signoff")
    signoff_html = ""
    if so:
        rules = "<br>".join(f"{i}. {r}" for i, r in enumerate(so.get("global_rules", []), 1))
        signers = "".join(
            f'<div class="sign-box"><b>{esc(s)}</b><div class="sign-line"><span>签字 / 确认：</span><span>____ / __ / __</span></div></div>'
            for s in so.get("signers", ["甲方内容审核", "专业细节复核", "制作执行方"])
        )
        signoff_html = f"""
        <div class="section-break">
          <div class="sec-header" style="margin-bottom:7pt;"><div>
            <span class="sec-kicker">PART 05 · GLOBAL CONSTRAINTS &amp; SIGN-OFF</span>
            <h2 class="sec-title">全局制作约束、通用模板与三方签核</h2>
          </div><div class="sec-meta">{esc(meta.get("date", ""))} · {esc(version)}</div></div>
          <div class="common-footer-box"><h4>全局公共制作约束</h4>{rules}</div>
          <div class="common-footer-box" style="background:#FFFFFF;border-color:#E6DDD0;">
            <h4 style="color:var(--teal-deep);">单镜提示词复用模板</h4>
            <div class="template-pre">{esc(so.get("template_text", ""))}</div>
          </div>
          <div class="common-footer-box">
            <h4>推进顺序建议（避免返工与无效消耗积分）</h4>
            {so.get("workflow_steps", "")}
            <div class="sign-grid">{signers}</div>
          </div>
        </div>"""

    return f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8">
<title>《{esc(title)}》完整剧本与分镜脚本（{esc(version)}）</title>
<style>
  :root {{
    --paper: #FAF7F2;
    --ink: #1E1C1A;
    --ink-soft: #4F4A45;
    --ink-muted: #7C756D;
    --red: {t['accent']};
    --red-deep: {t['accent_deep']};
    --red-tint: {t['accent_tint']};
    --gold: {t['gold']};
    --gold-tint: {t['gold_tint']};
    --teal: {t['teal']};
    --teal-deep: {t['teal_deep']};
    --teal-tint: {t['teal_tint']};
    --line: #E6DDD0;
  }}
  @page {{
    size: A4 portrait;
    margin: 12.5mm 12mm 13.5mm 12mm;
    @top-left {{ content: "《{esc(title)}》完整剧本与分镜脚本（{esc(version)}）"; font-family: "PingFang SC", sans-serif; font-size: 7pt; color: #8A8178; }}
    @top-right {{ content: "{esc(org)}"; font-family: "PingFang SC", sans-serif; font-size: 7pt; color: #8A8178; }}
    @bottom-left {{ content: "{esc(footer_left)}"; font-family: "PingFang SC", sans-serif; font-size: 7pt; color: #9A9187; }}
    @bottom-right {{ content: counter(page) " / " counter(pages); font-family: "PingFang SC", sans-serif; font-size: 7.4pt; font-weight: 600; color: #6B6259; }}
  }}
  @page :first {{
    margin: 0;
    @top-left {{ content: none; }} @top-right {{ content: none; }}
    @bottom-left {{ content: none; }} @bottom-right {{ content: none; }}
  }}
  * {{ box-sizing: border-box; -webkit-print-color-adjust: exact; print-color-adjust: exact; }}
  body {{ margin: 0; font-family: "PingFang SC", "Hiragino Sans GB", "Microsoft YaHei", sans-serif; color: var(--ink); background: #FFFFFF; font-size: 8.3pt; line-height: 1.5; }}

  .cover {{
    width: 210mm; height: 297mm; background: {t['cover_bg']};
    position: relative; padding: 16.5mm 15.5mm 14.5mm;
    display: flex; flex-direction: column; justify-content: space-between; overflow: hidden;
  }}
  .cover::before {{ content: ""; position: absolute; inset: 7.5mm; border: 1.2pt solid {t['cover_border_outer']}; pointer-events: none; }}
  .cover::after {{ content: ""; position: absolute; inset: 9.5mm; border: 0.5pt solid {t['cover_border_inner']}; pointer-events: none; }}
  .cover-top, .cover-hero, .cover-visual, .cover-brief, .cover-toc {{ position: relative; z-index: 2; }}
  .cover-top {{ display: flex; justify-content: space-between; align-items: center; border-bottom: 1pt solid {t['cover_border_outer']}; padding-bottom: 8pt; }}
  .cover-org {{ font-size: 9.5pt; font-weight: 600; color: {t['cover_org']}; letter-spacing: 1.8px; }}
  .cover-ver {{ font-size: 7.5pt; color: {t['cover_ver_txt']}; background: {t['cover_ver_bg']}; border: 0.6pt solid {t['cover_ver_border']}; padding: 2.3pt 9pt; border-radius: 99px; font-weight: 600; }}
  .cover-hero {{ text-align: center; padding: 10pt 0 4pt; }}
  .cover-kicker {{ font-size: 7.8pt; letter-spacing: 3px; color: {t['cover_kicker']}; font-weight: 600; margin-bottom: 8pt; display: inline-block; }}
  .cover-title {{ font-family: "Songti SC", "STSong", "Noto Serif SC", Georgia, serif; font-size: 32pt; font-weight: 700; color: {t['cover_title']}; letter-spacing: 3px; margin: 0 0 8pt; line-height: 1.15; white-space: nowrap; }}
  .cover-former {{ font-size: 7.8pt; color: {t['cover_muted']}; margin: -3pt 0 7pt; }}
  .cover-sub {{ font-size: 10.2pt; color: {t['cover_sub']}; letter-spacing: 1.1px; margin: 0 0 13pt; }}
  .cover-specs {{ display: inline-flex; gap: 5.5pt; flex-wrap: nowrap; justify-content: center; }}
  .spec-chip {{ background: {t['cover_chip_bg']}; border: 0.7pt solid {t['cover_border_outer']}; border-radius: 4pt; padding: 3pt 7.5pt; font-size: 7.3pt; color: {t['cover_chip_txt']}; white-space: nowrap; }}
  .spec-chip b {{ color: {t['cover_chip_b']}; }}
  .cover-visual {{ background: #FFFFFF; padding: 6pt; border-radius: 8pt; border: 0.8pt solid {t['cover_border_outer']}; }}
  .cover-caption {{ display: flex; justify-content: space-around; font-size: 7.3pt; color: #6B645D; padding: 5pt 6pt 1pt; }}
  .cover-caption b {{ color: #1E1C1A; }}
  .cover-brief {{ background: {t['cover_brief_bg']}; border-left: 3pt solid var(--red); border-radius: 0 6pt 6pt 0; padding: 9pt 13pt; font-size: 8pt; line-height: 1.62; color: {t['cover_brief_txt']}; text-align: justify; }}
  .cover-brief-title {{ font-size: 7.6pt; font-weight: 700; color: {t['cover_org']}; letter-spacing: 1.2px; margin-bottom: 3pt; }}
  .cover-toc {{ display: grid; grid-template-columns: repeat({toc_cols}, 1fr); gap: 6pt; border-top: 0.8pt solid {t['cover_border_outer']}; padding-top: 9pt; }}
  .toc-item {{ background: {t['cover_toc_bg']}; border: 0.5pt solid {t['cover_border_outer']}; border-radius: 4.5pt; padding: 6pt 6.5pt; }}
  .toc-num {{ font-size: 6.7pt; font-weight: 700; color: var(--gold); letter-spacing: 0.7px; }}
  .toc-name {{ font-size: 8.1pt; font-weight: 700; color: {t['cover_toc_name']}; margin: 1.5pt 0 1pt; }}
  .toc-desc {{ font-size: 6.6pt; color: {t['cover_toc_desc']}; line-height: 1.32; }}

  .img-placeholder {{ background: repeating-linear-gradient(135deg, #F3EFE9, #F3EFE9 8px, #ECE6DD 8px, #ECE6DD 16px); border: 0.9pt dashed #BCAE9C; border-radius: 4pt; display: flex; flex-direction: column; align-items: center; justify-content: center; text-align: center; padding: 8pt; color: #6D655B; }}
  .ph-title {{ font-size: 8.2pt; font-weight: 700; color: #4C453D; margin-bottom: 2pt; }}
  .ph-sub {{ font-size: 6.8pt; }}
  .ph-path {{ font-family: "SF Mono", Menlo, monospace; font-size: 6pt; color: #8A8178; margin-top: 3pt; word-break: break-all; }}

  .section-break {{ page-break-before: always; }}
  .sec-header {{ border-bottom: 1.5pt solid var(--red); padding-bottom: 4.5pt; margin-bottom: 8pt; display: flex; justify-content: space-between; align-items: flex-end; }}
  .sec-kicker {{ font-size: 7pt; font-weight: 700; letter-spacing: 2px; color: var(--gold); display: block; margin-bottom: 1.5pt; }}
  .sec-title {{ font-family: "Songti SC", "STSong", serif; font-size: 15.5pt; font-weight: 700; color: var(--red-deep); margin: 0; }}
  .sec-meta {{ font-size: 7pt; color: var(--ink-muted); text-align: right; line-height: 1.38; }}
  .info-banner {{ background: var(--gold-tint); border: 0.6pt solid rgba(182,132,43,0.42); border-radius: 4pt; padding: 4.5pt 8pt; font-size: 7.2pt; color: var(--ink-soft); margin-bottom: 6pt; line-height: 1.46; }}
  .compact-banner {{ padding: 3.5pt 7.5pt; margin-bottom: 4pt; font-size: 6.85pt; }}
  .info-banner strong {{ color: var(--red-deep); }}
  .hi-strip {{ background: #15181E; color: #F3E7CE; border: 0.75pt solid #B6842B; border-left: 3pt solid #A9231B; border-radius: 4pt; padding: 3.5pt 7.5pt; margin-bottom: 4.5pt; font-size: 6.65pt; line-height: 1.4; }}
  .hi-title {{ color: #E7BD68; }}
  .sub-h {{ font-size: 8.8pt; font-weight: 700; color: var(--red-deep); margin: 6pt 0 3.5pt; padding-left: 5pt; border-left: 2.2pt solid var(--gold); }}

  table {{ width: 100%; border-collapse: collapse; margin-bottom: 5pt; }}
  th {{ background: {t['th_bg']}; color: #FFFFFF; font-weight: 600; text-align: left; padding: 3.2pt 4.3pt; border: 0.5pt solid {t['th_bg']}; font-size: 6.9pt; }}
  td {{ padding: 2.8pt 4.3pt; border: 0.5pt solid var(--line); vertical-align: top; font-size: 6.8pt; line-height: 1.36; }}
  tbody tr:nth-child(even) td {{ background: #FBF9F6; }}
  .rev-tbl td {{ padding: 2.1pt 4pt; font-size: 6.55pt; line-height: 1.31; }}
  .compact-tbl td {{ padding: 2pt 3.5pt; font-size: 6.4pt; line-height: 1.29; }}
  .sb-tbl td {{ padding: 3.3pt 4.2pt; font-size: 6.75pt; line-height: 1.36; }}
  .td-strong {{ font-weight: 600; }} .td-muted {{ color: var(--ink-muted); }} .td-center {{ text-align: center; vertical-align: middle; }}
  .td-mood {{ font-size: 6.5pt; color: var(--teal-deep); font-weight: 600; }}
  .c-code {{ font-weight: 700; color: var(--red); white-space: nowrap; text-align: center; }}
  .c-time-sub {{ font-size: 6pt; font-weight: 400; color: var(--ink-muted); }}
  .c-dur {{ white-space: nowrap; text-align: center; font-weight: 600; }}
  .sub-cell {{ font-size: 6.2pt; color: var(--ink-muted); }}
  .teal-txt {{ color: var(--teal-deep); }} .warn-cell {{ color: #7C231D; font-size: 6.4pt; }}

  .st-badge {{ display: inline-block; font-size: 6.1pt; font-weight: 600; padding: 0.9pt 4pt; border-radius: 3pt; line-height: 1.28; white-space: nowrap; }}
  .st-ok {{ background: var(--teal-tint); color: var(--teal-deep); border: 0.45pt solid rgba(15,110,110,0.35); }}
  .st-wait {{ background: var(--red-tint); color: #7B1510; border: 0.45pt solid rgba(169,35,27,0.35); }}
  .st-opt {{ background: #EFECE7; color: #5F5952; border: 0.45pt solid #CFC8BE; }}

  .two-col-asym {{ display: grid; grid-template-columns: 1.22fr 0.94fr; gap: 8pt; margin-top: 4pt; }}
  .pending-box {{ background: var(--red-tint); border: 0.65pt solid rgba(169,35,27,0.32); border-top: 2pt solid var(--red); border-radius: 4.5pt; padding: 5.5pt 7.5pt; }}
  .pending-box h4 {{ margin: 0 0 3.5pt; font-size: 7.7pt; color: #7B1510; }}
  .pending-box ol {{ margin: 0; padding-left: 13pt; font-size: 6.6pt; line-height: 1.44; }}
  .pending-box li {{ margin-bottom: 2.2pt; }}
  .rec-strip {{ background: var(--teal-tint); border: 0.45pt solid rgba(15,110,110,0.35); border-radius: 3pt; padding: 2.6pt 5pt; margin-bottom: 3.5pt; font-size: 6.3pt; color: var(--teal-deep); }}
  .pend-note {{ color: #7C231D; margin-top: 3pt; border-top: 0.45pt dashed rgba(169,35,27,0.3); padding-top: 2.5pt; }}

  .scene-card {{ background: var(--paper); border: 0.6pt solid var(--line); border-radius: 5pt; padding: 5.2pt 9pt; margin-bottom: 5.2pt; break-inside: avoid; }}
  .scene-head {{ display: flex; justify-content: space-between; align-items: center; gap: 6pt; margin-bottom: 2.8pt; border-bottom: 0.5pt dashed #D9CDBE; padding-bottom: 2.2pt; }}
  .scene-head-l, .scene-head-r {{ display: flex; align-items: center; gap: 5pt; }}
  .scene-num {{ background: var(--red); color: #FFFFFF; font-size: 6.7pt; font-weight: 700; padding: 1pt 5pt; border-radius: 2.8pt; white-space: nowrap; }}
  .scene-title {{ margin: 0; font-size: 9pt; font-weight: 700; }}
  .scene-dur-tag {{ font-size: 6.6pt; font-weight: 700; color: var(--gold); white-space: nowrap; }}
  .scene-body p {{ margin: 0 0 2.4pt; font-size: 7.4pt; line-height: 1.46; text-align: justify; }}
  .bubble-tag {{ display: inline-block; background: var(--teal-tint); border: 0.55pt solid rgba(15,110,110,0.38); color: var(--teal-deep); font-size: 6.7pt; font-weight: 600; padding: 0.9pt 6.5pt; border-radius: 99px; margin-bottom: 2.5pt; }}
  .subtitle-pill {{ display: inline-block; background: #FFFFFF; border: 0.55pt solid var(--gold); color: #7D5815; font-size: 6.5pt; font-weight: 600; padding: 0.7pt 5pt; border-radius: 2.5pt; margin-right: 4pt; }}
  .scene-audio {{ font-size: 6.7pt; color: var(--ink-soft); border-top: 0.4pt dotted #DDD2C3; padding-top: 1.8pt; margin-top: 2pt; }}
  .real-audio-box {{ background: var(--teal-tint); border: 0.6pt solid rgba(15,110,110,0.35); border-left: 2.4pt solid var(--teal); border-radius: 3.5pt; padding: 3.8pt 7pt; margin: 2.5pt 0; }}
  .box-kicker {{ font-size: 6.6pt; font-weight: 700; color: var(--teal-deep); margin-bottom: 1.2pt; }}
  .speech-lines {{ font-size: 7.4pt !important; font-weight: 600; color: #0D3535; }}
  .speech-note {{ font-size: 6.35pt; color: #2B5B5B; margin-top: 1.8pt; }}
  .end-mark {{ text-align: center; font-size: 7.1pt; color: var(--ink-muted); letter-spacing: 3px; margin-top: 5pt; }}

  .gallery-block {{ margin-bottom: 5.5pt; }}
  .gallery-label {{ font-size: 7.4pt; font-weight: 700; color: var(--red-deep); margin-bottom: 2pt; display: flex; justify-content: space-between; align-items: center; }}
  .gallery-label span {{ font-weight: 400; color: var(--ink-muted); font-size: 6.45pt; }}
  .gallery-frame {{ border: 0.6pt solid var(--line); border-radius: 4.5pt; padding: 2.5pt; background: #F6F2EC; }}
  .gallery-2col {{ display: grid; grid-template-columns: 1fr 1fr; gap: 6.5pt; margin-bottom: 5.5pt; }}
  .tile-box {{ background: var(--paper); border: 0.6pt solid var(--line); border-radius: 4.5pt; padding: 3.5pt 4.5pt; }}
  .fix-cap {{ font-size: 6.4pt; color: var(--ink-soft); line-height: 1.36; margin-top: 2.5pt; }}
  .lab-3col {{ display: grid; gap: 6pt; margin-bottom: 5pt; }}
  .lab-tile {{ background: var(--paper); border: 0.6pt solid var(--line); border-radius: 4.5pt; padding: 3pt; }}
  .lab-cap {{ font-size: 6.3pt; color: var(--ink-soft); margin-top: 2.4pt; line-height: 1.32; }}
  .lab-cap b {{ color: var(--teal-deep); }}
  .chrom-2x2 {{ display: grid; grid-template-columns: 1fr 1fr; gap: 6pt; margin-bottom: 5pt; }}
  .chrom-tile {{ background: #FFFFFF; border: 0.6pt solid var(--line); border-radius: 4.5pt; padding: 3.5pt; }}
  .chrom-tile.rec {{ border-color: rgba(15,110,110,0.55); background: var(--teal-tint); }}
  .chrom-head {{ display: flex; justify-content: space-between; align-items: center; font-size: 6.7pt; font-weight: 700; margin-bottom: 2.2pt; }}
  .chrom-note {{ font-size: 6.15pt; color: var(--ink-muted); margin-top: 2pt; line-height: 1.3; }}

  .bubble-grid {{ display: grid; gap: 5.5pt; margin: 3.5pt 0 6pt; background: linear-gradient(135deg, #13283D 0%, #1C3E57 100%); padding: 7.5pt 7pt 9.5pt; border-radius: 6pt; }}
  .bm-card {{ position: relative; background: rgba(255,255,255,0.95); border: 1pt solid rgba(72,202,228,0.85); border-radius: 6.5pt; padding: 4.8pt 5.5pt; }}
  .bm-tail {{ position: absolute; bottom: -3.8pt; left: 11pt; width: 6.5pt; height: 6.5pt; background: rgba(255,255,255,0.95); border-right: 1pt solid rgba(72,202,228,0.85); border-bottom: 1pt solid rgba(72,202,228,0.85); transform: rotate(45deg); }}
  .bm-top {{ display: flex; justify-content: space-between; align-items: center; margin-bottom: 2pt; }}
  .bm-dept {{ background: var(--teal); color: #FFFFFF; font-size: 5.7pt; font-weight: 700; padding: 0.6pt 4pt; border-radius: 99px; }}
  .bm-ai-dot {{ font-size: 5pt; color: #6B879A; font-weight: 600; }}
  .bm-name {{ font-size: 9pt; font-weight: 700; color: #12263A; }}
  .bm-role {{ font-size: 6pt; color: var(--ink-muted); margin: 0.6pt 0 2.6pt; }}
  .bm-skill {{ background: #EEF7F6; border-radius: 2.8pt; padding: 1.6pt 3.2pt; font-size: 5.9pt; font-weight: 600; color: var(--teal-deep); }}
  .bm-skill span {{ background: var(--gold); color: #FFFFFF; font-size: 5pt; padding: 0.2pt 2.4pt; border-radius: 2pt; margin-right: 2.4pt; }}

  .music-strip {{ display: grid; gap: 3.5pt; margin: 4pt 0 6pt; }}
  .m-seg {{ border-radius: 4pt; padding: 4.8pt 5pt; }}
  .m-tag {{ font-size: 5.9pt; font-weight: 700; opacity: 0.88; }}
  .m-name {{ font-size: 7.1pt; font-weight: 700; margin: 1.2pt 0; }}
  .m-desc {{ font-size: 5.9pt; line-height: 1.3; opacity: 0.92; }}
  .m-ethereal {{ background: #142B42; color: #E8F4FA; }}
  .m-main {{ background: var(--teal-tint); color: var(--teal-deep); border: 0.5pt solid rgba(15,110,110,0.38); }}
  .m-build {{ background: #F5F1EA; color: var(--ink); border: 0.5pt solid #D6CBB8; }}
  .m-warp {{ background: linear-gradient(135deg, #1E4E68, #A9231B); color: #FFFFFF; }}
  .m-duck {{ background: var(--gold-tint); color: #5D4110; border: 0.5pt solid rgba(182,132,43,0.45); }}
  .m-peak {{ background: #7B1510; color: #FFF8EE; }}
  .m-end {{ background: #EFECE7; color: #554F48; border: 0.5pt solid #D2C9BC; }}

  .two-cards {{ display: grid; grid-template-columns: 1fr 1fr; gap: 7.5pt; margin-bottom: 6pt; break-inside: avoid; }}
  .detail-card {{ background: var(--paper); border: 0.6pt solid var(--line); border-radius: 5pt; padding: 6.5pt 8.5pt; font-size: 7.2pt; line-height: 1.48; }}
  .detail-card h4 {{ margin: 0 0 3.5pt; font-size: 8pt; color: var(--red-deep); border-bottom: 0.45pt dashed #D8CBBB; padding-bottom: 2pt; }}
  .teal-card {{ background: var(--teal-tint); border-color: rgba(15,110,110,0.36); border-left: 2.5pt solid var(--teal); }}
  .teal-card h4 {{ color: var(--teal-deep); }}
  .red-card {{ border-left: 2.5pt solid var(--red); }}
  .dark-card {{ background: linear-gradient(135deg, #14171D 0%, #261316 100%); border-color: #B6842B; color: #F2E9DB; }}
  .dark-card h4 {{ color: #E7BD68; border-bottom-color: rgba(182,132,43,0.4); }}
  .speech-card-body {{ font-size: 7.8pt; font-weight: 600; color: #0D3535; line-height: 1.62; }}
  .relay-ul {{ margin: 2pt 0 5pt; padding-left: 13pt; line-height: 1.62; font-size: 7.4pt; }}
  .endcard-box {{ background: #FFFFFF; border: 0.5pt solid rgba(182,132,43,0.45); border-radius: 3.5pt; padding: 4pt 6.5pt; font-size: 6.9pt; }}
  .egg-grid {{ display: grid; grid-template-columns: 1fr 1fr; gap: 2.5pt 10pt; font-size: 6.7pt; }}

  .pill {{ font-size: 6.2pt; font-weight: 600; padding: 0.8pt 4.8pt; border-radius: 99px; white-space: nowrap; }}
  .pill-red {{ background: var(--red-tint); color: var(--red); border: 0.45pt solid rgba(169,35,27,0.32); }}
  .pill-teal {{ background: var(--teal-tint); color: var(--teal-deep); border: 0.45pt solid rgba(15,110,110,0.34); }}
  .pill-gray {{ background: #EFECE7; color: #5E5851; border: 0.45pt solid #D4CEC5; }}

  .shot-card {{ background: #FFFFFF; border: 0.7pt solid #DDD2C3; border-top: 2.2pt solid var(--red); border-radius: 4.8pt; padding: 6.5pt 8.8pt; margin-bottom: 7.5pt; break-inside: avoid; }}
  .shot-card-teal {{ border-top-color: var(--teal); }}
  .shot-card-opt {{ border-top-color: #8E877F; background: #FCFBFA; }}
  .shot-head {{ display: flex; justify-content: space-between; align-items: center; margin-bottom: 4.2pt; padding-bottom: 3pt; border-bottom: 0.55pt solid var(--line); }}
  .shot-head-left {{ display: flex; align-items: center; gap: 5pt; }}
  .shot-code {{ background: var(--red-deep); color: #FFFFFF; font-size: 7.6pt; font-weight: 700; padding: 1.1pt 5.5pt; border-radius: 2.6pt; }}
  .shot-card-teal .shot-code {{ background: var(--teal); }}
  .shot-name {{ margin: 0; font-size: 9.2pt; font-weight: 700; }}
  .shot-dur {{ font-size: 7pt; font-weight: 700; color: var(--red); background: var(--gold-tint); border: 0.45pt solid rgba(182,132,43,0.45); padding: 0.9pt 5.8pt; border-radius: 99px; white-space: nowrap; }}
  .shot-grid {{ display: grid; grid-template-columns: 0.98fr 1.15fr; gap: 6pt; margin-bottom: 4pt; }}
  .shot-col {{ background: var(--paper); border: 0.45pt solid var(--line); border-radius: 3.5pt; padding: 4pt 6pt; }}
  .mini-label {{ font-size: 6.45pt; font-weight: 700; color: var(--gold); margin-bottom: 1.4pt; }}
  .dialogue-red .mini-label {{ color: var(--red); }} .dialogue-teal .mini-label {{ color: var(--teal-deep); }}
  .mini-text {{ font-size: 6.95pt; line-height: 1.43; text-align: justify; }}
  .mini-sep {{ height: 0.4pt; background: #E2D9CB; margin: 2.5pt 0; }}
  .shot-block {{ border-radius: 3.5pt; padding: 4pt 6.2pt; margin-bottom: 3.8pt; }}
  .timeline-block {{ background: #FBF9F5; border: 0.45pt solid var(--line); border-left: 2pt solid var(--gold); }}
  .dialogue-red {{ background: var(--red-tint); border: 0.45pt solid rgba(169,35,27,0.24); border-left: 2pt solid var(--red); }}
  .dialogue-teal {{ background: var(--teal-tint); border: 0.45pt solid rgba(15,110,110,0.28); border-left: 2pt solid var(--teal); }}
  .shot-sound {{ font-size: 6.85pt; color: var(--ink-soft); line-height: 1.4; }}
  .shot-constraint-inline {{ margin-top: 3.2pt; padding-top: 2.8pt; border-top: 0.45pt dashed #C7D4D3; font-size: 6.7pt; color: #1E4A4A; line-height: 1.4; }}
  code {{ font-family: "SF Mono", Menlo, monospace; font-size: 6.25pt; background: rgba(0,0,0,0.055); padding: 0.2pt 2.2pt; border-radius: 2pt; }}

  .common-footer-box {{ background: var(--paper); border: 0.7pt solid rgba(182,132,43,0.48); border-radius: 4.8pt; padding: 5.5pt 8.8pt; font-size: 7pt; line-height: 1.45; color: var(--ink-soft); margin-bottom: 6pt; }}
  .common-footer-box h4 {{ margin: 0 0 2.8pt; font-size: 7.9pt; color: var(--red-deep); }}
  .template-pre {{ background: #FFFFFF; border: 0.5pt solid var(--line); border-radius: 3.5pt; padding: 5pt 7pt; font-size: 6.65pt; line-height: 1.4; color: var(--ink); white-space: pre-wrap; }}
  .small-note {{ font-size: 6.45pt; color: var(--ink-muted); line-height: 1.36; }}
  .sign-grid {{ display: grid; grid-template-columns: repeat(3, 1fr); gap: 7pt; margin-top: 6pt; }}
  .sign-box {{ background: #FFFFFF; border: 0.6pt solid var(--line); border-radius: 4pt; padding: 5.5pt 8pt; font-size: 6.8pt; color: var(--ink-muted); }}
  .sign-box b {{ color: var(--ink); font-size: 7.2pt; display: block; margin-bottom: 12pt; }}
  .sign-line {{ border-top: 0.5pt solid #CFC6B9; padding-top: 2.8pt; display: flex; justify-content: space-between; font-size: 6.2pt; }}
{CLIENT_QA_CSS}
</style>
</head>
<body>
  <div class="cover">
    <div class="cover-top">
      <div class="cover-org">{esc(org)}</div>
      <div class="cover-ver">{esc(meta.get("version_badge", version))}</div>
    </div>
    <div class="cover-hero">
      <div class="cover-kicker">{esc(meta.get("kicker", ""))}</div>
      <h1 class="cover-title">{esc(title)}</h1>
      {former_html}
      <p class="cover-sub">{esc(meta.get("subtitle", ""))}</p>
      <div class="cover-specs">{specs_html}</div>
    </div>
    <div class="cover-visual">
      {hero_img}
      <div class="cover-caption">{hero_caps}</div>
    </div>
    <div class="cover-brief">
      <div class="cover-brief-title">{esc(meta.get("brief_title", "创意简介"))}</div>
      {meta.get("brief", "")}
    </div>
    <div class="cover-toc">{toc_html}</div>
  </div>
  {p0_html}
  {p1_html}
  {"".join(sp_pages_html)}
  {"".join(gp_pages_html)}
  {p4_html}
  {"".join(shot_pages_html)}
  {signoff_html}
</body>
</html>
"""


def run_sanity_checks(checks: Dict[str, Any], html_text: str) -> List[str]:
    errors: List[str] = []
    # Strip data URIs so regex runs only against real visible/structural text
    plain = re.sub(r'data:image/[^"]+', "", html_text)
    for needle in checks.get("must_contain", []):
        if needle and needle not in plain:
            errors.append(f"缺少必含文本：{needle!r}")
    for pattern in checks.get("must_not_match", []):
        if pattern:
            m = re.search(pattern, plain)
            if m:
                errors.append(f"命中禁止残留规则 /{pattern}/ -> {m.group(0)!r}")
    return errors


SWIFT_CONTACT_SHEET = r"""
import Cocoa
import PDFKit

let pdfPath = CommandLine.arguments[1]
let outPath = CommandLine.arguments[2]
let cols = max(1, Int(CommandLine.arguments[3]) ?? 4)
guard let doc = PDFDocument(url: URL(fileURLWithPath: pdfPath)) else {
    fputs("Failed to load PDF: \(pdfPath)\n", stderr)
    exit(1)
}
let count = doc.pageCount
print("PDF_PAGE_COUNT=\(count)")
let rows = max(1, Int(ceil(Double(count) / Double(cols))))
let thumbW: CGFloat = 440
let thumbH: CGFloat = 622
let pad: CGFloat = 16
let labelH: CGFloat = 22
let canvasW = CGFloat(cols) * (thumbW + pad) + pad
let canvasH = CGFloat(rows) * (thumbH + labelH + pad) + pad

let image = NSImage(size: NSSize(width: canvasW, height: canvasH))
image.lockFocus()
NSColor(calibratedWhite: 0.90, alpha: 1.0).setFill()
NSRect(x: 0, y: 0, width: canvasW, height: canvasH).fill()
let attrs: [NSAttributedString.Key: Any] = [
    .font: NSFont.boldSystemFont(ofSize: 14),
    .foregroundColor: NSColor(calibratedWhite: 0.18, alpha: 1.0),
]
for i in 0..<count {
    guard let page = doc.page(at: i) else { continue }
    let r = i / cols
    let c = i % cols
    let x = pad + CGFloat(c) * (thumbW + pad)
    let yTop = canvasH - pad - CGFloat(r) * (thumbH + labelH + pad)
    let y = yTop - labelH - thumbH
    ("P\(i + 1)" as NSString).draw(at: NSPoint(x: x + 2, y: yTop - labelH + 3), withAttributes: attrs)
    let rect = NSRect(x: x, y: y, width: thumbW, height: thumbH)
    NSColor.white.setFill()
    rect.fill()
    let thumb = page.thumbnail(of: NSSize(width: thumbW * 1.35, height: thumbH * 1.35), for: .mediaBox)
    thumb.draw(in: rect, from: .zero, operation: .sourceOver, fraction: 1.0)
    NSColor(calibratedWhite: 0.65, alpha: 1.0).setStroke()
    let border = NSBezierPath(rect: rect)
    border.lineWidth = 1.0
    border.stroke()
}
image.unlockFocus()
guard let tiff = image.tiffRepresentation,
      let rep = NSBitmapImageRep(data: tiff),
      let jpg = rep.representation(using: .jpeg, properties: [.compressionFactor: 0.84]) else {
    fputs("Failed to encode JPEG\n", stderr)
    exit(1)
}
try jpg.write(to: URL(fileURLWithPath: outPath))
"""


def make_contact_sheet(pdf_path: Path, out_jpg: Path, cols: int = 4) -> None:
    swift = shutil.which("swift")
    if not swift:
        raise RuntimeError("当前环境未找到 swift，无法使用 macOS PDFKit 渲染缩略总览图。")
    out_jpg.parent.mkdir(parents=True, exist_ok=True)
    proc = subprocess.run(
        [swift, "-", str(pdf_path), str(out_jpg), str(cols)],
        input=SWIFT_CONTACT_SHEET,
        text=True,
        capture_output=True,
    )
    if proc.returncode != 0:
        raise RuntimeError(f"缩略图渲染失败：{proc.stderr.strip()}")
    if proc.stdout.strip():
        print(proc.stdout.strip())
    print(f"[OK] 缩略验收图：{out_jpg} ({out_jpg.stat().st_size:,} bytes)")


def export_pdf(html_path: Path, pdf_path: Path, chrome_path: Optional[str]) -> None:
    chrome = find_chrome(chrome_path)
    if not chrome:
        raise RuntimeError("未检测到 Chrome/Chromium/Edge，请安装或通过 --chrome 指定可执行路径。")
    pdf_path.parent.mkdir(parents=True, exist_ok=True)
    proc = subprocess.run(
        [
            chrome,
            "--headless=new",
            "--disable-gpu",
            "--no-pdf-header-footer",
            "--run-all-compositor-stages-before-draw",
            f"--print-to-pdf={pdf_path}",
            html_path.resolve().as_uri(),
        ],
        capture_output=True,
        text=True,
    )
    if proc.returncode != 0 or not pdf_path.is_file():
        raise RuntimeError(f"Chrome 导出 PDF 失败：{proc.stderr.strip()}")
    size = pdf_path.stat().st_size
    warn = " [WARN: 超过 10 MB，建议调低 --jpeg-quality 或图片 max_w 便于附件传输]" if size > 10 * 1024 * 1024 else ""
    print(f"[OK] A4 PDF：{pdf_path} ({size:,} bytes){warn}")


def main() -> int:
    parser = argparse.ArgumentParser(description="cs-aigc-video 通用 A4 审校与制作手册 PDF 生成器（支持 general / biography / leadgen / gala）")
    sub = parser.add_subparsers(dest="cmd", required=True)

    director = sub.add_parser("director", help="从项目生成客户册、导演手册、逐轮修改单")
    director.add_argument("project", type=Path)
    director.add_argument("--out", type=Path, required=True)
    director.add_argument("--draft", action="store_true")
    director.add_argument("--chrome")
    director.add_argument("--contact-sheets", action="store_true")
    director.add_argument("--theme", choices=sorted(THEMES), default="editorial-warm")

    p_init = sub.add_parser("init", help="生成通用手册 JSON 模板（内置 MAGI-2 S0-S5 动态时长闭合示例）")
    p_init.add_argument("--pack", choices=["general", "biography", "leadgen", "gala"], default="general", help="题材包类型（默认 general）")
    p_init.add_argument("--title", default="未命名定制视频项目", help="影片主标题")
    p_init.add_argument("--org", default="客户或项目方", help="客户 / 组织名称")
    p_init.add_argument("--theme", choices=sorted(THEMES.keys()), default="editorial-warm")
    p_init.add_argument("--version", default="v1.0")
    p_init.add_argument("--target-duration", type=int, default=60, help="全片目标总时长（秒，默认 60；各分镜节点整数秒总和严格闭合等于该值）")
    p_init.add_argument("--out", required=True, help="输出 JSON 路径")

    p_build = sub.add_parser("build", help="根据 JSON 校验并生成 MD / HTML / PDF / 缩略验收图")
    p_build.add_argument("input_json", help="手册配置 JSON 文件")
    p_build.add_argument("--out-pdf", help="输出 PDF 路径（不传且未设 --skip-pdf 时与 JSON 同目录）")
    p_build.add_argument("--out-html", help="输出离线 HTML 路径")
    p_build.add_argument("--out-md", help="输出可复制 Markdown 路径")
    p_build.add_argument("--contact-sheet", help="输出全页缩略验收图 JPEG 路径（macOS）")
    p_build.add_argument("--cols", type=int, default=4, help="缩略图每行列数（默认 4）")
    p_build.add_argument("--jpeg-quality", type=int, default=83, help="内联图片 JPEG 压缩质量（默认 83）")
    p_build.add_argument("--chrome", help="手动指定 Chrome/Chromium 路径")
    p_build.add_argument("--skip-pdf", action="store_true", help="仅校验并生成 HTML/MD，不调用 Chrome")
    p_build.add_argument("--speech-ledger", help="独立原稿台词清单 JSON；导出前核对全文覆盖与说话者时码")
    p_build.add_argument("--rules", help="本机私有业务规则 JSON（默认 $CS_AIGC_BUSINESS_RULES / $CS_NH_BUSINESS_RULES 或 ~/.config/cs-aigc-video/business-rules.json（兼容 ~/.config/cs-nh-skill/business-rules.json）；传 none 表示不读取）")

    p_cs = sub.add_parser("contact-sheet", help="对任意 PDF 渲染整本缩略总览图")
    p_cs.add_argument("pdf", help="输入 PDF 路径")
    p_cs.add_argument("--out", required=True, help="输出 JPEG 路径")
    p_cs.add_argument("--cols", type=int, default=4)

    args = parser.parse_args()

    if args.cmd == "director":
        from director_book import publish
        try:
            publish(args.project.resolve(), args.out.resolve(), args.draft,
                    THEMES[args.theme], export_pdf, args.chrome,
                    make_contact_sheet if args.contact_sheets else None)
        except (ValueError, KeyError, TypeError, OSError, RuntimeError) as exc:
            parser.error(str(exc))
        return 0

    if args.cmd == "init":
        if args.target_duration <= 0:
            print("[ERROR] --target-duration 必须为正整数秒。", file=sys.stderr)
            return 2
        out = Path(args.out).expanduser()
        out.parent.mkdir(parents=True, exist_ok=True)
        payload = make_sample_data(
            args.title,
            args.org,
            args.theme,
            args.version,
            target_duration_sec=args.target_duration,
            pack=args.pack,
        )
        payload.setdefault("meta", {})["pack"] = args.pack
        out.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"[OK] 已生成模板 JSON：{out}（pack={args.pack}，目标总片长={args.target_duration}s）")
        return 0

    if args.cmd == "contact-sheet":
        make_contact_sheet(Path(args.pdf).expanduser().resolve(), Path(args.out).expanduser(), cols=args.cols)
        return 0

    in_path = Path(args.input_json).expanduser().resolve()
    data = json.loads(in_path.read_text(encoding="utf-8"))
    dur_errors = validate_bible_durations(data)
    if dur_errors:
        print("[FAIL] 视频节点动态时长与闭合校验未通过：", file=sys.stderr)
        for err in dur_errors:
            print(f"  - {err}", file=sys.stderr)
        return 1
    qa = data.get("client_qa")
    qa_errors = validate_client_qa(qa)
    if qa_errors:
        print("[FAIL] 客户疑问与需求确认页校验未通过：", file=sys.stderr)
        for err in qa_errors:
            print(f"  - {err}", file=sys.stderr)
        return 1
    rules: List[Dict[str, Any]] = []
    if qa:
        biz, biz_path = load_rules(args.rules)
        rules, warns = resolve_rules(qa, biz)
        if biz_path and qa.get("use_business_rules") and not qa.get("rules"):
            print(f"[OK] 已载入本机业务规则：{biz_path}")
        for w in warns:
            print(f"[WARN] {w}", file=sys.stderr)
        n_open = sum(1 for q in qa.get("questions", []) if q.get("status", "待回答") != "已确认")
        print(f"[OK] 客户疑问页：问题 {len(qa.get('questions', []))} 项（未确认 {n_open}），答疑 {len(qa.get('faq', []))} 条，规则卡 {len(rules)} 张。")
    md_text = render_markdown(data, rules)
    try:
        ledger = json.loads(Path(args.speech_ledger).read_text(encoding="utf-8")) if args.speech_ledger else data.get("speech_ledger")
        if args.speech_ledger and not isinstance(ledger, dict):
            raise ValueError("台词清单须为 JSON 对象")
    except (OSError, ValueError) as exc:
        print(f"[ERROR] 台词清单无法读取：{exc}", file=sys.stderr)
        return 2
    sop_errors, sop_warnings, sop_summary = validate_markdown(md_text, speech_ledger=ledger)
    if sop_errors:
        print("[FAIL] 导出前台词与节点 SOP 校验未通过：", file=sys.stderr)
        for err in sop_errors:
            print(f"  - {err}", file=sys.stderr)
        return 1
    for warning in sop_warnings:
        print(f"[WARN] {warning}", file=sys.stderr)
    print(f"[OK] 节点 SOP 校验通过；原稿台词覆盖={sop_summary['speech_coverage']}（未提供清单时不能确认全文覆盖）。")
    html_text = render_html(data, in_path.parent, quality=args.jpeg_quality, rules=rules)

    errors = run_sanity_checks(data.get("sanity_checks", {}), html_text)
    if errors:
        print("[FAIL] 内容防漏改自检未通过：", file=sys.stderr)
        for err in errors:
            print(f"  - {err}", file=sys.stderr)
        return 1
    print("[OK] 内容正负正则自检通过。")

    if args.out_md:
        md_path = Path(args.out_md).expanduser()
        md_path.parent.mkdir(parents=True, exist_ok=True)
        md_path.write_text(md_text, encoding="utf-8")
        print(f"[OK] Markdown：{md_path} ({md_path.stat().st_size:,} bytes)")

    tmp_ctx = None
    if args.out_html:
        html_path = Path(args.out_html).expanduser()
        html_path.parent.mkdir(parents=True, exist_ok=True)
    else:
        tmp_ctx = tempfile.TemporaryDirectory()
        html_path = Path(tmp_ctx.name) / "bible.html"
    try:
        html_path.write_text(html_text, encoding="utf-8")
        if args.out_html:
            print(f"[OK] 离线 HTML：{html_path} ({html_path.stat().st_size:,} bytes)")
        if not args.skip_pdf:
            pdf_path = Path(args.out_pdf).expanduser() if args.out_pdf else in_path.with_suffix(".pdf")
            export_pdf(html_path, pdf_path, args.chrome)
            if args.contact_sheet:
                make_contact_sheet(pdf_path, Path(args.contact_sheet).expanduser(), cols=args.cols)
    finally:
        if tmp_ctx is not None:
            tmp_ctx.cleanup()
    return 0


if __name__ == "__main__":
    sys.exit(main())
