#!/usr/bin/env python3
"""五阶段质量证据闸门、视觉校验码审片、MIT 微音效合成与 FFT 音画同步工具（MIT Clean-Room）

子命令：
  1) check-input: 预检原片分辨率、帧率、音轨与 HLG/PQ HDR 色彩空间，可选 --to-sdr 转 BT.709 SDR
  2) verify-confirm: 校验 gate/user_confirmed_*.txt 用户原话（拦截第三人称伪造确认与拒绝词）
  3) sheet: 生成带随机 4 位 7段数码管视觉校验码的全片抽帧联系表 gate/qa_sheet.png 与 gate/review.md 模板
  4) verify-review: 校验 gate/review.md 填对 4 位视觉校验码、覆盖 6 项审查及超软阈值静止段台词依据
  5) av-sync: 多窗口 FFT 互相关检测并在超阈值时无损平移音轨自愈
  6) synth-sfx: 纯 numpy 本地合成 MIT 零版权微音效（pop / shutter / impact / whoosh / stamp）
"""
from __future__ import annotations

import argparse
import json
import math
import os
import re
import secrets
import shutil
import statistics
import subprocess
import sys
import tempfile
import wave
from pathlib import Path

import numpy as np

HDR_TRANSFERS = {"arib-std-b67", "smpte2084", "smpte428", "bt2020-10", "bt2020-12"}
HDR_PRIMARIES = {"bt2020"}

THIRD_PERSON_FORGERY_RE = re.compile(r"(用户|使用者|甲方|user|client).{0,6}(已|已经)?(确认|同意|通过|批准|approved|confirmed)", re.I)
REJECTION_RE = re.compile(r"(不行|不对|不确认|不通过|别导|先别|重剪|再改一版|还要改)")
GENERIC_HOLD_EXCUSE_RE = re.compile(r"^(节奏需要|画面合理|留白好看|正常停顿|没问题|符合预期|故意留白|设计如此)[。！!.\s]*$")

STATIC_SOFT_THRESHOLDS = {
    "behind-keyword": 8.0,
    "pip-graph": 7.0,
    "stage-overlay": 12.0,
}

REQUIRED_REVIEW_SECTIONS = ("版式与遮挡", "字号与字宽", "信息密度", "动效与静止段", "画质与色彩", "字幕安全")

DIGIT_GRIDS = {
    "0": ("111", "101", "101", "101", "111"),
    "1": ("010", "110", "010", "010", "111"),
    "2": ("111", "001", "111", "100", "111"),
    "3": ("111", "001", "111", "001", "111"),
    "4": ("101", "101", "111", "001", "001"),
    "5": ("111", "100", "111", "001", "111"),
    "6": ("111", "100", "111", "101", "111"),
    "7": ("111", "001", "001", "001", "001"),
    "8": ("111", "101", "111", "101", "111"),
    "9": ("111", "101", "111", "001", "111"),
}


def check_input_media(video_path: Path, to_sdr_out: Path | None = None) -> dict:
    res = subprocess.run(
        [
            "ffprobe", "-v", "error",
            "-show_entries", "format=duration,bit_rate:stream=codec_type,codec_name,width,height,r_frame_rate,pix_fmt,color_space,color_transfer,color_primaries,channels",
            "-of", "json", str(video_path),
        ],
        capture_output=True, text=True, check=True,
    )
    info = json.loads(res.stdout)
    streams = info.get("streams") or []
    v_st = next((s for s in streams if s.get("codec_type") == "video"), None)
    a_st = next((s for s in streams if s.get("codec_type") == "audio"), None)
    if not v_st:
        raise RuntimeError(f"输入文件不含视频流: {video_path}")

    transfer = (v_st.get("color_transfer") or "unknown").lower()
    primaries = (v_st.get("color_primaries") or "unknown").lower()
    cspace = (v_st.get("color_space") or "unknown").lower()
    is_hdr = transfer in HDR_TRANSFERS or primaries in HDR_PRIMARIES or cspace in {"bt2020nc", "bt2020c"}

    report = {
        "file": str(video_path),
        "durationSec": round(float((info.get("format") or {}).get("duration", 0.0)), 3),
        "width": v_st.get("width"),
        "height": v_st.get("height"),
        "fps": v_st.get("r_frame_rate"),
        "pixFmt": v_st.get("pix_fmt"),
        "colorTransfer": transfer,
        "colorPrimaries": primaries,
        "isHdr": is_hdr,
        "hasAudio": a_st is not None,
        "audioChannels": a_st.get("channels") if a_st else 0,
    }

    if to_sdr_out:
        to_sdr_out.parent.mkdir(parents=True, exist_ok=True)
        filters = [
            "zscale=t=linear:npl=100,format=gbrpf32le,zscale=p=bt709,tonemap=tonemap=hable:desat=0,zscale=t=bt709:m=bt709:r=tv,format=yuv420p",
            "colorspace=all=bt709:iall=bt2020:fast=1,format=yuv420p",
            "format=yuv420p",
        ]
        converted = False
        for vf in filters:
            cmd = [
                "ffmpeg", "-v", "error", "-y", "-i", str(video_path),
                "-vf", vf,
                "-c:v", "libx264", "-crf", "16", "-preset", "veryfast",
                "-x264-params", "colorprim=bt709:transfer=bt709:colormatrix=bt709",
                "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709",
                "-c:a", "aac", "-b:a", "256k", "-movflags", "+faststart", str(to_sdr_out),
            ]
            r = subprocess.run(cmd, capture_output=True, text=True)
            if r.returncode == 0 and to_sdr_out.exists():
                report["sdrOutput"] = str(to_sdr_out)
                converted = True
                break
        if not converted:
            raise RuntimeError("HDR 转 BT.709 SDR 失败")
    return report


