"""逐句台词解析与独立原稿覆盖核对；不验证实际生成音频。"""

from __future__ import annotations

import math
import re
from collections import Counter
from typing import Any


TIMED_LINE_RE = re.compile(
    r"^\s*(?:[-*•]\s*)?(-?\d+(?:\.\d+)?)\s*[—–\-~～]\s*"
    r"(-?\d+(?:\.\d+)?)\s*(?:秒|s)\s*[｜|]\s*(.+)$", re.M
)
QUOTED_TEXT_RE = re.compile(r'“([^”]*)”|"([^"\n]*)"')


def compact(text: str) -> str:
    """只忽略排版空白；标点、数字、英文和措辞仍须逐字一致。"""
    return re.sub(r"\s+", "", text)


def parse_speech(text: str, channel: str) -> tuple[list[dict[str, Any]], list[str]]:
    records, errors = [], []
    label = "角色台词" if channel == "dialogue" else "旁白"
    if not text.strip():
        return [], [f"【{label}】正文为空；有声须写全文，无声须明确写『无』。"]
    if re.match(r"^\s*无(?:\b|[（(。，])", text):
        if TIMED_LINE_RE.search(text) or QUOTED_TEXT_RE.search(text):
            errors.append(f"【{label}】折叠为『无』却仍含发声正文。")
        return [], errors
    for match in TIMED_LINE_RE.finditer(text):
        body = match.group(3)
        # 只读取台词字段，表演或语气里引用的词不算正文。
        field = re.search(r"(?:台词|旁白)\s*[：:]\s*(.*)", body)
        speech = re.split(r"\s*/\s*(?:语气|表达|表演|对方反应)\s*[：:]", field.group(1))[0] if field else ""
        quotes = list(QUOTED_TEXT_RE.finditer(speech))
        if len(quotes) != 1 or compact(QUOTED_TEXT_RE.sub("", speech)):
            errors.append(f"【{label}】{match.group(1)}–{match.group(2)}秒 须有且仅有一位说话者的一段引号全文；接力台词分行标时。")
            continue
        spoken = quotes[0].group(1) if quotes[0].group(1) is not None else quotes[0].group(2)
        if not re.search(r"[\w\u4e00-\u9fff]", spoken) or re.search(r"待补|待填|TODO|TBD|此处.{0,8}台词|同上|略去|省略", spoken, re.I):
            errors.append(f"【{label}】含空台词或占位文本，须补齐实际发声全文。")
            continue
        speaker = body.split("/", 1)[0].strip() if channel == "dialogue" else "旁白"
        if channel == "dialogue" and ("/" not in body or not speaker):
            errors.append("【角色台词】须在首个 / 前明确说话角色。")
            continue
        records.append({"start": float(match.group(1)), "end": float(match.group(2)),
                        "speaker": speaker, "text": spoken, "channel": channel})
    if not list(TIMED_LINE_RE.finditer(text)):
        errors.append(f"【{label}】有声正文未写明『起–止秒｜说话者 / 台词：“全文”』。")
    # 不允许时间行之外藏有未分配的正文。
    rest = TIMED_LINE_RE.sub("", text)
    if re.search(r"(?:台词|旁白)\s*[：:]\s*[“\"]", rest):
        errors.append(f"【{label}】存在未分配时间区间的发声正文。")
    return records, errors


def speech_key(record: dict[str, Any]) -> tuple:
    return (record["node"], record["channel"], record["speaker"],
            record["start"], record["end"], compact(record["text"]))


def validate_ledger(ledger: Any, actual: list[dict[str, Any]]) -> list[str]:
    """原稿 lines 顺序即预期播出顺序，parts 可跨节点，但拼接须还原全文。"""
    errors: list[str] = []
    if not isinstance(ledger, dict) or not isinstance(ledger.get("script_version"), str) or not ledger["script_version"].strip():
        return ["台词清单须为对象，且须写明 script_version。"]
    lines = ledger.get("lines")
    if not isinstance(lines, list):
        return ["台词清单 lines 须为列表；全片无声时显式用空列表。"]
    expected: list[dict[str, Any]] = []
    ids: set[str] = set()
    for index, line in enumerate(lines, 1):
        tag = f"台词清单第 {index} 句"
        if not isinstance(line, dict):
            errors.append(f"{tag} 须为对象。")
            continue
        line_id = line.get("id")
        if not isinstance(line_id, str) or not line_id.strip() or line_id in ids:
            errors.append(f"{tag} id 为空或重复。")
        else:
            ids.add(line_id)
        channel, speaker, text = (line.get(k) for k in ("channel", "speaker", "text"))
        if channel not in ("dialogue", "narration") or not isinstance(speaker, str) or not speaker.strip() or not isinstance(text, str) or not compact(text):
            errors.append(f"{tag} 须含合法 channel、speaker 与原稿 text 全文。")
            continue
        if channel == "narration" and speaker != "旁白":
            errors.append(f"{tag} narration 的 speaker 须为『旁白』。")
        parts = line.get("parts")
        if not isinstance(parts, list) or not parts:
            errors.append(f"{tag} 未分配 parts，存在漏句。")
            continue
        joined = []
        for part in parts:
            if not isinstance(part, dict) or not isinstance(part.get("node"), str) or not part["node"].strip() or not isinstance(part.get("text"), str) or not compact(part["text"]):
                errors.append(f"{tag} 每个 part 须有 node、text。")
                continue
            start, end = part.get("start"), part.get("end")
            if any(isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v) for v in (start, end)) or start < 0 or start >= end:
                errors.append(f"{tag} part 时间须为有限数值且 0 <= start < end。")
                continue
            joined.append(part["text"])
            expected.append({**part, "channel": channel, "speaker": speaker})
        if compact("".join(joined)) != compact(text):
            errors.append(f"{tag}（{line_id}）分段拼接与原稿全文不一致，存在漏字、改词或重复。")
    want, got = [speech_key(r) for r in expected], [speech_key(r) for r in actual]
    missing, extra = Counter(want) - Counter(got), Counter(got) - Counter(want)
    for key, count in missing.items():
        errors.append(f"台词清单未落入提示词或字段不符：{key[0]} / {key[2]} / {key[-1]}（{count} 条）。")
    for key, count in extra.items():
        errors.append(f"提示词出现清单外或重复台词：{key[0]} / {key[2]} / {key[-1]}（{count} 条）。")
    if not missing and not extra and want != got:
        errors.append("台词播出顺序与清单原稿顺序不一致。")
    return errors
