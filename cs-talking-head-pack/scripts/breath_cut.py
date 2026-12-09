#!/usr/bin/env python3
"""声明式文本按字剪气口与能量波谷切刀引擎（MIT Clean-Room）

子命令：
  1) init-script: 从词级时间戳 JSON 与可选 glossary.tsv 生成可编辑断句稿 script.txt
     python3 breath_cut.py init-script --tokens raw_tokens.json [--glossary glossary.tsv] --out _work/script.txt

  2) cut: 解析断句稿（[词] 删除、词{改词} 只改字幕、词{} 藏字幕、~ 整行删），
     按 100Hz 高通 10ms RMS 能量包络寻波谷切刀，输出帧精确 EDL、-13 LUFS 剪后音频、
     subtitles.json、tokens.txt、cut.srt 与 CS Schema v2 phrase-timeline.json。
     python3 breath_cut.py cut --media master.mp4 --tokens raw_tokens.json --script _work/script.txt --project ./project
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import re
import subprocess
import sys
import wave
from pathlib import Path

import numpy as np

NO_LINE_START = set("的了着地得")
SENT_PUNCT = set("。？！?!")
COMMA_PUNCT = set("，,、；;：:")
ALL_PUNCT_RE = re.compile(r"[\s，。？！、；：,.?!;:\"“”‘’（）()《》【】\[\]—…·-]+")

HOOK_WINDOW_S = 5.0
HOOK_PAUSES = {"word": 0.15, "comma": 0.25, "sent": 0.40, "max_gap": 0.35}
BODY_PAUSES = {"word": 0.18, "comma": 0.34, "sent": 0.58, "max_gap": 0.45}
HEAD_LEAD_S = 0.10


def strip_punct(text: str) -> str:
    return ALL_PUNCT_RE.sub("", text or "")


def visual_width(text: str) -> float:
    return sum(0.55 if ch.isascii() else 1.0 for ch in strip_punct(text))


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def format_srt_ts(ms: float) -> str:
    n = max(0, round(ms))
    hh = n // 3_600_000
    mm = (n // 60_000) % 60
    ss = (n // 1_000) % 60
    rem = n % 1_000
    return f"{hh:02d}:{mm:02d}:{ss:02d},{rem:03d}"


def load_glossary(path: Path | None) -> list[tuple[str, str, str]]:
    if not path or not path.exists():
        return []
    entries: list[tuple[str, str, str]] = []
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.split("#", 1)[0].strip()
        if not line:
            continue
        cols = [c.strip() for c in line.split("\t")]
        if len(cols) >= 2 and cols[0] and cols[1]:
            entries.append((cols[0], cols[1], cols[2] if len(cols) >= 3 else ""))
    return entries


def load_raw_tokens(path: Path) -> list[dict]:
    data = json.loads(path.read_text(encoding="utf-8"))
    if isinstance(data, dict):
        items = data.get("tokens") or data.get("captions") or data.get("words") or []
    elif isinstance(data, list):
        items = data
    else:
        raise ValueError("不支持的词级时间戳 JSON 结构")

    tokens: list[dict] = []
    for idx, item in enumerate(items):
        raw_t = str(item.get("t") if "t" in item else item.get("text", item.get("word", ""))).strip()
        clean_t = strip_punct(raw_t)
        if not clean_t:
            continue
        if "s" in item:
            s_sec = float(item["s"])
        elif "startMs" in item or "start_ms" in item:
            s_sec = float(item.get("startMs", item.get("start_ms"))) / 1000.0
        else:
            s_sec = float(item.get("start", 0.0))

        if "e" in item:
            e_sec = float(item["e"])
        elif "endMs" in item or "end_ms" in item:
            e_sec = float(item.get("endMs", item.get("end_ms"))) / 1000.0
        else:
            e_sec = float(item.get("end", s_sec + 0.12))

        punct = ""
        for ch in reversed(raw_t):
            if ch in SENT_PUNCT or ch in COMMA_PUNCT:
                punct = ch
                break
        tokens.append({"idx": idx, "t": clean_t, "s": max(0.0, s_sec), "e": max(s_sec + 0.02, e_sec), "p": punct})
    if not tokens:
        raise ValueError(f"{path} 中未解析到有效词级时间戳")
    return tokens


def generate_initial_script(tokens: list[dict], glossary: list[tuple[str, str, str]]) -> str:
    rep_map = {wrong: right for wrong, right, _ in glossary}
    lines: list[str] = []
    cur_cells: list[str] = []
    cur_width = 0.0

    for i, tok in enumerate(tokens):
        word = tok["t"]
        shown = rep_map.get(word, word)
        cell = f"{word}{{{shown}}}" if shown != word else word
        w = visual_width(shown)

        next_gap = (tokens[i + 1]["s"] - tok["e"]) if i + 1 < len(tokens) else 1.0
        would_exceed = cur_cells and (cur_width + w > 10.5)
        next_is_particle = (i + 1 < len(tokens)) and (tokens[i + 1]["t"][0] in NO_LINE_START)

        if would_exceed and not (cur_cells and word[0] in NO_LINE_START):
            lines.append("|".join(cur_cells) + "，")
            cur_cells = []
            cur_width = 0.0

        cur_cells.append(cell)
        cur_width += w

        punct = tok.get("p", "")
        is_sent_end = punct in SENT_PUNCT or next_gap >= 0.60
        is_comma_end = punct in COMMA_PUNCT or next_gap >= 0.32
        if not next_is_particle and (is_sent_end or (is_comma_end and cur_width >= 4.0)):
            mark = punct if punct in (SENT_PUNCT | COMMA_PUNCT) else ("。" if is_sent_end else "，")
            lines.append("|".join(cur_cells) + mark)
            cur_cells = []
            cur_width = 0.0

    if cur_cells:
        lines.append("|".join(cur_cells) + "。")
    return "\n".join(lines) + "\n"


def parse_dsl_cell(raw_cell: str) -> tuple[str, bool, str]:
    """返回 (原词, 是否保留音频, 显示字幕文本)"""
    if raw_cell.startswith("[") and raw_cell.endswith("]") and len(raw_cell) > 2:
        return strip_punct(raw_cell[1:-1]), False, ""
    m = re.fullmatch(r"([^{}\[\]]+)\{([^{}]*)\}", raw_cell)
    if m:
        return strip_punct(m.group(1)), True, strip_punct(m.group(2))
    clean = strip_punct(raw_cell)
    return clean, True, clean


def parse_dsl_script(script_text: str, tokens: list[dict]) -> tuple[list[dict], list[str]]:
    """逐词对齐解析断句稿，返回每行结构与排版警告列表。"""
    rows: list[dict] = []
    warnings: list[str] = []
    cursor = 0

    for line_no, raw_line in enumerate(script_text.splitlines(), 1):
        body = raw_line.split("#", 1)[0].strip()
        if not body:
            continue
        drop_line = body.startswith("~")
        if drop_line:
            body = body[1:].strip()

        end_mark = ""
        while body and body[-1] in (SENT_PUNCT | COMMA_PUNCT):
            if not end_mark:
                end_mark = body[-1]
            body = body[:-1].strip()

        row_items: list[dict] = []
        for raw_cell in filter(None, (c.strip() for c in body.split("|"))):
            cell_mark = ""
            while raw_cell and raw_cell[-1] in (SENT_PUNCT | COMMA_PUNCT):
                cell_mark = raw_cell[-1]
                raw_cell = raw_cell[:-1].strip()
            if not raw_cell:
                continue
            orig_word, keep_audio, shown_text = parse_dsl_cell(raw_cell)
            if cursor >= len(tokens) or tokens[cursor]["t"] != orig_word:
                expected = tokens[cursor]["t"] if cursor < len(tokens) else "<文件末尾>"
                raise ValueError(f"断句稿第 {line_no} 行词序不匹配：写的是「{orig_word}」，预期应为「{expected}」")

            tok = tokens[cursor]
            effective_keep = keep_audio and (not drop_line)
            effective_show = "" if (not effective_keep) else shown_text
            row_items.append({
                "idx": tok.get("idx", cursor),
                **tok,
                "keep": effective_keep,
                "show": effective_show,
                "replaced": effective_keep and (shown_text != orig_word) and bool(shown_text),
                "hidden": effective_keep and (shown_text == ""),
                "mark": cell_mark,
            })
            cursor += 1

        if row_items:
            final_mark = end_mark or row_items[-1]["mark"] or "，"
            row_items[-1]["mark"] = final_mark
            shown_line = "".join(it["show"] for it in row_items if it["keep"])
            if shown_line:
                w = visual_width(shown_line)
                if w > 11.0:
                    warnings.append(f"第 {line_no} 行字宽超限 ({w:.1f} > 11): 「{shown_line}」")
                if shown_line[0] in NO_LINE_START:
                    warnings.append(f"第 {line_no} 行首出现虚词「{shown_line[0]}」: 「{shown_line}」")
            rows.append({"line_no": line_no, "mark": final_mark, "shown": shown_line, "items": row_items})

    if cursor != len(tokens):
        raise ValueError(f"断句稿词数不完整：仅覆盖前 {cursor} 个词，原转写共 {len(tokens)} 个词")
    return rows, warnings


class EnergyEnvelope:
    """100Hz 高通 10ms 步长能量包络，用于静音漂移回拨与波谷下刀。"""

    def __init__(self, pcm_16k: np.ndarray, step_samples: int = 160) -> None:
        n_frames = max(1, len(pcm_16k) // step_samples)
        trimmed = pcm_16k[: n_frames * step_samples].reshape(n_frames, step_samples)
        rms = np.sqrt(np.mean(trimmed.astype(np.float64) ** 2, axis=1))
        self.db = 20.0 * np.log10(np.maximum(rms, 1e-6))
        audible = self.db[self.db > -80.0]
        self.noise_floor = float(np.percentile(audible, 10)) if len(audible) else -60.0
        self.voice_threshold = self.noise_floor + 8.0

    def _idx(self, sec: float) -> int:
        return int(np.clip(round(sec * 100.0), 0, len(self.db) - 1))

    def find_voice_onset(self, start_s: float, end_s: float) -> float:
        i0, i1 = self._idx(start_s), self._idx(end_s)
        for k in range(i0, i1 + 1):
            if np.all(self.db[k : min(k + 3, len(self.db))] > self.voice_threshold):
                return max(0.0, (k - 1) / 100.0)
        return start_s

    def find_quiet_valley(self, start_s: float, end_s: float) -> float:
        i0, i1 = self._idx(start_s), self._idx(end_s)
        if i1 <= i0:
            return start_s
        offset = int(np.argmin(self.db[i0 : i1 + 1]))
        return (i0 + offset) / 100.0


def decode_audio_pcm(media_path: Path, rate: int, highpass_100: bool = False) -> np.ndarray:
    if media_path.suffix.lower() == ".wav" and not highpass_100:
        try:
            with wave.open(str(media_path), "rb") as wf:
                if wf.getframerate() == rate and wf.getsampwidth() == 2:
                    raw = wf.readframes(wf.getnframes())
                    arr = np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768.0
                    if wf.getnchannels() > 1:
                        arr = arr.reshape(-1, wf.getnchannels()).mean(axis=1)
                    return arr
        except Exception:
            pass
    cmd = ["ffmpeg", "-v", "error", "-i", str(media_path), "-map", "0:a:0"]
    if highpass_100:
        cmd += ["-af", "highpass=f=100"]
    cmd += ["-ac", "1", "-ar", str(rate), "-f", "f32le", "-"]
    raw_bytes = subprocess.run(cmd, capture_output=True, check=True).stdout
    return np.frombuffer(raw_bytes, dtype=np.float32)


def build_edl_and_outputs(
    media_path: Path,
    tokens: list[dict],
    rows: list[dict],
    project_dir: Path,
    fps: int = 30,
    out_rate: int = 48000,
) -> dict:
    pcm_16k = decode_audio_pcm(media_path, 16000, highpass_100=True)
    pcm_48k = decode_audio_pcm(media_path, out_rate, highpass_100=False)
    total_src_s = len(pcm_48k) / float(out_rate)
    env = EnergyEnvelope(pcm_16k)

    # 扁平收集所有词及其所属行与句末停顿属性
    flat: list[dict] = []
    for r_idx, row in enumerate(rows):
        items = row["items"]
        for c_idx, it in enumerate(items):
            is_row_last = c_idx == len(items) - 1
            flat.append({**it, "row_idx": r_idx, "is_row_last": is_row_last, "row_mark": row["mark"]})

    kept_indices = [i for i, x in enumerate(flat) if x["keep"]]
    if not kept_indices:
        raise ValueError("断句稿删除了全部词，没有可导出的有效内容")

    # 构造源区间片段：相邻保留词若中间没有删除词且源间隔 <= max_gap，合并为同一连续片段；否则按波谷切开并插入目标停顿
    raw_segments: list[dict] = []
    est_timeline_s = 0.0

    for pos, idx in enumerate(kept_indices):
        cur = flat[idx]
        pauses = HOOK_PAUSES if est_timeline_s < HOOK_WINDOW_S else BODY_PAUSES

        prev_end_bound = flat[idx - 1]["e"] if idx > 0 else 0.0
        onset = env.find_voice_onset(max(prev_end_bound, cur["s"] - 0.06), cur["e"])
        lead = HEAD_LEAD_S if pos == 0 else 0.04
        seg_start = max(prev_end_bound, min(cur["s"], onset) - lead)

        next_start_bound = flat[idx + 1]["s"] if idx + 1 < len(flat) else total_src_s
        valley = env.find_quiet_valley(cur["e"], min(total_src_s, max(cur["e"] + 0.02, next_start_bound)))
        seg_end = min(total_src_s, max(cur["e"] + 0.03, valley))

        if not raw_segments:
            raw_segments.append({"src_start": seg_start, "src_end": seg_end, "words": [cur], "pause_after": 0.0})
            est_timeline_s += seg_end - seg_start
        else:
            prev_idx = kept_indices[pos - 1]
            prev_word = flat[prev_idx]
            contiguous_in_text = idx == prev_idx + 1
            natural_gap = cur["s"] - prev_word["e"]

            if contiguous_in_text and natural_gap <= pauses["max_gap"] and not prev_word["is_row_last"]:
                raw_segments[-1]["src_end"] = max(raw_segments[-1]["src_end"], seg_end)
                raw_segments[-1]["words"].append(cur)
                est_timeline_s += max(0.0, seg_end - raw_segments[-1]["src_end"])
            else:
                if prev_word["is_row_last"]:
                    desired_pause = pauses["sent"] if prev_word["row_mark"] in SENT_PUNCT else pauses["comma"]
                else:
                    desired_pause = pauses["word"]
                raw_segments[-1]["pause_after"] = desired_pause
                est_timeline_s += desired_pause + (seg_end - seg_start)
                raw_segments.append({"src_start": seg_start, "src_end": seg_end, "words": [cur], "pause_after": 0.0})

    # 对齐到整数帧（30fps，每帧 1600 采样点），拼接音频并在每个接缝施加 1 帧余弦淡入淡出
    spf = out_rate // fps
    edl_segs: list[dict] = []
    audio_chunks: list[np.ndarray] = []
    out_cursor_frames = 0
    word_out_times: dict[int, tuple[float, float]] = {}

    fade_len = min(spf, int(0.018 * out_rate))
    fade_in = 0.5 * (1.0 - np.cos(np.linspace(0.0, math.pi, fade_len, dtype=np.float32)))
    fade_out = fade_in[::-1]

    for seg_i, seg in enumerate(raw_segments):
        src_from_frame = max(0, int(round(seg["src_start"] * fps)))
        src_to_frame = max(src_from_frame + 1, int(round(seg["src_end"] * fps)))
        s0 = min(len(pcm_48k), src_from_frame * spf)
        s1 = min(len(pcm_48k), src_to_frame * spf)
        if s1 <= s0:
            continue

        chunk = pcm_48k[s0:s1].copy()
        if len(chunk) < (src_to_frame - src_from_frame) * spf:
            chunk = np.pad(chunk, (0, (src_to_frame - src_from_frame) * spf - len(chunk)))

        if len(chunk) >= fade_len * 2:
            chunk[:fade_len] *= fade_in
            chunk[-fade_len:] *= fade_out

        seg_start_out_s = out_cursor_frames / float(fps)
        actual_src_start_s = src_from_frame / float(fps)
        seg_dur_frames = src_to_frame - src_from_frame

        for w in seg["words"]:
            rel_s = max(0.0, w["s"] - actual_src_start_s)
            rel_e = max(rel_s + 0.04, min(seg_dur_frames / float(fps), w["e"] - actual_src_start_s))
            word_out_times[w["idx"]] = (seg_start_out_s + rel_s, seg_start_out_s + rel_e)

        edl_segs.append({
            "index": seg_i,
            "atFrame": out_cursor_frames,
            "fromFrame": src_from_frame,
            "toFrame": src_to_frame,
            "durationFrames": seg_dur_frames,
        })
        audio_chunks.append(chunk)
        out_cursor_frames += seg_dur_frames

        pause_frames = int(round(seg["pause_after"] * fps))
        if pause_frames > 0:
            audio_chunks.append(np.zeros(pause_frames * spf, dtype=np.float32))
            out_cursor_frames += pause_frames

    assembled = np.concatenate(audio_chunks) if audio_chunks else np.zeros(spf, dtype=np.float32)

    # 响度归一化至约 -13 LUFS 并限制真峰值 <= -1.0 dBTP（约 0.891 线性幅度）
    active = assembled[np.abs(assembled) > 1e-4]
    if len(active) > 0:
        rms = float(np.sqrt(np.mean(active.astype(np.float64) ** 2)))
        est_lufs = 20.0 * math.log10(max(rms, 1e-6)) - 0.691
        gain_db = np.clip(-13.0 - est_lufs, -18.0, 24.0)
        assembled = assembled * float(10.0 ** (gain_db / 20.0))
    ceiling = float(10.0 ** (-1.05 / 20.0))
    peak = float(np.max(np.abs(assembled))) if len(assembled) else 0.0
    if peak > ceiling:
        assembled = np.tanh(assembled / ceiling) * ceiling

    pub_dir = project_dir / "public"
    work_dir = project_dir / "_work"
    pub_dir.mkdir(parents=True, exist_ok=True)
    work_dir.mkdir(parents=True, exist_ok=True)

    wav_out = pub_dir / "cut_audio.wav"
    pcm16 = np.clip(np.round(assembled * 32767.0), -32768, 32767).astype(np.int16)
    with wave.open(str(wav_out), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(out_rate)
        wf.writeframes(pcm16.tobytes())

    total_out_ms = round(len(pcm16) / float(out_rate) * 1000.0)
    audio_sha = sha256_file(wav_out)

    # 生成 subtitles.json、tokens.txt、cut.srt 与 Schema v2 phrase-timeline.json
    subtitles: list[dict] = []
    tokens_txt_lines: list[str] = []
    phrases: list[dict] = []
    srt_blocks: list[str] = []
    norm_cursor = 0
    prev_sub_end = 0.0

    for row in rows:
        kept_words = [it for it in row["items"] if it["keep"] and it["idx"] in word_out_times]
        if not kept_words:
            continue
        for kw in kept_words:
            ws, _ = word_out_times[kw["idx"]]
            if kw["show"]:
                tokens_txt_lines.append(f"{kw['show']}|{ws:.3f}")

        zh_text = "".join(it["show"] for it in kept_words).strip()
        if not zh_text:
            continue
        row_start_s = max(prev_sub_end, word_out_times[kept_words[0]["idx"]][0])
        row_end_s = max(row_start_s + 0.08, word_out_times[kept_words[-1]["idx"]][1])
        prev_sub_end = row_end_s

        subtitles.append({"start": round(row_start_s, 3), "end": round(row_end_s, 3), "zh": zh_text, "en": ""})
        idx_num = len(subtitles)
        start_ms = max(0, round(row_start_s * 1000.0))
        end_ms = min(total_out_ms, max(start_ms + 1, round(row_end_s * 1000.0)))
        srt_blocks.append(f"{idx_num}\n{format_srt_ts(start_ms)} --> {format_srt_ts(end_ms)}\n{zh_text}\n")

        phrases.append({
            "id": f"p{idx_num:03d}",
            "order": idx_num,
            "text": zh_text + row["mark"],
            "normalized_text": zh_text,
            "source_start": norm_cursor,
            "source_end": norm_cursor + len(zh_text),
            "spoken_start_ms": start_ms,
            "spoken_end_ms": end_ms,
            "start_frame": round(start_ms / 1000.0 * fps),
            "end_frame": round(end_ms / 1000.0 * fps),
            "alignment_coverage": 1.0,
            "alignment_confidence": 1.0,
            "boundary_source": "breath-cut-edl",
            "recognized_boundary_text": zh_text,
        })
        norm_cursor += len(zh_text)

    edl_payload = {
        "fps": fps,
        "sourceDurationSec": round(total_src_s, 3),
        "outputDurationFrames": out_cursor_frames,
        "outputDurationSec": round(out_cursor_frames / float(fps), 3),
        "segments": edl_segs,
    }
    timeline_payload = {
        "schema_version": 2,
        "fps": fps,
        "timing_source": "cs-talking-head-pack/breath_cut",
        "estimated_fallback_used": False,
        "source_sha256": audio_sha,
        "audio_duration_ms": total_out_ms,
        "source_coverage": 1.0,
        "phrases": phrases,
    }

    (work_dir / "edl.json").write_text(json.dumps(edl_payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (work_dir / "subtitles.json").write_text(json.dumps(subtitles, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (work_dir / "tokens.txt").write_text("\n".join(tokens_txt_lines) + "\n", encoding="utf-8")
    (project_dir / "cut.srt").write_text("\n".join(srt_blocks) + "\n", encoding="utf-8")
    (project_dir / "phrase-timeline.json").write_text(json.dumps(timeline_payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    # 同步写入 src/generated-data.json 供 Remotion 工程直接 import
    src_dir = project_dir / "src"
    if src_dir.exists():
        (src_dir / "generated-data.json").write_text(
            json.dumps({"edl": edl_payload, "subtitles": subtitles}, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )

    return {
        "sourceDurationSec": edl_payload["sourceDurationSec"],
        "outputDurationSec": edl_payload["outputDurationSec"],
        "outputFrames": out_cursor_frames,
        "segmentsCount": len(edl_segs),
        "subtitlesCount": len(subtitles),
        "audioSha256": audio_sha,
        "cutAudioPath": str(wav_out),
        "phraseTimelinePath": str(project_dir / "phrase-timeline.json"),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="声明式按字剪气口与能量波谷切刀引擎")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_init = sub.add_parser("init-script", help="从词级 JSON 与术语表生成初始断句稿")
    p_init.add_argument("--tokens", type=Path, required=True)
    p_init.add_argument("--glossary", type=Path, default=None)
    p_init.add_argument("--out", type=Path, required=True)

    p_cut = sub.add_parser("cut", help="解析断句稿并执行能量波谷切刀与 Schema v2 时间表导出")
    p_cut.add_argument("--media", type=Path, required=True)
    p_cut.add_argument("--tokens", type=Path, required=True)
    p_cut.add_argument("--script", type=Path, required=True)
    p_cut.add_argument("--project", type=Path, required=True)
    p_cut.add_argument("--fps", type=int, default=30)

    args = parser.parse_args()
    if args.cmd == "init-script":
        toks = load_raw_tokens(args.tokens)
        gloss = load_glossary(args.glossary)
        text = generate_initial_script(toks, gloss)
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(text, encoding="utf-8")
        print(json.dumps({"status": "initialized", "tokens": len(toks), "script": str(args.out)}, ensure_ascii=False))
    elif args.cmd == "cut":
        toks = load_raw_tokens(args.tokens)
        rows, warnings = parse_dsl_script(args.script.read_text(encoding="utf-8"), toks)
        report = build_edl_and_outputs(args.media, toks, rows, args.project, fps=args.fps)
        report["warnings"] = warnings
        print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