def verify_user_confirmation(confirm_file: Path) -> dict:
    if not confirm_file.exists():
        raise ValueError(f"缺少用户确认记录文件: {confirm_file}")
    text = confirm_file.read_text(encoding="utf-8").strip()
    if len(text) < 2:
        raise ValueError("用户确认文件为空")
    if REJECTION_RE.search(text):
        raise ValueError(f"确认文件包含否定/修改指令，不能放行: 「{text}」")

    is_full_auto = text.upper().startswith("FULL_AUTO:")
    body = text.split(":", 1)[1].strip() if is_full_auto else text
    if is_full_auto and len(body) < 4:
        raise ValueError("FULL_AUTO: 后面必须附上用户授权全自动的原话")
    if not is_full_auto and THIRD_PERSON_FORGERY_RE.search(body):
        raise ValueError(f"检测到疑似第三人称代写确认（「{text}」）；必须记录用户本人原话")
    return {"status": "confirmed", "mode": "full_auto" if is_full_auto else "explicit", "quote": text}


def _drawbox_badge_filter(code: str, cell: int = 4, margin: int = 10) -> str:
    dw = 3 * cell
    gap = cell
    pad = cell * 2
    tw = len(code) * dw + (len(code) - 1) * gap + pad * 2
    th = 5 * cell + pad * 2
    ops = [f"drawbox=x=iw-{tw + margin}:y={margin}:w={tw}:h={th}:color=black@0.88:t=fill"]
    for idx, ch in enumerate(code):
        ox = tw + margin - pad - idx * (dw + gap)
        for r_i, row in enumerate(DIGIT_GRIDS[ch]):
            for c_i, bit in enumerate(row):
                if bit == "1":
                    ops.append(f"drawbox=x=iw-{ox - c_i * cell}:y={margin + pad + r_i * cell}:w={cell}:h={cell}:color=#F5C451@0.98:t=fill")
    return ",".join(ops)


def generate_qa_sheet(video_path: Path, project_dir: Path, step_sec: float = 2.0) -> dict:
    gate_dir = project_dir / "gate"
    gate_dir.mkdir(parents=True, exist_ok=True)

    res = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "default=noprint_wrappers=1:nokey=1", str(video_path)],
        capture_output=True, text=True, check=True,
    )
    dur = max(0.5, float(res.stdout.strip()))
    n_frames = max(1, math.ceil(dur / step_sec))
    cols = 6
    rows = max(1, math.ceil(n_frames / cols))

    code = f"{secrets.randbelow(9000) + 1000:04d}"
    badge = _drawbox_badge_filter(code)
    sheet_path = gate_dir / "qa_sheet.png"
    vf = f"fps=1/{step_sec},scale=270:-1,tile={cols}x{rows}:padding=4:color=#111318,{badge}"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(video_path), "-vf", vf, "-frames:v", "1", str(sheet_path)], check=True)

    (gate_dir / ".visual_token.json").write_text(
        json.dumps({"code": code, "video": video_path.name, "stepSec": step_sec}, ensure_ascii=False),
        encoding="utf-8",
    )

    review_path = gate_dir / "review.md"
    if not review_path.exists():
        template = (
            "# 包装抽帧审片记录\n\n"
            "视觉校验码：（实际查看 gate/qa_sheet.png 右上角填写 4 位数字）\n\n"
            "## 六项核查\n"
            "- 版式与遮挡：\n"
            "- 字号与字宽：\n"
            "- 信息密度：\n"
            "- 动效与静止段：\n"
            "- 画质与色彩：\n"
            "- 字幕安全：\n\n"
            "## 静止段说明（若无超阈值静止段写「无」）\n"
            "无\n"
        )
        review_path.write_text(template, encoding="utf-8")

    return {"sheet": str(sheet_path), "framesGrid": f"{cols}x{rows}", "reviewTemplate": str(review_path)}


