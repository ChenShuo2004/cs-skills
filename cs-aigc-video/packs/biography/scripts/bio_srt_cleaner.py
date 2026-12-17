#!/usr/bin/env python3
"""
人物传记字幕（SRT）清洗与时间轴整体顺延工具
功能：
1. 去除中英文标点符号（保留撇号如 Bank's 和连字符如 well-known 可选）
2. 支持整体时间轴偏移（如替换 20s 片头后整体顺延 +13.0 秒）
3. 支持校验专有名词/句首大小写白名单
"""

from __future__ import annotations

import argparse
import re
from pathlib import Path

TIME_RE = re.compile(
    r"(\d{2}):(\d{2}):(\d{2}),(\d{3})\s*-->\s*(\d{2}):(\d{2}):(\d{2}),(\d{3})"
)

# 默认清除的标点（保留英文所有格/缩写撇号 '）
STRIP_PUNCT_RE = re.compile(r'[.,!?;:"()\[\]{}…—–\-，。！？；：“”‘’（）【】《》、]')


def to_ms(h: str, m: str, s: str, ms: str) -> int:
    return ((int(h) * 3600 + int(m) * 60 + int(s)) * 1000) + int(ms)


def fmt_ms(total_ms: int) -> str:
    total_ms = max(0, total_ms)
    h = total_ms // 3_600_000
    rem = total_ms % 3_600_000
    m = rem // 60_000
    rem %= 60_000
    s = rem // 1000
    ms = rem % 1000
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


def clean_text(line: str, strip_punct: bool, preserve_terms: list[str]) -> str:
    text = line.strip()
    if not text:
        return ""
    if strip_punct:
        text = STRIP_PUNCT_RE.sub(" ", text)
        text = re.sub(r"\s{2,}", " ", text).strip()
    for term in preserve_terms:
        if not term:
            continue
        pattern = re.compile(re.escape(term), re.IGNORECASE)
        text = pattern.sub(term, text)
    return text


def process_srt(
    content: str,
    shift_seconds: float = 0.0,
    strip_punct: bool = True,
    preserve_terms: list[str] | None = None,
) -> str:
    shift_ms = int(round(shift_seconds * 1000))
    terms = preserve_terms or []
    out_lines: list[str] = []

    for raw_line in content.splitlines():
        m = TIME_RE.match(raw_line.strip())
        if m:
            start_ms = to_ms(*m.groups()[:4]) + shift_ms
            end_ms = to_ms(*m.groups()[4:]) + shift_ms
            out_lines.append(f"{fmt_ms(start_ms)} --> {fmt_ms(end_ms)}")
        elif raw_line.strip().isdigit() or raw_line.strip() == "":
            out_lines.append(raw_line.strip())
        else:
            out_lines.append(clean_text(raw_line, strip_punct, terms))

    return "\n".join(out_lines).rstrip() + "\n"


def main() -> None:
    parser = argparse.ArgumentParser(description="清洗人物传记 SRT 字幕（去标点、偏移时间轴、锁定专有名词大小写）")
    parser.add_argument("input_srt", type=Path, help="输入 .srt 文件路径")
    parser.add_argument("-o", "--output", type=Path, help="输出 .srt 文件路径（默认同目录 _cleaned.srt）")
    parser.add_argument("--shift", type=float, default=0.0, help="时间轴整体偏移秒数（正数顺延，如 13.0）")
    parser.add_argument("--keep-punct", action="store_true", help="保留标点符号（默认去除全部标点）")
    parser.add_argument(
        "--preserve",
        nargs="*",
        default=[],
        help="需严格保持大小写的词条列表，如 --preserve 'Eleven years ago' SPB 'Strategic Committee'",
    )
    args = parser.parse_args()

    raw = args.input_srt.read_text(encoding="utf-8-sig")
    cleaned = process_srt(
        raw,
        shift_seconds=args.shift,
        strip_punct=not args.keep_punct,
        preserve_terms=args.preserve,
    )
    out_path = args.output or args.input_srt.with_name(f"{args.input_srt.stem}_cleaned.srt")
    out_path.write_text(cleaned, encoding="utf-8")
    print(f"OK: {out_path} (shift={args.shift:+.2f}s, strip_punct={not args.keep_punct})")


if __name__ == "__main__":
    main()
