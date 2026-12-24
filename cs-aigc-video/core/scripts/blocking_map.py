#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""场景俯瞰圆形动线启动图（Top-down Blocking Map）与移动连环格裁切工具。

零外部 API 依赖，仅在本地执行确定性矢量渲染与裁切，不消耗任何生图/生视频积分。

子命令：
  init        生成一份标准俯瞰圆形启动图配置 JSON（归一化 0~1 坐标，横竖屏通用）
  render      根据配置 JSON 渲染可编辑 SVG，并调用本机 Chrome 导出高清 PNG：
              - review 模式（默认，嵌进 PDF 审稿）：含顶栏标题、底栏图例、点位中文说明
              - video  模式（进全能参考画布）：去顶底栏与汉字小注，仅留纯色圆/虚线圆、
                简洁字母编号、动线箭头与轻淡机位视锥，降低视频模型文字/图标污染风险
  split-grid  将已审通过的 1x3 / 2x2 同场景移动连环图精准裁切去缝为无边框单张 PNG
"""

from __future__ import annotations

import argparse
import base64
import html
import json
import math
import mimetypes
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

try:
    from PIL import Image  # type: ignore
except ImportError:
    Image = None

CHROME_CANDIDATES = [
    "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
    "/Applications/Chromium.app/Contents/MacOS/Chromium",
    "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
]

DEFAULT_PALETTE = [
    "#E5A93B",  # 金色（如老板/主角）
    "#3B82F6",  # 蓝（如研发/角色2）
    "#EF4444",  # 红（如市场/角色3）
    "#10B981",  # 绿（如运营/角色4）
    "#A855F7",  # 紫（如设计/角色5）
    "#EC4899",  # 粉（如财务/角色6）
]

ZONE_STYLES: Dict[str, Tuple[str, str, str]] = {
    # kind -> (fill, stroke, text_color)
    "furniture": ("#2B3240", "#4A5568", "#CBD5E1"),
    "aisle": ("#1F2937", "#374151", "#9CA3AF"),
    "stage": ("#3B262B", "#C99B3B", "#F5D999"),
    "carpet": ("#6B1D1A", "#C99B3B", "#FDE8C8"),
    "door": ("#42331E", "#E5A93B", "#FDE68A"),
    "window": ("#1E3A4C", "#38BDF8", "#BAE6FD"),
    "prop": ("#2D3A3A", "#2DD4BF", "#CCFBF1"),
}


def find_chrome(explicit: Optional[str] = None) -> Optional[str]:
    if explicit and Path(explicit).is_file():
        return explicit
    for cand in CHROME_CANDIDATES:
        if Path(cand).is_file():
            return cand
    for name in ("google-chrome", "chromium", "chromium-browser"):
        found = shutil.which(name)
        if found:
            return found
    return None


def make_sample_config(
    map_id: str = "D01",
    scene_id: str = "s01_office",
    title: str = "办公室场景俯瞰圆形动线启动图",
    aspect: str = "16:9",
) -> Dict[str, Any]:
    return {
        "id": map_id,
        "scene_id": scene_id,
        "title": title,
        "subtitle": "90° 正俯瞰空间调度参考 · 实心圆=起点 · 虚线圆=途经/落点",
        "aspect": aspect,
        "base_image": "",
        "base_dim": 0.24,
        "zones": [
            {"label": "老板办公桌", "x": 0.06, "y": 0.12, "w": 0.22, "h": 0.26, "kind": "furniture", "label_pos": "top"},
            {"label": "核心工位群", "x": 0.06, "y": 0.48, "w": 0.25, "h": 0.38, "kind": "furniture", "label_pos": "top"},
            {"label": "中央过道 / 时空门区", "x": 0.36, "y": 0.10, "w": 0.29, "h": 0.80, "kind": "aisle", "label_pos": "top"},
            {"label": "盛典大门", "x": 0.72, "y": 0.04, "w": 0.14, "h": 0.08, "kind": "door", "label_pos": "center"},
            {"label": "展示与茶歇台", "x": 0.70, "y": 0.56, "w": 0.15, "h": 0.32, "kind": "furniture", "label_pos": "center"},
            {"label": "落地窗 · 夕照主光", "x": 0.90, "y": 0.12, "w": 0.055, "h": 0.76, "kind": "window", "label_pos": "vertical"},
        ],
        "actors": [
            {
                "id": "C1",
                "name": "老板",
                "color": "#E5A93B",
                "points": [
                    {"tag": "A", "x": 0.21, "y": 0.30, "role": "start", "note": "工位起身", "note_pos": "bottom"},
                    {"tag": "B", "x": 0.49, "y": 0.39, "role": "via", "note": "中央集结", "note_pos": "top"},
                    {"tag": "C", "x": 0.81, "y": 0.21, "role": "end", "note": "推门入场", "note_pos": "bottom"},
                ],
            },
            {
                "id": "C2",
                "name": "骨干代表",
                "color": "#38BDF8",
                "points": [
                    {"tag": "A", "x": 0.22, "y": 0.70, "role": "start", "note": "工位离席", "note_pos": "bottom"},
                    {"tag": "B", "x": 0.48, "y": 0.60, "role": "via", "note": "汇合同行", "note_pos": "bottom"},
                    {"tag": "C", "x": 0.72, "y": 0.31, "role": "end", "note": "紧随入场", "note_pos": "bottom"},
                ],
            },
        ],
        "cameras": [
            {"tag": "Cam A", "x": 0.35, "y": 0.78, "aim_x": 0.22, "aim_y": 0.44, "fov": 44, "range": 0.22},
            {"tag": "Cam B", "x": 0.62, "y": 0.74, "aim_x": 0.50, "aim_y": 0.46, "fov": 48, "range": 0.23},
            {"tag": "Cam C", "x": 0.62, "y": 0.21, "aim_x": 0.79, "aim_y": 0.23, "fov": 46, "range": 0.20, "label_pos": "top"},
        ],
        "camera_tracks": [["Cam A", "Cam B", "Cam C"]],
    }


SUPPORTED_ASPECTS: Dict[str, Tuple[int, int]] = {
    "16:9": (1600, 900),
    "9:16": (900, 1600),
    "21:9": (1680, 720),
    "4:3": (1440, 1080),
    "3:4": (1080, 1440),
    "1:1": (1200, 1200),
}


def validate_config(cfg: Dict[str, Any]) -> List[str]:
    errors: List[str] = []
    if cfg.get("aspect", "16:9") not in SUPPORTED_ASPECTS:
        errors.append(f"aspect 必须为 {' / '.join(SUPPORTED_ASPECTS.keys())} 之一，当前为 {cfg.get('aspect')!r}")
    actors = cfg.get("actors", [])
    if not actors:
        errors.append("actors 不能为空，至少需要 1 个角色及其点位。")
    for idx, actor in enumerate(actors, 1):
        aid = actor.get("id") or f"actor#{idx}"
        pts = actor.get("points", [])
        if not pts:
            errors.append(f"角色 {aid} 缺少 points 点位列表。")
            continue
        seen_tags = set()
        for p_idx, pt in enumerate(pts, 1):
            x, y = pt.get("x"), pt.get("y")
            if not isinstance(x, (int, float)) or not isinstance(y, (int, float)) or not (0.0 <= x <= 1.0 and 0.0 <= y <= 1.0):
                errors.append(f"角色 {aid} 第 {p_idx} 个点位坐标必须位于 0.0~1.0 之间，当前为 ({x}, {y})。")
            tag = str(pt.get("tag", "")).strip()
            if tag:
                if tag in seen_tags:
                    errors.append(f"角色 {aid} 点位编号重复：{tag}")
                seen_tags.add(tag)
    cam_tags = set()
    for c_idx, cam in enumerate(cfg.get("cameras", []), 1):
        ctag = str(cam.get("tag", f"Cam{c_idx}"))
        cam_tags.add(ctag)
        for key in ("x", "y", "aim_x", "aim_y"):
            val = cam.get(key)
            if not isinstance(val, (int, float)) or not (0.0 <= val <= 1.0):
                errors.append(f"机位 {ctag} 的 {key} 必须位于 0.0~1.0，当前为 {val!r}。")
    for track in cfg.get("camera_tracks", []):
        for name in track:
            if name not in cam_tags:
                errors.append(f"camera_tracks 引用了未声明机位：{name!r}")
    return errors


def _esc(val: Any) -> str:
    return html.escape(str(val if val is not None else ""), quote=True)


def _encode_base_image(path_str: str, base_dir: Path) -> Optional[str]:
    if not path_str:
        return None
    p = Path(path_str).expanduser()
    if not p.is_absolute():
        p = (base_dir / p).resolve()
    if not p.is_file():
        raise FileNotFoundError(f"找不到俯瞰底图文件：{p}")
    mime = mimetypes.guess_type(str(p))[0] or "image/png"
    b64 = base64.b64encode(p.read_bytes()).decode("ascii")
    return f"data:{mime};base64,{b64}"


def _quadratic_curve(p0: Tuple[float, float], p1: Tuple[float, float], bend: float = 0.06) -> Tuple[str, Tuple[float, float]]:
    """生成带轻微自然弧度的二次贝塞尔曲线路径，返回 (d_path, tangent_from_end)。"""
    x0, y0 = p0
    x1, y1 = p1
    dx, dy = x1 - x0, y1 - y0
    dist = math.hypot(dx, dy)
    if dist < 1e-3:
        return f"M {x0:.1f} {y0:.1f} L {x1:.1f} {y1:.1f}", (1.0, 0.0)
    mx, my = (x0 + x1) / 2.0, (y0 + y1) / 2.0
    nx, ny = -dy / dist, dx / dist
    cx, cy = mx + nx * dist * bend, my + ny * dist * bend
    return f"M {x0:.1f} {y0:.1f} Q {cx:.1f} {cy:.1f} {x1:.1f} {y1:.1f}", (x1 - cx, y1 - cy)


def _trim_segment(p0: Tuple[float, float], p1: Tuple[float, float], r0: float, r1: float) -> Tuple[Tuple[float, float], Tuple[float, float]]:
    dx, dy = p1[0] - p0[0], p1[1] - p0[1]
    dist = math.hypot(dx, dy)
    if dist <= r0 + r1 + 6:
        return p0, p1
    ux, uy = dx / dist, dy / dist
    return (p0[0] + ux * r0, p0[1] + uy * r0), (p1[0] - ux * r1, p1[1] - uy * r1)


def _camera_cone_path(cx: float, cy: float, ax: float, ay: float, fov_deg: float, length: float) -> Tuple[str, float]:
    angle = math.atan2(ay - cy, ax - cx)
    half = math.radians(fov_deg / 2.0)
    x1 = cx + math.cos(angle - half) * length
    y1 = cy + math.sin(angle - half) * length
    x2 = cx + math.cos(angle + half) * length
    y2 = cy + math.sin(angle + half) * length
    d = f"M {cx:.1f} {cy:.1f} L {x1:.1f} {y1:.1f} A {length:.1f} {length:.1f} 0 0 1 {x2:.1f} {y2:.1f} Z"
    return d, math.degrees(angle)


def render_svg(cfg: Dict[str, Any], base_dir: Path, mode: str = "review") -> Tuple[str, int, int]:
    """渲染俯瞰圆形动线启动图 SVG。

    mode:
      - "review": 带顶栏标题、底栏图例和中文说明（审校 PDF / 团队确认用）
      - "video":  去顶底栏与中文小注，仅保留俯瞰底图 + 彩色实心/虚线圆 + 简洁代号 + 箭头（喂全能参考用）
    """
    aspect = cfg.get("aspect", "16:9")
    w, h = SUPPORTED_ASPECTS.get(aspect, (1600, 900))

    is_review = mode == "review"
    top_h = 74 if is_review else 0
    bot_h = 76 if is_review else 0
    stage_x, stage_y = 0, top_h
    stage_w, stage_h = w, h - top_h - bot_h

    def sx(nx: float) -> float:
        return stage_x + nx * stage_w

    def sy(ny: float) -> float:
        return stage_y + ny * stage_h

    base_uri = _encode_base_image(cfg.get("base_image", ""), base_dir)
    base_dim = float(cfg.get("base_dim", 0.24))
    min_dim = min(stage_w, stage_h)

    defs: List[str] = [
        '<filter id="shadow" x="-30%" y="-30%" width="160%" height="160%">'
        '<feDropShadow dx="0" dy="4" stdDeviation="5" flood-color="#000000" flood-opacity="0.48"/></filter>',
        '<linearGradient id="camCone" x1="0%" y1="0%" x2="100%" y2="0%">'
        '<stop offset="0%" stop-color="#38BDF8" stop-opacity="0.30"/>'
        '<stop offset="100%" stop-color="#38BDF8" stop-opacity="0.02"/></linearGradient>',
    ]
    # 每位角色对应一套箭头 marker
    actors = cfg.get("actors", [])
    actor_colors: List[str] = []
    for idx, actor in enumerate(actors):
        color = actor.get("color") or DEFAULT_PALETTE[idx % len(DEFAULT_PALETTE)]
        actor_colors.append(color)
        defs.append(
            f'<marker id="arrow-{idx}" viewBox="0 0 12 12" refX="9" refY="6" '
            f'markerWidth="10" markerHeight="10" orient="auto-start-reverse">'
            f'<path d="M 1 1.5 L 10.5 6 L 1 10.5 L 3.4 6 Z" fill="{_esc(color)}"/></marker>'
        )
    defs.append(
        '<marker id="cam-arrow" viewBox="0 0 12 12" refX="9" refY="6" '
        'markerWidth="8" markerHeight="8" orient="auto">'
        '<path d="M 1 2 L 10 6 L 1 10 Z" fill="#7DD3FC"/></marker>'
    )

    body: List[str] = []
    # 背景
    body.append(f'<rect x="0" y="0" width="{w}" height="{h}" fill="#12161F"/>')

    # 主舞台裁切区
    body.append(f'<clipPath id="stageClip"><rect x="{stage_x}" y="{stage_y}" width="{stage_w}" height="{stage_h}"/></clipPath>')
    body.append('<g clip-path="url(#stageClip)">')

    if base_uri:
        body.append(
            f'<image href="{base_uri}" x="{stage_x}" y="{stage_y}" width="{stage_w}" height="{stage_h}" '
            f'preserveAspectRatio="xMidYMid slice"/>'
        )
        if base_dim > 0:
            body.append(f'<rect x="{stage_x}" y="{stage_y}" width="{stage_w}" height="{stage_h}" fill="#0B0F17" fill-opacity="{base_dim:.2f}"/>')
    else:
        # 建筑白模网格俯瞰底图
        body.append(f'<rect x="{stage_x}" y="{stage_y}" width="{stage_w}" height="{stage_h}" fill="#171C26"/>')
        step = 48
        for gx in range(stage_x, stage_x + stage_w + 1, step):
            body.append(f'<line x1="{gx}" y1="{stage_y}" x2="{gx}" y2="{stage_y + stage_h}" stroke="#232A38" stroke-width="1"/>')
        for gy in range(stage_y, stage_y + stage_h + 1, step):
            body.append(f'<line x1="{stage_x}" y1="{gy}" x2="{stage_x + stage_w}" y2="{gy}" stroke="#232A38" stroke-width="1"/>')
        # 外墙框
        pad = 22
        body.append(
            f'<rect x="{stage_x + pad}" y="{stage_y + pad}" width="{stage_w - 2*pad}" height="{stage_h - 2*pad}" '
            f'rx="10" fill="none" stroke="#475569" stroke-width="3" stroke-dasharray="10 6"/>'
        )
        for z in cfg.get("zones", []):
            fill, stroke, tcol = ZONE_STYLES.get(z.get("kind", "furniture"), ZONE_STYLES["furniture"])
            zx, zy = sx(z["x"]), sy(z["y"])
            zw, zh = z["w"] * stage_w, z["h"] * stage_h
            body.append(
                f'<rect x="{zx:.1f}" y="{zy:.1f}" width="{zw:.1f}" height="{zh:.1f}" rx="8" '
                f'fill="{fill}" stroke="{stroke}" stroke-width="2" fill-opacity="0.92"/>'
            )
            if is_review and z.get("label"):
                lpos = z.get("label_pos") or ("vertical" if zw < zh * 0.4 else "top")
                if lpos == "vertical":
                    tx_z, ty_z = zx + zw / 2, zy + zh / 2
                    body.append(
                        f'<text x="{tx_z:.1f}" y="{ty_z:.1f}" text-anchor="middle" dominant-baseline="middle" '
                        f'transform="rotate(90 {tx_z:.1f} {ty_z:.1f})" fill="{tcol}" font-size="15" font-weight="600" letter-spacing="2">{_esc(z["label"])}</text>'
                    )
                elif lpos == "bottom":
                    body.append(
                        f'<text x="{zx + zw/2:.1f}" y="{zy + zh - 14:.1f}" text-anchor="middle" '
                        f'fill="{tcol}" font-size="15" font-weight="600">{_esc(z["label"])}</text>'
                    )
                elif lpos == "center":
                    body.append(
                        f'<text x="{zx + zw/2:.1f}" y="{zy + zh/2 + 5:.1f}" text-anchor="middle" '
                        f'fill="{tcol}" font-size="15" font-weight="600">{_esc(z["label"])}</text>'
                    )
                else:
                    body.append(
                        f'<text x="{zx + zw/2:.1f}" y="{zy + 26:.1f}" text-anchor="middle" '
                        f'fill="{tcol}" font-size="15" font-weight="600">{_esc(z["label"])}</text>'
                    )

    # 机位视锥与机位轨道
    cam_map: Dict[str, Tuple[float, float]] = {}
    for cam in cfg.get("cameras", []):
        cx, cy = sx(cam["x"]), sy(cam["y"])
        ax, ay = sx(cam["aim_x"]), sy(cam["aim_y"])
        ctag = str(cam.get("tag", "Cam"))
        cam_map[ctag] = (cx, cy)
        fov = float(cam.get("fov", 46))
        length = float(cam.get("range", 0.22)) * min_dim
        cone_d, deg = _camera_cone_path(cx, cy, ax, ay, fov, length)
        body.append(f'<path d="{cone_d}" fill="url(#camCone)" stroke="#38BDF8" stroke-opacity="0.32" stroke-width="1.2"/>')
        # 机位小图标（指向目标）
        body.append(
            f'<g transform="translate({cx:.1f},{cy:.1f}) rotate({deg:.1f})" filter="url(#shadow)">'
            f'<rect x="-13" y="-9" width="20" height="18" rx="3.5" fill="#0F172A" stroke="#7DD3FC" stroke-width="2"/>'
            f'<polygon points="7,-5 16,-9 16,9 7,5" fill="#38BDF8"/></g>'
        )
        cam_ly = cy - 18 if cam.get("label_pos") == "top" else cy + 26
        body.append(
            f'<text x="{cx:.1f}" y="{cam_ly:.1f}" text-anchor="middle" fill="#BAE6FD" '
            f'font-size="14" font-weight="700" stroke="#0F172A" stroke-width="3.5" paint-order="stroke">{_esc(ctag)}</text>'
        )

    for track in cfg.get("camera_tracks", []):
        for i in range(len(track) - 1):
            p0 = cam_map[track[i]]
            p1 = cam_map[track[i + 1]]
            a0, a1 = _trim_segment(p0, p1, 20, 22)
            d, _ = _quadratic_curve(a0, a1, bend=0.05)
            body.append(
                f'<path d="{d}" fill="none" stroke="#7DD3FC" stroke-width="2.4" '
                f'stroke-dasharray="7 6" stroke-opacity="0.85" marker-end="url(#cam-arrow)"/>'
            )

    # 角色移动路径与圆形参照
    base_r = max(24.0, min(32.0, min_dim * 0.036))
    for idx, actor in enumerate(actors):
        color = actor_colors[idx]
        aid = str(actor.get("id", f"C{idx+1}"))
        r = float(actor.get("radius", base_r))
        pts = actor.get("points", [])
        coords = [(sx(p["x"]), sy(p["y"])) for p in pts]

        # 1) 路径箭头
        for i in range(len(coords) - 1):
            a0, a1 = _trim_segment(coords[i], coords[i + 1], r + 4, r + 9)
            d, _ = _quadratic_curve(a0, a1, bend=0.07 if i % 2 == 0 else -0.05)
            # 外描边增强复杂底图可读性
            body.append(f'<path d="{d}" fill="none" stroke="#0B0F17" stroke-width="8" stroke-opacity="0.65" stroke-linecap="round"/>')
            body.append(
                f'<path d="{d}" fill="none" stroke="{_esc(color)}" stroke-width="4.2" '
                f'stroke-dasharray="12 7" stroke-linecap="round" marker-end="url(#arrow-{idx})"/>'
            )

        # 2) 圆形点位（实心圆=起点；虚线同心圆=途经/落点）
        for p_idx, (pt, (px, py)) in enumerate(zip(pts, coords)):
            role = pt.get("role") or ("start" if p_idx == 0 else ("end" if p_idx == len(pts) - 1 else "via"))
            tag = str(pt.get("tag") or chr(ord("A") + p_idx))
            if role == "start":
                body.append(
                    f'<g filter="url(#shadow)">'
                    f'<circle cx="{px:.1f}" cy="{py:.1f}" r="{r + 5:.1f}" fill="none" stroke="{_esc(color)}" stroke-opacity="0.38" stroke-width="3"/>'
                    f'<circle cx="{px:.1f}" cy="{py:.1f}" r="{r:.1f}" fill="{_esc(color)}" stroke="#FFFFFF" stroke-width="3"/>'
                    f'</g>'
                )
                # 圆内简洁代号（起点显示角色编号 + 点位如 C1/A1 或简洁 tag）
                inner_top = aid
                inner_sub = tag
                body.append(
                    f'<text x="{px:.1f}" y="{py - 2:.1f}" text-anchor="middle" fill="#111827" '
                    f'font-size="14" font-weight="800">{_esc(inner_top)}</text>'
                    f'<text x="{px:.1f}" y="{py + 14:.1f}" text-anchor="middle" fill="#111827" '
                    f'font-size="12" font-weight="700">{_esc(inner_sub)}</text>'
                )
            elif role == "end":
                # 落点：同心靶心虚线圆
                body.append(
                    f'<g filter="url(#shadow)">'
                    f'<circle cx="{px:.1f}" cy="{py:.1f}" r="{r:.1f}" fill="#0F172A" fill-opacity="0.72" '
                    f'stroke="{_esc(color)}" stroke-width="3.6" stroke-dasharray="7 4"/>'
                    f'<circle cx="{px:.1f}" cy="{py:.1f}" r="{r * 0.64:.1f}" fill="{_esc(color)}" fill-opacity="0.22" '
                    f'stroke="{_esc(color)}" stroke-width="1.8"/>'
                    f'</g>'
                )
                body.append(
                    f'<text x="{px:.1f}" y="{py + 5:.1f}" text-anchor="middle" fill="#FFFFFF" '
                    f'font-size="15" font-weight="800">{_esc(tag)}</text>'
                )
            else:
                # 途经点：虚线空心圆
                r_via = r * 0.84
                body.append(
                    f'<g filter="url(#shadow)">'
                    f'<circle cx="{px:.1f}" cy="{py:.1f}" r="{r_via:.1f}" fill="#0F172A" fill-opacity="0.65" '
                    f'stroke="{_esc(color)}" stroke-width="3" stroke-dasharray="6 5"/>'
                    f'</g>'
                )
                body.append(
                    f'<text x="{px:.1f}" y="{py + 5:.1f}" text-anchor="middle" fill="#F8FAFC" '
                    f'font-size="14" font-weight="700">{_esc(tag)}</text>'
                )

            if is_review and pt.get("note"):
                label = str(pt["note"])
                bw = max(72, len(label) * 14 + 18)
                npos = pt.get("note_pos", "bottom")
                if npos == "top":
                    bx, by = px - bw / 2, py - r - 34
                elif npos == "left":
                    bx, by = px - r - bw - 10, py - 12
                elif npos == "right":
                    bx, by = px + r + 10, py - 12
                else:
                    bx, by = px - bw / 2, py + r + 10
                if by + 26 > stage_y + stage_h - 8:
                    by = py - r - 34
                if by < stage_y + 8:
                    by = py + r + 10
                body.append(
                    f'<rect x="{bx:.1f}" y="{by:.1f}" width="{bw:.1f}" height="24" rx="5" '
                    f'fill="#0F172A" fill-opacity="0.88" stroke="{_esc(color)}" stroke-opacity="0.75" stroke-width="1.2"/>'
                    f'<text x="{bx + bw/2:.1f}" y="{by + 16.5:.1f}" text-anchor="middle" fill="#F8FAFC" '
                    f'font-size="12.5" font-weight="600">{_esc(label)}</text>'
                )

    body.append("</g>")

    if is_review:
        # 顶栏标题
        body.append(f'<rect x="0" y="0" width="{w}" height="{top_h}" fill="#0F131C"/>')
        body.append(f'<line x1="0" y1="{top_h}" x2="{w}" y2="{top_h}" stroke="#C99B3B" stroke-opacity="0.55" stroke-width="1.5"/>')
        badge = f"{cfg.get('id', 'D01')} · {cfg.get('scene_id', '')}".strip(" ·")
        badge_w = max(110, int(sum(15 if ord(ch) > 127 else 8.6 for ch in badge) + 26))
        body.append(
            f'<rect x="26" y="20" width="{badge_w}" height="32" rx="6" fill="#C99B3B" fill-opacity="0.16" stroke="#C99B3B" stroke-width="1.2"/>'
            f'<text x="{26 + badge_w/2:.1f}" y="41" text-anchor="middle" fill="#F5D999" font-size="14.5" font-weight="700">{_esc(badge)}</text>'
        )
        tx = 26 + badge_w + 18
        body.append(
            f'<text x="{tx}" y="35" fill="#F8FAFC" font-size="20" font-weight="700">{_esc(cfg.get("title", "场景俯瞰圆形动线启动图"))}</text>'
            f'<text x="{tx}" y="57" fill="#94A3B8" font-size="12.5">{_esc(cfg.get("subtitle", "90° 正俯瞰空间调度参考 · 仅作走位与机位对齐，不直接入成片画面"))}</text>'
        )
        tag_right = "有底图叠标" if base_uri else "结构白模预览（空景俯瞰图就绪后可直接替换底图）"
        body.append(
            f'<text x="{w - 26}" y="42" text-anchor="end" fill="#94A3B8" font-size="13">{_esc(tag_right)}</text>'
        )

        # 底栏图例
        ly = h - bot_h
        body.append(f'<rect x="0" y="{ly}" width="{w}" height="{bot_h}" fill="#0F131C"/>')
        body.append(f'<line x1="0" y1="{ly}" x2="{w}" y2="{ly}" stroke="#334155" stroke-width="1.2"/>')
        # 左侧角色色块图例
        cx_cur = 28
        cy_mid = ly + bot_h / 2
        for idx, actor in enumerate(actors):
            col = actor_colors[idx]
            txt = f"{actor.get('id', f'C{idx+1}')} {actor.get('name', '')}".strip()
            body.append(f'<circle cx="{cx_cur + 10}" cy="{cy_mid}" r="9" fill="{_esc(col)}" stroke="#FFFFFF" stroke-width="1.5"/>')
            body.append(f'<text x="{cx_cur + 26}" y="{cy_mid + 5}" fill="#E2E8F0" font-size="14" font-weight="600">{_esc(txt)}</text>')
            cx_cur += 36 + len(txt) * 14 + 18

        # 右侧符号含义
        rx = w - 26
        legend_items = [
            ("实心圆 = 起点", "solid"),
            ("虚线圆 = 途经点", "via"),
            ("双圈虚线 = 落点", "end"),
            ("箭头 = 移动路径", "arrow"),
            ("蓝扇形 = 机位视锥", "cam"),
        ]
        # 从右往左排，简洁不挤
        cur_r = rx
        for label, kind in reversed(legend_items):
            tw = len(label) * 12.5 + 24
            cur_r -= tw
            body.append(f'<text x="{cur_r + 22}" y="{cy_mid + 5}" fill="#CBD5E1" font-size="13">{_esc(label)}</text>')
            icx = cur_r + 10
            if kind == "solid":
                body.append(f'<circle cx="{icx}" cy="{cy_mid}" r="7" fill="#E5A93B" stroke="#FFFFFF" stroke-width="1.5"/>')
            elif kind == "via":
                body.append(f'<circle cx="{icx}" cy="{cy_mid}" r="7" fill="none" stroke="#E5A93B" stroke-width="2" stroke-dasharray="3 2"/>')
            elif kind == "end":
                body.append(
                    f'<circle cx="{icx}" cy="{cy_mid}" r="7.5" fill="none" stroke="#E5A93B" stroke-width="2" stroke-dasharray="3 2"/>'
                    f'<circle cx="{icx}" cy="{cy_mid}" r="4" fill="#E5A93B" fill-opacity="0.45"/>'
                )
            elif kind == "arrow":
                body.append(f'<line x1="{icx - 8}" y1="{cy_mid}" x2="{icx + 7}" y2="{cy_mid}" stroke="#E5A93B" stroke-width="2.5" stroke-dasharray="3 2"/>')
            else:
                body.append(f'<polygon points="{icx - 6},{cy_mid} {icx + 8},{cy_mid - 6} {icx + 8},{cy_mid + 6}" fill="#38BDF8" fill-opacity="0.5"/>')
            cur_r -= 14

    svg = (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" '
        f'style="font-family:\'PingFang SC\',\'Hiragino Sans GB\',\'Microsoft YaHei\',sans-serif;">\n'
        f'<defs>\n' + "\n".join(defs) + "\n</defs>\n"
        + "\n".join(body)
        + "\n</svg>\n"
    )
    return svg, w, h


def svg_to_png(svg_text: str, width: int, height: int, out_png: Path, chrome_path: Optional[str] = None) -> None:
    chrome = find_chrome(chrome_path)
    if not chrome:
        raise RuntimeError("未找到 Chrome/Chromium/Edge，无法将俯瞰启动图 SVG 渲染为 PNG（可使用 --out-svg 仅输出矢量图）。")
    out_png.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        html_path = Path(tmp) / "map.html"
        html_path.write_text(
            f"<!DOCTYPE html><html><head><meta charset='UTF-8'>"
            f"<style>html,body{{margin:0;padding:0;overflow:hidden;background:#12161F;width:{width}px;height:{height}px;}}"
            f"svg{{display:block;width:{width}px;height:{height}px;}}</style></head>"
            f"<body>{svg_text}</body></html>",
            encoding="utf-8",
        )
        proc = subprocess.run(
            [
                chrome,
                "--headless=new",
                "--disable-gpu",
                "--no-sandbox",
                "--hide-scrollbars",
                "--force-device-scale-factor=1",
                f"--window-size={width},{height}",
                f"--screenshot={out_png.resolve()}",
                html_path.resolve().as_uri(),
            ],
            capture_output=True,
            text=True,
        )
        if proc.returncode != 0 or not out_png.is_file():
            raise RuntimeError(f"Chrome 渲染俯瞰图 PNG 失败：{proc.stderr.strip()}")
    # Chrome 在部分版本可能带微小高度余量，用 Pillow 精确对齐尺寸（若有 PIL）
    if Image is not None:
        with Image.open(out_png) as im:
            if im.size != (width, height):
                im.crop((0, 0, min(width, im.width), min(height, im.height))).save(out_png)


def split_grid_image(
    src_path: Path,
    out_dir: Path,
    cols: int,
    rows: int,
    prefix: str,
    trim_ratio: float = 0.02,
    keep_indices: Optional[List[int]] = None,
) -> List[Path]:
    """将已审 1x3 / 2x2 移动连环格裁切去缝为独立无边框单张图。"""
    if Image is None:
        raise RuntimeError("裁切连环格需要 Pillow（pip install pillow）。")
    if cols < 1 or rows < 1:
        raise ValueError("cols 与 rows 必须为正整数。")
    if not (0.0 <= trim_ratio < 0.25):
        raise ValueError("trim_ratio 必须在 [0.0, 0.25) 之间。")

    out_dir.mkdir(parents=True, exist_ok=True)
    outputs: List[Path] = []
    with Image.open(src_path) as im:
        im = im.convert("RGB")
        cw = im.width / cols
        ch = im.height / rows
        total = cols * rows
        wanted = set(keep_indices) if keep_indices else set(range(1, total + 1))
        idx = 0
        for r in range(rows):
            for c in range(cols):
                idx += 1
                if idx not in wanted:
                    continue
                x0 = int(round(c * cw + cw * trim_ratio))
                y0 = int(round(r * ch + ch * trim_ratio))
                x1 = int(round((c + 1) * cw - cw * trim_ratio))
                y1 = int(round((r + 1) * ch - ch * trim_ratio))
                tile = im.crop((x0, y0, x1, y1))
                out_file = out_dir / f"{prefix}_m{idx}.png"
                tile.save(out_file)
                outputs.append(out_file)
    return outputs


def main() -> int:
    parser = argparse.ArgumentParser(description="cs-aigc-video 场景俯瞰圆形动线启动图与连环格裁切工具")
    sub = parser.add_subparsers(dest="cmd", required=True)

    batch = sub.add_parser("phases", help="按项目调度时段批量导出审稿图及视频参考图")
    batch.add_argument("project", type=Path)
    batch.add_argument("--out", type=Path, required=True)
    batch.add_argument("--chrome")

    p_init = sub.add_parser("init", help="生成俯瞰圆形启动图示例 JSON 配置")
    p_init.add_argument("--id", default="D01", help="资产编号，如 D01")
    p_init.add_argument("--scene-id", default="s01_office", help="关联的已审空景 ID")
    p_init.add_argument("--title", default="办公室场景俯瞰圆形动线启动图", help="标题")
    p_init.add_argument("--aspect", choices=list(SUPPORTED_ASPECTS.keys()), default="16:9")
    p_init.add_argument("--out", required=True, help="输出 JSON 路径")

    p_render = sub.add_parser("render", help="按 JSON 渲染俯瞰圆形动线启动图（SVG / PNG）")
    p_render.add_argument("config_json", help="配置文件路径")
    p_render.add_argument("--mode", choices=["review", "video"], default="review", help="主输出模式：review（审稿带图例）/ video（画布纯净无底栏汉字）")
    p_render.add_argument("--out-svg", help="输出可编辑 SVG 路径")
    p_render.add_argument("--out-png", help="输出主模式 PNG 路径")
    p_render.add_argument("--out-video-png", help="同步导出无底栏汉字的视频全能参考纯净版 PNG")
    p_render.add_argument("--chrome", help="手动指定 Chrome/Chromium 路径")

    p_split = sub.add_parser("split-grid", help="将已审 1x3 / 2x2 移动连环图裁切去缝为独立单张 PNG")
    p_split.add_argument("image", help="输入连环格图片路径")
    p_split.add_argument("--cols", type=int, default=3, help="列数（1x3 填 3，2x2 填 2）")
    p_split.add_argument("--rows", type=int, default=1, help="行数（1x3 填 1，2x2 填 2）")
    p_split.add_argument("--trim", type=float, default=0.025, help="单格每边内缩去缝比例（默认 0.025）")
    p_split.add_argument("--keep", default="", help="仅保留指定格号，逗号分隔，如 1,3（留空输出全部）")
    p_split.add_argument("--prefix", default="SH01", help="输出文件名前缀，如 SH02 -> SH02_m1.png")
    p_split.add_argument("--out-dir", required=True, help="输出目录")

    args = parser.parse_args()

    if args.cmd == "phases":
        from director_book import prepare
        from project import local
        root = args.project.resolve()
        book = prepare(root, True)[4]
        if args.out.exists():
            parser.error("请使用新目录")
        jobs = {}
        for node in book["nodes"].values():
            for m in node.get("maps", []):
                key = m["id"]
                path = local(root, f"maps/{key}.json")
                cfg = json.loads(path.read_text(encoding="utf8"))
                if cfg["id"] != key or Path(key).name != key:
                    parser.error("地图编号不符")
                jobs[key] = (cfg, path.parent)
        if not jobs:
            parser.error("没有配置移动图")
        args.out.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=args.out.parent) as tmp:
            stage = Path(tmp)/"maps"
            stage.mkdir()
            for key, (cfg, base) in jobs.items():
                for mode in ("review","video"):
                    svg, w, h = render_svg(cfg, base, mode=mode)
                    stem = stage / f"{key}-{mode}"
                    Path(str(stem)+".svg").write_text(svg, encoding="utf8")
                    svg_to_png(svg, w, h, Path(str(stem)+".png"), args.chrome)
            stage.rename(args.out)
        print("地图待逐张审批", args.out)
        return 0

    if args.cmd == "init":
        out = Path(args.out).expanduser()
        out.parent.mkdir(parents=True, exist_ok=True)
        payload = make_sample_config(args.id, args.scene_id, args.title, args.aspect)
        out.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(f"[OK] 已生成俯瞰圆形启动图配置：{out}")
        return 0

    if args.cmd == "render":
        cfg_path = Path(args.config_json).expanduser().resolve()
        cfg = json.loads(cfg_path.read_text(encoding="utf-8"))
        errs = validate_config(cfg)
        if errs:
            print("[FAIL] 俯瞰圆形启动图配置校验未通过：", file=sys.stderr)
            for e in errs:
                print(f"  - {e}", file=sys.stderr)
            return 1
        if not args.out_svg and not args.out_png and not args.out_video_png:
            print("[ERROR] 请至少指定 --out-svg、--out-png 或 --out-video-png 之一。", file=sys.stderr)
            return 2

        svg_main, w, h = render_svg(cfg, cfg_path.parent, mode=args.mode)
        if args.out_svg:
            p = Path(args.out_svg).expanduser()
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(svg_main, encoding="utf-8")
            print(f"[OK] 俯瞰启动图 SVG（{args.mode}）：{p}")
        if args.out_png:
            p = Path(args.out_png).expanduser()
            svg_to_png(svg_main, w, h, p, args.chrome)
            print(f"[OK] 俯瞰启动图 PNG（{args.mode}，{w}x{h}）：{p} ({p.stat().st_size:,} bytes)")
        if args.out_video_png:
            svg_vid, vw, vh = render_svg(cfg, cfg_path.parent, mode="video")
            p = Path(args.out_video_png).expanduser()
            svg_to_png(svg_vid, vw, vh, p, args.chrome)
            print(f"[OK] 俯瞰启动图纯净参考版 PNG（video，{vw}x{vh}）：{p} ({p.stat().st_size:,} bytes)")
        return 0

    if args.cmd == "split-grid":
        keep = [int(x.strip()) for x in args.keep.split(",") if x.strip()] if args.keep else None
        outs = split_grid_image(
            Path(args.image).expanduser().resolve(),
            Path(args.out_dir).expanduser(),
            args.cols,
            args.rows,
            args.prefix,
            args.trim,
            keep,
        )
        print(f"[OK] 已裁切输出 {len(outs)} 张无边框移动关键帧：")
        for f in outs:
            print(f"  - {f}")
        return 0

    return 1


if __name__ == "__main__":
    sys.exit(main())