def verify_qa_review(project_dir: Path, mode: str = "behind-keyword", static_holds_sec: list[float] | None = None) -> dict:
    gate_dir = project_dir / "gate"
    token_file = gate_dir / ".visual_token.json"
    review_file = gate_dir / "review.md"
    if not token_file.exists() or not review_file.exists():
        raise ValueError("缺少 gate/.visual_token.json 或 gate/review.md，请先运行 sheet 生成抽帧联系表")

    expected_code = str(json.loads(token_file.read_text(encoding="utf-8"))["code"]).strip()
    text = review_file.read_text(encoding="utf-8")

    m_code = re.search(r"视觉校验码\s*[：:]\s*([0-9]{4})\b", text)
    if not m_code:
        raise ValueError("review.md 未填写 4 位『视觉校验码：XXXX』（须查看 gate/qa_sheet.png 右上角）")
    if m_code.group(1) != expected_code:
        raise ValueError(f"视觉校验码不匹配：填写的 {m_code.group(1)} 与 qa_sheet.png 不符")

    for sec_name in REQUIRED_REVIEW_SECTIONS:
        m_sec = re.search(rf"{re.escape(sec_name)}\s*[：:]\s*(.+)", text)
        if not m_sec or len(m_sec.group(1).strip()) < 4:
            raise ValueError(f"review.md 中『{sec_name}』未填写具体核查结论（至少 4 个字）")

    soft_limit = STATIC_SOFT_THRESHOLDS.get(mode, 8.0)
    over_holds = [h for h in (static_holds_sec or []) if h > soft_limit]
    if over_holds:
        m_hold = re.search(r"##\s*静止段说明[^\n]*\n([\s\S]+)", text)
        hold_body = (m_hold.group(1).strip() if m_hold else "")
        if not hold_body or hold_body == "无" or GENERIC_HOLD_EXCUSE_RE.match(hold_body):
            raise ValueError(
                f"存在超过 {soft_limit:g}s 软阈值的连续静止段 ({over_holds}s)，必须在『## 静止段说明』中引用对应字幕原话说明停顿理由"
            )
        if "「" not in hold_body and "“" not in hold_body and '"' not in hold_body:
            raise ValueError("静止段说明必须用引号引用该时段的字幕原话作为留白依据")

    return {"status": "review_passed", "mode": mode, "visualCodeVerified": True}


