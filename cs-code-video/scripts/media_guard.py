#!/usr/bin/env python3
"""视频色彩空间（HDR→SDR）预检与 FFT 互相关音画偏移测量/无损自愈工具（MIT）

用法：
  # 1) 检查实拍素材是否为 HLG/PQ HDR，按需一键转 BT.709 SDR（防止 Web/Remotion 透明层发灰）
  python3 scripts/media_guard.py probe-hdr input.mov [--to-sdr input_sdr.mp4]

  # 2) 测量渲染成片相对参考母版音轨的毫秒级偏移（默认阈值 12ms），加 --fix 无损平移音轨自愈
  python3 scripts/media_guard.py av-sync out/final.mp4 audio/mix.wav [--threshold-ms 12] [--fix]
"""
from __future__ import annotations

import argparse
import json
import os
import platform
import shutil
import statistics
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np

HDR_TRANSFERS = {"arib-std-b67", "smpte2084", "smpte428", "bt2020-10", "bt2020-12"}
HDR_PRIMARIES = {"bt2020"}
SAMPLE_RATE = 8000
MAX_SEARCH_LAG_S = 0.30


def probe_video_color(video_path: Path) -> dict:
    cmd = [
        "ffprobe", "-v", "error", "-select_streams", "v:0",
        "-show_entries", "stream=codec_name,width,height,pix_fmt,color_space,color_transfer,color_primaries",
        "-of", "json", str(video_path),
    ]
    res = subprocess.run(cmd, capture_output=True, text=True, check=True)
    streams = json.loads(res.stdout).get("streams") or []
    if not streams:
        raise RuntimeError(f"未找到视频流: {video_path}")
    st = streams[0]
    transfer = (st.get("color_transfer") or "unknown").lower()
    primaries = (st.get("color_primaries") or "unknown").lower()
    color_space = (st.get("color_space") or "unknown").lower()
    is_hdr = (
        transfer in HDR_TRANSFERS
        or primaries in HDR_PRIMARIES
        or color_space in {"bt2020nc", "bt2020c"}
    )
    return {
        "file": str(video_path),
        "width": st.get("width"),
        "height": st.get("height"),
        "pix_fmt": st.get("pix_fmt"),
        "color_space": color_space,
        "color_transfer": transfer,
        "color_primaries": primaries,
        "is_hdr": is_hdr,
    }


def convert_hdr_to_sdr(src: Path, dst: Path) -> dict:
    dst.parent.mkdir(parents=True, exist_ok=True)
    # 优先尝试 FFmpeg zscale/tonemap；若当前 ffmpeg 未编译 zscale，则在 macOS 回退 videotoolbox/colorspace 或标准滤镜
    filters_to_try = [
        "zscale=t=linear:npl=100,format=gbrpf32le,zscale=p=bt709,tonemap=tonemap=hable:desat=0,zscale=t=bt709:m=bt709:r=tv,format=yuv420p",
        "colorspace=all=bt709:iall=bt2020:fast=1,format=yuv420p",
        "format=yuv420p",
    ]
    last_err = ""
    used_filter = ""
    for vf in filters_to_try:
        cmd = [
            "ffmpeg", "-v", "error", "-y", "-i", str(src),
            "-vf", vf,
            "-c:v", "libx264", "-crf", "16", "-preset", "veryfast",
            "-x264-params", "colorprim=bt709:transfer=bt709:colormatrix=bt709",
            "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709",
            "-c:a", "aac", "-b:a", "256k", "-movflags", "+faststart",
            str(dst),
        ]
        res = subprocess.run(cmd, capture_output=True, text=True)
        if res.returncode == 0 and dst.exists():
            used_filter = vf.split(",", 1)[0]
            break
        last_err = res.stderr.strip()
    if not used_filter:
        raise RuntimeError(f"HDR 转 SDR 失败 ({platform.system()}): {last_err}")
    after = probe_video_color(dst)
    return {"converted": str(dst), "method": used_filter, "after": after}


def probe_duration_s(media_path: Path) -> float:
    res = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "default=noprint_wrappers=1:nokey=1", str(media_path)],
        capture_output=True, text=True, check=True,
    )
    return float(res.stdout.strip())


def extract_mono_pcm(media_path: Path, start_s: float, length_s: float, rate: int = SAMPLE_RATE) -> np.ndarray:
    cmd = [
        "ffmpeg", "-v", "error",
        "-ss", f"{start_s:.4f}", "-t", f"{length_s:.4f}",
        "-i", str(media_path), "-map", "0:a:0",
        "-ac", "1", "-ar", str(rate), "-f", "f32le", "-",
    ]
    raw = subprocess.run(cmd, capture_output=True, check=True).stdout
    return np.frombuffer(raw, dtype=np.float32)


def window_offset_s(target_media: Path, ref_media: Path, start_s: float, length_s: float) -> float | None:
    ref = extract_mono_pcm(ref_media, start_s, length_s)
    tgt = extract_mono_pcm(target_media, start_s, length_s)
    n = min(len(ref), len(tgt))
    if n < int(SAMPLE_RATE * 0.8):
        return None
    ref = ref[:n].astype(np.float64)
    tgt = tgt[:n].astype(np.float64)
    if np.std(ref) < 1e-4 or np.std(tgt) < 1e-4:
        return None
    ref -= np.mean(ref)
    tgt -= np.mean(tgt)

    fft_n = 1 << (2 * n - 1).bit_length()
    corr = np.fft.irfft(np.fft.rfft(tgt, fft_n) * np.conj(np.fft.rfft(ref, fft_n)), fft_n)
    max_lag = min(int(MAX_SEARCH_LAG_S * SAMPLE_RATE), n - 1)
    pos_lags = np.arange(0, max_lag + 1)
    neg_lags = np.arange(-max_lag, 0)
    lags = np.concatenate([pos_lags, neg_lags])
    vals = np.concatenate([corr[: max_lag + 1], corr[-max_lag:]])
    best_idx = int(np.argmax(vals))
    return float(lags[best_idx] / SAMPLE_RATE)


