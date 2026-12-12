#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""企业年会双方案通用（公域获客 A & 私域成交 B）· A4 审校与制作手册 PDF 生成器。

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


def make_sample_data(title: str, org: str, theme: str, version: str) -> Dict[str, Any]:
    return {
        "theme": theme,
        "meta": {
            "title": title,
            "former_title": "",
            "org": org,
            "version": version,
            "version_badge": f"修订版 {version} · 客户审校与制作手册",
            "date": "2027-01-01",
            "kicker": "ANNUAL GALA OPENING SHORT FILM BIBLE",
            "subtitle": "修改对照 · 完整剧本 · 角色与实景母版 · 分镜总表 · 逐镜执行脚本",
            "footer_left": f"{version} · 企业年会定制成交交付手册",
            "output_filename": f"{title}_年会暖场视频_{version}.mp4",
            "specs": [
                {"label": "主题", "value": "年轻 · 创新 · 协作"},
                {"label": "基调", "value": "真实职场 → 黑金盛典"},
                {"label": "画幅", "value": "16:9 横屏（1080P+）"},
                {"label": "结构", "value": "6 镜正片 + 黑屏落版"},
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
            "meta_right": "共 6 个核心示例镜头（按实际项目扩展）<br>精确总时长以领导致辞实际音/视频为准",
            "storyboard_rows": [
                ["S01", "0:00–0:08", "8s", "深蓝科技\n零年味", "背影起幅缓拉远展露数字星海；交互锁定成果微光；衔接片名弹出", f"气泡卡：林明\n片名：{title}", "片名前虚幻乐\n片名后切正式 BGM", "已修改"],
                ["S02", "0:08–0:15", "7s", "真实一线\n专业洁净", "实景岗位操作（戴手套不戴口罩）；AI 工具辅助完成阶段形态转化", "气泡卡：周远\n可选轻量角标", "正式 BGM 推进\n操作与成型拟音", "待补实景"],
                ["S03", "0:15–0:21", "6s", "审验打包\n蓄力过渡", "审阅放行报告并在报告纸面盖章，核心成果转成品并装入礼盒", "气泡卡：赵宁\n报告印文：合格", "翻纸 + 盖章重音\n+ 合盒摩擦音", "已修改"],
                ["S04", "0:21–0:27", "6s", "穿梭变装 →\n黑金红会场", "单段护送直切推门，光影穿梭工装变礼服，抵黑金红主会场巨幕前", "无对白", "开门轰鸣 + 穿梭\n+ 变装风铃", "已更新"],
                ["S05", "0:27–0:47", "~20s*", "黑金红巨幕\n温暖庄重", "领导致辞（实拍/音频同步），中段切 2s 礼服全员仰望反应", "名条：公司职务 姓名\n致辞同步字幕", "BGM 压低 -15dB\n清晰原声", "待补音频"],
                ["S06", "0:47–0:55", "8s", "烟花贺岁 +\n黑屏落版", "礼盒跳动开盖炸开黑金红烟花；接力拜年定版后黑屏淡出出品方", f"定版：{title}\n黑屏淡出：公司出品", "烟花高潮尾奏\n→ 静默落幕", "必留落版"],
            ],
            "duration_banner": "<strong>* 时长与压缩提示：</strong>若年会流程紧张，可压缩中段每个部门镜 1 秒并精简可选彩蛋，最终黑屏淡出落版务必保留。",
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
        "shots": [
            {
                "code": "S01",
                "name": f"开场 · 数字星海拉远与片名《{title}》",
                "dur": "建议 8 秒",
                "badge": "背影拉远 + 两段音乐",
                "badge_cls": "pill-teal",
                "card_cls": "shot-card-teal",
                "refs": [
                    "<code>@图1</code> 研发部林明双造型三视图（上半部分·工装）",
                    "<code>@图2</code> AI 助手三视图参考",
                    "<code>@图3</code> 俯视空间动线图（A＝近背位，B＝星海全景位，C＝光点聚焦位）",
                ],
                "setting": "<b>风格：</b>电影级 3D 触感 × 现代科幻　<b>画幅：</b>16:9　<b>时长：</b>8 秒<br><b>色调与光线：</b>深蓝星海底色，柔和冷白轮廓光与青蓝微光。",
                "space": "无边际数字星海背景墙，微反光洁净地面，空间布局参照 <code>@图3</code>。",
                "timeline": [
                    "<b>0–3.0 秒｜近背→缓拉远｜</b>沿 <code>@图3</code> 从 A 拉向 B｜锁定林明背影，逐步展露宏大星海与左上角 AI 助手。",
                    "<b>3.0–6.0 秒｜中景微摇前推｜</b>人物右上角留白供统一气泡卡浮现；互动锁定核心成果微光。",
                    f"<b>6.0–8.0 秒｜光轨衔接片名｜</b>清透光轨横扫画面，居中优雅弹出片名《{title}》。",
                ],
                "overlay": f"<b>气泡卡片（右上角）：</b><code>研发部｜林明｜核心架构师｜技能：架构破局师</code><br><b>主片名：</b><code>{title}</code>（建议后期叠字防畸变）",
                "sound": "<b>0–6.0s</b> 空灵虚幻氛围乐 → <b>6.0s 片名弹出瞬间</b> 切换正式主 BGM；拟音：锁定叮声、光轨扫频。",
                "constraint": "严格背影起幅拉远；右上角保持暗色留白不遮挡卡片；不出现乱码文字、平台水印或多余字幕。",
            },
            {
                "code": "S04",
                "name": "推门穿梭 · 工装变装礼服与黑金红主会场",
                "dur": "建议 6 秒",
                "badge": "穿梭变装 · 黑金红非国风",
                "badge_cls": "pill-red",
                "card_cls": "",
                "refs": [
                    "<code>@图1</code> 全员双造型三视图（上半部分·工装 → 下半部分·礼服）",
                    "<code>@图2</code> 黑金红现代盛典主会场空景三视角锚点",
                    "<code>@图3</code> 门厅→穿梭通道→舞台巨幕俯视动线图（A/B/C）",
                ],
                "setting": "<b>风格：</b>电影级现代轻奢盛典大片感（非国风）　<b>画幅：</b>16:9　<b>时长：</b>6 秒<br><b>色调与光线：</b>门缝香槟金逆光 → 曜石黑/香槟金/深酒红流光通道 → 高级黑金红主会场。",
                "space": "由大门穿过高速流光通道直抵曜石黑高挑穹顶会场，拉丝香槟金几何灯带与深酒红光幕，舞台正前矗立巨型主屏。严禁传统国风飞檐、红灯笼或中国结。",
                "timeline": [
                    "<b>0–1.5 秒｜背影前推｜</b>A 点｜全员合力推开大门，香槟金暖光涌出。",
                    "<b>1.5–3.6 秒｜高速穿梭变装｜</b>B 点｜金色粒子波自下而上拂过全身，工装化尘丝滑换装为 <code>@图1下半部分</code> 礼服，面容发型不变。",
                    "<b>3.6–6.0 秒｜全景落幅｜</b>C 点｜礼盒稳落舞台中央，舞台巨幕由暗渐亮衔接领导致辞。",
                ],
                "overlay": "无对话、无气泡卡片；巨幕尾帧留干净暖金渐亮底便于无痕切入 S05。",
                "sound": "推门低频轰鸣 + 穿梭上升扫频 + 变装风铃闪光 → 巨幕渐亮 BGM 柔落。",
                "constraint": "严禁出现传统国风背景；人数与面容发型前后严格一致，不出现串衣或畸变。",
            },
        ],
        "signoff": {
            "global_rules": [
                "<b>角色身份一致性：</b>所有角色严格锚定对应双造型/三视图母版，不得换脸、变发型或增减人数。",
                "<b>着装与换装连贯：</b>明确标注手套/口罩等安全规范及摘除节点；推门穿梭后全程保持同套礼服。",
                "<b>空间与色调纯净：</b>前半段职场/实验实景去杂乱节日贴纸；主会场严格保持设定主色调。",
                "<b>文字约束无冲突：</b>凡需保留片名、印文、领导名条、定版主标与片尾出品字样的镜头，不得写“禁止一切文字”，改为“不出现随机乱码与水印”。",
                f"<b>成片规格：</b>16:9 横屏，1920×1080 保底（建议 4K），建议命名 <code>{title}_年会暖场视频_{version}.mp4</code>。",
            ],
            "template_text": (
                "【参考素材】\n"
                "@图1：核心角色形象参考（注明上下半区工装/礼服及 PPE 要求）\n"
                "@图2：核心道具 / 产品起止形态参考\n"
                "@图3：场景实景图 / 氛围参考 + 俯视布局地图（标注 A/B/C 点位与机位动线）\n\n"
                "【整体设定】风格：{选定画风} ｜ 画幅：16:9 ｜ 时长：{X 秒} ｜ 色调与光线：{……}\n"
                "【场景】前中后景描述；布局参照 @图3，全程保持同一空间。\n"
                "【镜头时间轴】0–X 秒｜{景别}｜{沿 @图3 从 A 推向 B}｜{画面里发生的一件事}\n"
                "【气泡卡片 / 台词 / 字幕】肩侧留白供后期叠统一气泡卡 ＋ 对应台词 / 字幕\n"
                "【声音】生视频建议去 BGM 仅留拟音：{……}（注明后期双段音乐切点）\n"
                "【约束】角色与服装一致；形态不跳级；不出现乱码与水印；动作自然不变形。"
            ),
            "workflow_steps": (
                "<b>第 1 步（素材齐套）：</b>收齐甲方实景照、人物照、定稿文案/致辞录音及矢量 Logo。<br>"
                "<b>第 2 步（关键静帧锁样）：</b>先确认角色定妆、空景空间母版、人物入景分镜图、礼服合集与气泡卡/名条静态样板。<br>"
                "<b>第 3 步（分段出片与后期合成）：</b>用户在画布确认并自行触发全能参考视频生成，以动作/视线/运镜/声音自然衔接，不绑定首尾帧；获得干净无字底片后，剪辑端统一叠加气泡卡、片名、致辞字幕、双段配乐与最终黑屏落版。"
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
        lines.append("---\n\n## PART 05｜逐镜执行脚本\n")
        for sc in data["shots"]:
            lines.append(f"### {sc['code']}｜{sc['name']}（{sc.get('dur', '')}）\n")
            lines.append("```text")
            lines.append("【参考素材】")
            lines.extend(strip_html(r) for r in sc.get("refs", []))
            lines.append("\n【整体设定】\n" + strip_html(sc.get("setting", "")))
            lines.append("\n【场景】\n" + strip_html(sc.get("space", "")))
            lines.append("\n【镜头时间轴】")
            lines.extend(strip_html(t) for t in sc.get("timeline", []))
            lines.append("\n【气泡卡片 / 台词 / 字幕】\n" + strip_html(sc.get("overlay", "")))
            lines.append("\n【声音】\n" + strip_html(sc.get("sound", "")))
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
                f'<span class="sec-kicker">PART 05 · PRODUCTION PROMPTS ({len(shots)} SHOTS)</span>'
                f'<h2 class="sec-title">逐镜执行脚本（@图多参时间轴模板）</h2>'
                f'</div><div class="sec-meta">可直接复制录入画布或视频生成工具</div></div>'
            )
        cards = []
        for sc in chunk:
            cards.append(
                f'<div class="shot-card {esc(sc.get("card_cls", ""))}">'
                f'<div class="shot-head"><div class="shot-head-left">'
                f'<span class="shot-code">{esc(sc["code"])}</span>'
                f'<h3 class="shot-name">{esc(sc["name"])}</h3>'
                f'<span class="pill {esc(sc.get("badge_cls", "pill-red"))}">{esc(sc.get("badge", ""))}</span>'
                f'</div><div class="shot-dur">{esc(sc.get("dur", ""))}</div></div>'
                f'<div class="shot-grid">'
                f'<div class="shot-col"><div class="mini-label">参考素材</div><div class="mini-text">{"<br>".join(sc.get("refs", []))}</div></div>'
                f'<div class="shot-col"><div class="mini-label">整体设定</div><div class="mini-text">{sc.get("setting", "")}</div>'
                f'<div class="mini-sep"></div><div class="mini-label">场景空间</div><div class="mini-text">{sc.get("space", "")}</div></div>'
                f'</div>'
                f'<div class="shot-block timeline-block"><div class="mini-label">镜头时间轴</div><div class="mini-text">{"<br>".join(sc.get("timeline", []))}</div></div>'
                f'<div class="shot-block {esc(sc.get("dialogue_cls", "dialogue-red"))}"><div class="mini-label">气泡卡片 · 台词 · 字幕</div><div class="mini-text">{sc.get("overlay", "")}</div></div>'
                f'<div class="shot-sound"><strong>声音与音乐：</strong>{sc.get("sound", "")}</div>'
                f'<div class="shot-constraint-inline"><strong>约束与纠偏：</strong>{sc.get("constraint", "")}</div>'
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
            "--no-sandbox",
            "--allow-file-access-from-files",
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
    parser = argparse.ArgumentParser(description="cs-nh-skill A4 审校与制作手册 PDF 生成器（公域获客 A & 私域成交 B 通用）")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_init = sub.add_parser("init", help="生成通用手册 JSON 模板")
    p_init.add_argument("--title", default="智启新程，共赴华章", help="影片主标题")
    p_init.add_argument("--org", default="某某集团 · 2027 迎春年会", help="客户 / 组织名称")
    p_init.add_argument("--theme", choices=sorted(THEMES.keys()), default="editorial-warm")
    p_init.add_argument("--version", default="v1.0")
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
    p_build.add_argument("--rules", help="本机私有业务规则 JSON（默认 $CS_NH_BUSINESS_RULES 或 ~/.config/cs-nh-skill/business-rules.json；传 none 表示不读取）")

    p_cs = sub.add_parser("contact-sheet", help="对任意 PDF 渲染整本缩略总览图")
    p_cs.add_argument("pdf", help="输入 PDF 路径")
    p_cs.add_argument("--out", required=True, help="输出 JPEG 路径")
    p_cs.add_argument("--cols", type=int, default=4)

    args = parser.parse_args()

    if args.cmd == "init":
        out = Path(args.out).expanduser()
        out.parent.mkdir(parents=True, exist_ok=True)
        payload = make_sample_data(args.title, args.org, args.theme, args.version)
        out.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"[OK] 已生成模板 JSON：{out}")
        return 0

    if args.cmd == "contact-sheet":
        make_contact_sheet(Path(args.pdf).expanduser().resolve(), Path(args.out).expanduser(), cols=args.cols)
        return 0

    in_path = Path(args.input_json).expanduser().resolve()
    data = json.loads(in_path.read_text(encoding="utf-8"))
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
        md_path.write_text(render_markdown(data, rules), encoding="utf-8")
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