def av_sync_check_and_fix(target_mp4: Path, ref_media: Path, threshold_ms: float = 12.0, fix: bool = False) -> dict:
    rate = 8000

    def _dur(p: Path) -> float:
        out = subprocess.run(
            ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "default=noprint_wrappers=1:nokey=1", str(p)],
            capture_output=True, text=True, check=True,
        ).stdout.strip()
        return float(out)

    def _pcm(p: Path, st: float, ln: float) -> np.ndarray:
        raw = subprocess.run(
            ["ffmpeg", "-v", "error", "-ss", f"{st:.4f}", "-t", f"{ln:.4f}", "-i", str(p), "-map", "0:a:0", "-ac", "1", "-ar", str(rate), "-f", "f32le", "-"],
            capture_output=True, check=True,
        ).stdout
        return np.frombuffer(raw, dtype=np.float32)

    def _measure(tgt: Path) -> dict:
        total = min(_dur(tgt), _dur(ref_media))
        win = min(10.0, max(1.0, total * 0.45))
        starts = [0.0] if total <= win + 0.2 else [max(0.0, (total - win) * r) for r in (0.15, 0.50, 0.85)]
        lags = []
        for s in starts:
            a = _pcm(ref_media, s, min(win, total - s)).astype(np.float64)
            b = _pcm(tgt, s, min(win, total - s)).astype(np.float64)
            n = min(len(a), len(b))
            if n < int(rate * 0.8) or np.std(a[:n]) < 1e-4 or np.std(b[:n]) < 1e-4:
                continue
            a = a[:n] - np.mean(a[:n])
            b = b[:n] - np.mean(b[:n])
            fft_n = 1 << (2 * n - 1).bit_length()
            corr = np.fft.irfft(np.fft.rfft(b, fft_n) * np.conj(np.fft.rfft(a, fft_n)), fft_n)
            max_lag = min(int(0.28 * rate), n - 1)
            cand_lags = np.concatenate([np.arange(0, max_lag + 1), np.arange(-max_lag, 0)])
            cand_vals = np.concatenate([corr[: max_lag + 1], corr[-max_lag:]])
            lags.append(float(cand_lags[int(np.argmax(cand_vals))] / rate))
        if not lags:
            raise RuntimeError("音频过短或静音，无法计算互相关偏移")
        if len(lags) > 1 and (max(lags) - min(lags)) > 0.025:
            raise RuntimeError(f"多窗口偏移不一致: {[round(x * 1000, 1) for x in lags]} ms")
        med = float(statistics.median(lags))
        return {"offsetMs": round(med * 1000.0, 2), "offsetSec": med}

    cur = _measure(target_mp4)
    if abs(cur["offsetMs"]) <= threshold_ms:
        return {**cur, "status": "in_sync", "fixed": False}
    if not fix:
        return {**cur, "status": "out_of_sync", "fixed": False}

    dur = _dur(target_mp4)
    if cur["offsetSec"] > 0:
        af = f"atrim=start={cur['offsetSec']:.5f},asetpts=PTS-STARTPTS,apad"
    else:
        af = f"adelay={round(abs(cur['offsetSec']) * 1000.0)}:all=1,apad"

    fd, tmp_name = tempfile.mkstemp(suffix=target_mp4.suffix, dir=str(target_mp4.parent))
    os.close(fd)
    tmp_p = Path(tmp_name)
    try:
        subprocess.run(
            [
                "ffmpeg", "-v", "error", "-y", "-i", str(target_mp4),
                "-map", "0:v:0", "-map", "0:a:0", "-c:v", "copy",
                "-af", af, "-t", f"{dur:.6f}", "-c:a", "aac", "-b:a", "256k", "-movflags", "+faststart", str(tmp_p),
            ],
            check=True,
        )
        after = _measure(tmp_p)
        if abs(after["offsetMs"]) > threshold_ms:
            raise RuntimeError(f"修正后复测仍偏移 {after['offsetMs']} ms")
        shutil.copymode(target_mp4, tmp_p)
        os.replace(tmp_p, target_mp4)
        return {"beforeOffsetMs": cur["offsetMs"], "afterOffsetMs": after["offsetMs"], "status": "fixed", "fixed": True}
    finally:
        if tmp_p.exists():
            tmp_p.unlink()


def synthesize_mit_sfx(out_dir: Path, rate: int = 44100) -> dict:
    """用纯数学波形合成 5 个干净的 MIT 授权包装微音效，避免捆绑任何受限第三方音效文件。"""
    out_dir.mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(20261207)

    def _save(name: str, sig: np.ndarray) -> str:
        peak = float(np.max(np.abs(sig))) if len(sig) else 1.0
        normed = sig / max(peak, 1e-6) * 0.72
        pcm = np.clip(np.round(normed * 32767.0), -32768, 32767).astype(np.int16)
        p = out_dir / f"{name}.wav"
        with wave.open(str(p), "wb") as wf:
            wf.setnchannels(1)
            wf.setsampwidth(2)
            wf.setframerate(rate)
            wf.writeframes(pcm.tobytes())
        return str(p)

    # 1) pop: 标签与胶囊轻弹音 (90ms 快速扫频正弦)
    t_pop = np.linspace(0, 0.09, int(rate * 0.09), endpoint=False)
    pop = np.sin(2 * np.pi * (520 + 480 * np.exp(-t_pop * 42)) * t_pop) * np.exp(-t_pop * 34)

    # 2) shutter: 证据图卡落位机械快门 (140ms 双脉冲带通噪声)
    t_sh = np.linspace(0, 0.14, int(rate * 0.14), endpoint=False)
    noise_sh = rng.normal(0, 1, len(t_sh))
    shutter = noise_sh * (np.exp(-t_sh * 75) + 0.65 * np.exp(-np.maximum(0, t_sh - 0.045) * 90) * (t_sh >= 0.045))

    # 3) impact: 人后判断大字低频沉稳落点 (320ms 低频下潜 + 瞬态击打)
    t_im = np.linspace(0, 0.32, int(rate * 0.32), endpoint=False)
    impact = (np.sin(2 * np.pi * (115 * np.exp(-t_im * 6.5) + 42) * t_im) * np.exp(-t_im * 8.5)
              + 0.35 * rng.normal(0, 1, len(t_im)) * np.exp(-t_im * 65))

    # 4) whoosh: 镜头推拉摇转场风声 (260ms 包络调制滤波噪声)
    t_wh = np.linspace(0, 0.26, int(rate * 0.26), endpoint=False)
    raw_wh = rng.normal(0, 1, len(t_wh))
    kernel = np.hanning(31)
    kernel /= kernel.sum()
    whoosh = np.convolve(raw_wh, kernel, mode="same") * (np.sin(np.pi * t_wh / 0.26) ** 1.8)

    # 5) stamp: 判断印章落印声 (180ms 中低频短促共振)
    t_st = np.linspace(0, 0.18, int(rate * 0.18), endpoint=False)
    stamp = (np.sin(2 * np.pi * 190 * t_st) + 0.5 * np.sin(2 * np.pi * 345 * t_st)) * np.exp(-t_st * 26)

    created = {
        k: _save(k, v)
        for k, v in (("pop", pop), ("shutter", shutter), ("impact", impact), ("whoosh", whoosh), ("stamp", stamp))
    }
    return {"status": "synthesized", "files": created}


