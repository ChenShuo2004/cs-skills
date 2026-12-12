#!/usr/bin/env python3
"""CS 年会视频提示词与全流程 OUTPUT 手册自动校验器（对齐《羊光之下》Seedance 2.0 SOP）。

自动检查项：
1. 是否至少包含 1 个完整的【参考素材 + OUTPUT】段落；
2. 每段 @图片 编号是否独立从 @图片1 连续递增、无重号无跳号；
3. OUTPUT 正文引用的 @图片N（支持 @图片5至@图片10 / @图片2—4 区间写法）是否全部在本段参考素材表中声明（零悬空），并提示未被引用的声明项；
4. 若参考素材含「双造型三视图 / 换装三视图」，OUTPUT 中是否显式绑定了「上半部分 / 下半部分」防串衣；
5. 每段 OUTPUT 是否包含五段必填结构：【基础规格】（严格15秒 + 画幅；9:16 须含 3:4 或 22%–78% 安全区）、分段秒数（覆盖 0 至 15秒）、【声音】、【限制】（含防崩核心词）、【执行注意】；
6. 公域获客花字表中是否误写了易触发平台限流的硬导流违禁词。
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any, Dict, List, Set, Tuple


REF_DECL_RE = re.compile(r"@图片(\d+)\s*[：:]\s*([^\t\n@]+)")
REF_RANGE_RE = re.compile(r"@图片(\d+)\s*(?:至|到|—|–|-|~|～)\s*(?:@图片)?(\d+)")
REF_SINGLE_RE = re.compile(r"@图片(\d+)")
TIMECODE_RE = re.compile(r"【\s*(\d+(?:\.\d+)?)\s*(?:—|–|-|~|～)\s*(\d+(?:\.\d+)?)\s*秒\s*】")


def extract_used_refs(text: str) -> Set[int]:
    used: Set[int] = set()
    for m in REF_RANGE_RE.finditer(text):
        start, end = int(m.group(1)), int(m.group(2))
        if start <= end and (end - start) <= 30:
            used.update(range(start, end + 1))
    for m in REF_SINGLE_RE.finditer(text):
        used.add(int(m.group(1)))
    return used


def split_segments(md_text: str) -> List[Dict[str, Any]]:
    """切分出所有包含『参考素材』与『OUTPUT』的制作段落。"""
    lines = md_text.splitlines()
    segments: List[Dict[str, Any]] = []

    current_title = "未命名段落"
    i = 0
    n = len(lines)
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
                segments.append(
                    {
                        "title": current_title,
                        "ref_line": ref_start_line,
                        "out_line": out_start_line,
                        "ref_text": "\n".join(ref_lines),
                        "out_text": "\n".join(out_lines),
                    }
                )
                continue
        i += 1
    return segments


def validate_markdown(md_text: str) -> Tuple[List[str], List[str], Dict[str, Any]]:
    errors: List[str] = []
    warnings: List[str] = []

    segments = split_segments(md_text)
    if not segments:
        errors.append("未检测到任何完整的『## 参考素材』+『## OUTPUT』指令段落。")
        return errors, warnings, {"segment_count": 0}

    if re.search(r"@图\d+", md_text):
        warnings.append("检测到旧版简写『@图N』，建议统一为《羊光之下》SOP 标准写法『@图片N』。")

    for seg in segments:
        tag = f"[{seg['title']} (L{seg['ref_line']})]"
        ref_text = seg["ref_text"]
        out_text = seg["out_text"]

        # 禁止把旧尾帧接力重新混入参考表或实际执行指令。
        if re.search(r"尾帧|首帧截图|起止帧截图", ref_text):
            errors.append(f"{tag} 参考素材不得使用首尾帧截图接力，请改用已审场景/角色参考。")
        for line in out_text.splitlines():
            if any(neg in line for neg in ["不使用", "不采用", "禁止", "不绑定", "不依赖", "无需", "不导出"]):
                continue
            if re.search(r"(?:导出|截取|承接|上传|作为).{0,25}尾帧|尾帧.{0,25}(?:接力|作为|上传)|(?:采用|使用|启用)首尾帧", line):
                errors.append(f"{tag} 检测到首尾帧模式或尾帧接力依赖，请使用自然衔接。")
        if "【衔接设计】" not in out_text:
            errors.append(f"{tag} 缺少【衔接设计】：需说明动作、方向、机位与声音的自然接续。")

        # 1. 解析声明的 @图片
        decls = [(int(m.group(1)), m.group(2).strip()) for m in REF_DECL_RE.finditer(ref_text)]
        if not decls:
            errors.append(f"{tag} 参考素材表未声明任何『@图片N：描述』条目。")
            continue

        nums = [d[0] for d in decls]
        expected = list(range(1, len(nums) + 1))
        if nums != expected:
            errors.append(f"{tag} 参考素材编号必须从 @图片1 连续递增无跳号/重号，当前为：{nums}。")

        decl_map = {num: desc for num, desc in decls}

        # 2. 检查 OUTPUT 引用完整性（悬空 vs 闲置）
        # 只在【执行注意】之前的主指令区检查闲置，但悬空检查覆盖整个 OUTPUT
        used_all = extract_used_refs(out_text)
        dangling = sorted(u for u in used_all if u not in decl_map)
        if dangling:
            errors.append(f"{tag} OUTPUT 引用了本段未声明的参考图：{['@图片' + str(x) for x in dangling]}。")

        unused = sorted(k for k in decl_map if k not in used_all)
        if unused:
            warnings.append(f"{tag} 参考素材表中已声明但未在 OUTPUT 正文显式点名的图片：{['@图片' + str(x) for x in unused]}。")

        # 3. 双造型三视图上下半部分强绑定检查
        has_dual = any(("双造型" in desc or "换装三视图" in desc) for desc in decl_map.values())
        if has_dual and not ("上半部分" in out_text or "下半部分" in out_text):
            errors.append(f"{tag} 参考素材包含『双造型/换装三视图』，但 OUTPUT 未显式写明『上半部分』或『下半部分』服装绑定，易导致串衣。")

        # 4. 五大必填模块检查
        required_blocks = ["【基础规格】", "【声音】", "【限制】", "【执行注意】"]
        for blk in required_blocks:
            if blk not in out_text:
                errors.append(f"{tag} 缺少必填指令模块：{blk}。")

        # 基础规格细查：15秒 + 画幅 + 9:16安全区
        spec_match = re.search(r"【基础规格】([^\n【]+)", out_text)
        if spec_match:
            spec_line = spec_match.group(1)
            if "15秒" not in spec_line:
                errors.append(f"{tag} 【基础规格】未写明『严格15秒』标准单段时长。")
            if "16:9" not in spec_line and "9:16" not in spec_line:
                errors.append(f"{tag} 【基础规格】未写明『16:9』或『9:16』画幅。")
            if "9:16" in spec_line and not ("3:4" in spec_line or "22%" in spec_line):
                warnings.append(f"{tag} 采用 9:16 竖屏但【基础规格】未注明『纵向中间 3:4 安全区（22%–78%）』，多平台分发可能被裁切。")

        # 分段时码覆盖 0 到 15 秒检查
        tcs = [(float(m.group(1)), float(m.group(2))) for m in TIMECODE_RE.finditer(out_text)]
        if not tcs:
            errors.append(f"{tag} 未检测到形如『【0—3秒】...【12—15秒】』的分段精确时码。")
        else:
            if tcs[0][0] != 0.0:
                errors.append(f"{tag} 首个时间段未从 0 秒起算（当前起点：{tcs[0][0]}秒）。")
            if tcs[-1][1] != 15.0:
                errors.append(f"{tag} 末尾时间段未在 15 秒收口（当前终点：{tcs[-1][1]}秒）。")
            for idx in range(1, len(tcs)):
                if abs(tcs[idx][0] - tcs[idx - 1][1]) > 0.05:
                    warnings.append(
                        f"{tag} 时码在 {tcs[idx - 1][1]}秒 与 {tcs[idx][0]}秒 之间不连续，请确认是否漏段。"
                    )

        # 限制模块核心防崩词检查
        limit_match = re.search(r"【限制】([^\n【]+)", out_text)
        if limit_match:
            lim = limit_match.group(1)
            for kw in ["真实运动", "静态轮播", "瞬移", "水印"]:
                if kw not in lim:
                    warnings.append(f"{tag} 【限制】模块建议补齐防崩约束词：『{kw}』。")

    # 5. 公域获客花字表硬导流违禁词检查（忽略“严禁写…”说明行）
    for line_no, raw_line in enumerate(md_text.splitlines(), 1):
        if "|" in raw_line and not any(neg in raw_line for neg in ["严禁", "禁止", "不要写", "防限流"]):
            for banned in ["加微信", "加我微信", "扫码领", "私信下单", "优惠价"]:
                if banned in raw_line:
                    errors.append(f"[L{line_no}] 后期花字表格中出现易触发平台限流的导流违禁词：『{banned}』。")

    summary = {
        "segment_count": len(segments),
        "segments": [s["title"] for s in segments],
        "error_count": len(errors),
        "warning_count": len(warnings),
        "status": "PASS" if not errors else "FAIL",
    }
    return errors, warnings, summary


def main() -> int:
    parser = argparse.ArgumentParser(description="校验年会视频提示词与 OUTPUT 制作手册是否符合 SOP")
    parser.add_argument("markdown_file", help="待校验的 Markdown 手册路径")
    parser.add_argument("--json", action="store_true", help="输出 JSON 报告")
    args = parser.parse_args()

    path = Path(args.markdown_file)
    if not path.exists():
        print(f"[ERROR] 文件不存在：{path}", file=sys.stderr)
        return 2

    text = path.read_text(encoding="utf-8")
    errors, warnings, summary = validate_markdown(text)

    if args.json:
        summary["errors"] = errors
        summary["warnings"] = warnings
        print(json.dumps(summary, ensure_ascii=False, indent=2))
    else:
        print(f"=== SOP 校验报告：{path.name} ===")
        print(f"检测段落数：{summary['segment_count']} ({', '.join(summary['segments'])})")
        for w in warnings:
            print(f"  [WARN]  {w}")
        for e in errors:
            print(f"  [ERROR] {e}")
        print(f"结论：{summary['status']}（Error={len(errors)}, Warning={len(warnings)}）")

    return 0 if not errors else 1


if __name__ == "__main__":
    sys.exit(main())