def measure_av_offset_s(target_media: Path, ref_media: Path) -> dict:
    total = min(probe_duration_s(target_media), probe_duration_s(ref_media))
    win = min(10.0, max(1.0, total * 0.45))
    anchors = [0.0] if total <= win + 0.2 else [max(0.0, (total - win) * r) for r in (0.15, 0.50, 0.85)]

    offsets = []
    for st in anchors:
        off = window_offset_s(target_media, ref_media, st, min(win, total - st))
        if off is not None:
            offsets.append(off)
    if not offsets:
        raise RuntimeError("音频过短或接近静音，无法测量互相关音画偏移。")
    spread = max(offsets) - min(offsets)
    if len(offsets) > 1 and spread > 0.025:
        raise RuntimeError(f"多窗口偏移不一致 ({[round(x * 1000, 1) for x in offsets]} ms)，疑似变速或剪辑不同源，拒绝自动修正。")
    median_s = float(statistics.median(offsets))
    return {
        "offset_ms": round(median_s * 1000.0, 2),
        "offset_s": median_s,
        "windows_ms": [round(x * 1000.0, 2) for x in offsets],
    }


def fix_av_offset_inplace(target_mp4: Path, ref_media: Path, threshold_ms: float = 12.0) -> dict:
    info = measure_av_offset_s(target_mp4, ref_media)
    offset_s = info["offset_s"]
    if abs(info["offset_ms"]) <= threshold_ms:
        return {**info, "status": "in_sync", "fixed": False}

    dur = probe_duration_s(target_mp4)
    if offset_s > 0:
        # 成片音频偏晚（Remotion 常见 +35~45ms）：裁掉音轨开头静音并补齐尾部
        af = f"atrim=start={offset_s:.5f},asetpts=PTS-STARTPTS,apad"
    else:
        # 成片音频偏早：在音轨前垫入对应毫秒静音
        delay_ms = round(abs(offset_s) * 1000.0)
        af = f"adelay={delay_ms}:all=1,apad"

    fd, tmp_name = tempfile.mkstemp(suffix=target_mp4.suffix, dir=str(target_mp4.parent))
    os.close(fd)
    tmp_path = Path(tmp_name)
    try:
        subprocess.run(
            [
                "ffmpeg", "-v", "error", "-y", "-i", str(target_mp4),
                "-map", "0:v:0", "-map", "0:a:0",
                "-c:v", "copy", "-af", af, "-t", f"{dur:.6f}",
                "-c:a", "aac", "-b:a", "256k", "-movflags", "+faststart",
                str(tmp_path),
            ],
            check=True,
        )
        verify = measure_av_offset_s(tmp_path, ref_media)
        if abs(verify["offset_ms"]) > threshold_ms:
            raise RuntimeError(f"修正后复测仍偏移 {verify['offset_ms']} ms（阈值 {threshold_ms} ms），未覆盖原文件。")
        shutil.copymode(target_mp4, tmp_path)
        os.replace(tmp_path, target_mp4)
        return {
            "before_offset_ms": info["offset_ms"],
            "after_offset_ms": verify["offset_ms"],
            "status": "fixed",
            "fixed": True,
        }
    finally:
        if tmp_path.exists():
            tmp_path.unlink()


def main() -> None:
    parser = argparse.ArgumentParser(description="HDR 色彩空间预检与 FFT 音画同步自愈工具")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_hdr = sub.add_parser("probe-hdr", help="检测视频 HDR 色彩传输函数并可选转 BT.709 SDR")
    p_hdr.add_argument("video", type=Path)
    p_hdr.add_argument("--to-sdr", type=Path, default=None)

    p_sync = sub.add_parser("av-sync", help="FFT 互相关测量成片与参考音频毫秒偏移，支持 --fix 无损平移修正")
    p_sync.add_argument("target", type=Path)
    p_sync.add_argument("reference", type=Path)
    p_sync.add_argument("--threshold-ms", type=float, default=12.0)
    p_sync.add_argument("--fix", action="store_true")

    args = parser.parse_args()
    if args.cmd == "probe-hdr":
        report = probe_video_color(args.video)
        if args.to_sdr:
            report["sdr_conversion"] = convert_hdr_to_sdr(args.video, args.to_sdr)
        print(json.dumps(report, ensure_ascii=False, indent=2))
    elif args.cmd == "av-sync":
        if args.fix:
            res = fix_av_offset_inplace(args.target, args.reference, args.threshold_ms)
        else:
            res = measure_av_offset_s(args.target, args.reference)
            res["status"] = "in_sync" if abs(res["offset_ms"]) <= args.threshold_ms else "out_of_sync"
        print(json.dumps(res, ensure_ascii=False, indent=2))
        if res["status"] == "out_of_sync":
            sys.exit(1)


if __name__ == "__main__":
    main()