def main() -> None:
    parser = argparse.ArgumentParser(description="真人口播竖屏包装五阶段证据闸门与同步工具")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_in = sub.add_parser("check-input", help="预检原片色彩空间（HDR/SDR）、帧率与音轨")
    p_in.add_argument("video", type=Path)
    p_in.add_argument("--to-sdr", type=Path, default=None)

    p_cf = sub.add_parser("verify-confirm", help="核验用户确认原话记录，拦截伪造第三人称确认")
    p_cf.add_argument("file", type=Path)

    p_sh = sub.add_parser("sheet", help="生成叠印 4 位随机视觉校验码的全片抽帧联系表")
    p_sh.add_argument("--video", type=Path, required=True)
    p_sh.add_argument("--project", type=Path, required=True)
    p_sh.add_argument("--step", type=float, default=2.0)

    p_rv = sub.add_parser("verify-review", help="校验 review.md 视觉校验码、6 项审查与静止段理由")
    p_rv.add_argument("--project", type=Path, required=True)
    p_rv.add_argument("--mode", choices=["behind-keyword", "pip-graph", "stage-overlay"], default="behind-keyword")
    p_rv.add_argument("--holds", type=str, default="", help="可选：逗号分隔的实测静止段秒数，如 5.2,9.4")

    p_av = sub.add_parser("av-sync", help="FFT 互相关检测并可选 --fix 无损修正成片音画偏移")
    p_av.add_argument("--target", type=Path, required=True)
    p_av.add_argument("--reference", type=Path, required=True)
    p_av.add_argument("--threshold-ms", type=float, default=12.0)
    p_av.add_argument("--fix", action="store_true")

    p_sfx = sub.add_parser("synth-sfx", help="在工程 public/sfx 生成 MIT 零版权合成微音效")
    p_sfx.add_argument("--out", type=Path, required=True)

    args = parser.parse_args()
    try:
        if args.cmd == "check-input":
            print(json.dumps(check_input_media(args.video, args.to_sdr), ensure_ascii=False, indent=2))
        elif args.cmd == "verify-confirm":
            print(json.dumps(verify_user_confirmation(args.file), ensure_ascii=False, indent=2))
        elif args.cmd == "sheet":
            print(json.dumps(generate_qa_sheet(args.video, args.project, step_sec=args.step), ensure_ascii=False, indent=2))
        elif args.cmd == "verify-review":
            holds = [float(x) for x in args.holds.split(",") if x.strip()] if args.holds else []
            print(json.dumps(verify_qa_review(args.project, mode=args.mode, static_holds_sec=holds), ensure_ascii=False, indent=2))
        elif args.cmd == "av-sync":
            res = av_sync_check_and_fix(args.target, args.reference, args.threshold_ms, fix=args.fix)
            print(json.dumps(res, ensure_ascii=False, indent=2))
            if res["status"] == "out_of_sync":
                sys.exit(1)
        elif args.cmd == "synth-sfx":
            print(json.dumps(synthesize_mit_sfx(args.out), ensure_ascii=False, indent=2))
    except Exception as exc:
        print(f"Gate check failed: {exc}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
