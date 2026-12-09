#!/usr/bin/env python3
"""竖屏真人口播几何视觉引擎：人脸轨迹防抖圆窗 + 人物分割遮罩头顶大字排版（MIT Clean-Room）

子命令：
  1) track-face: 锁定主讲人人脸轨迹，输出中值去跳点 + 0.6s 居中平滑后的 face-track.json
     python3 vision_layout.py track-face --video public/aroll.mp4 --out src/face-track.json [--detections raw_faces.json]

  2) segment-person: (macOS Vision) 提取人物分割透明层 VP9 WebM，零外部大模型权重下载
     python3 vision_layout.py segment-person --video public/aroll.mp4 --out public/person_matte.webm

  3) place-behind-keywords: 根据人物分割遮罩实测时段内头顶 5% 分位高度，自动计算人后大字安全 Y 坐标（头最多挡 18%）
     python3 vision_layout.py place-behind-keywords --project ./project --spec _work/behind-keywords.json [--matte public/person_matte.webm]
"""
from __future__ import annotations

import argparse
import json
import platform
import shutil
import statistics
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np

SWIFT_FACE_DETECTOR = r"""
import Foundation
import Vision
import AppKit

let dirPath = CommandLine.arguments[1]
let fm = FileManager.default
let files = (try? fm.contentsOfDirectory(atPath: dirPath))?.filter { $0.hasSuffix(".jpg") }.sorted() ?? []
for name in files {
    let full = (dirPath as NSString).appendingPathComponent(name)
    guard let img = NSImage(contentsOfFile: full),
          let cg = img.cgImage(forProposedRect: nil, context: nil, hints: nil) else {
        print("{\"file\":\"\(name)\",\"faces\":[]}")
        continue
    }
    let req = VNDetectFaceRectanglesRequest()
    let handler = VNImageRequestHandler(cgImage: cg, options: [:])
    try? handler.perform([req])
    var out: [[Double]] = []
    for obs in (req.results ?? []) {
        let b = obs.boundingBox
        let cx = Double(b.origin.x + b.size.width / 2.0)
        let cy = Double(1.0 - (b.origin.y + b.size.height / 2.0))
        out.append([cx, cy, Double(b.size.width), Double(b.size.height)])
    }
    let data = try! JSONSerialization.data(withJSONObject: ["file": name, "faces": out])
    print(String(data: data, encoding: .utf8)!)
}
"""

SWIFT_PERSON_SEGMENTER = r"""
import Foundation
import Vision
import AppKit
import CoreImage

let inDir = CommandLine.arguments[1]
let outDir = CommandLine.arguments[2]
let fm = FileManager.default
let ctx = CIContext()
let files = (try? fm.contentsOfDirectory(atPath: inDir))?.filter { $0.hasSuffix(".png") }.sorted() ?? []

let req = VNGeneratePersonSegmentationRequest()
req.qualityLevel = .balanced
req.outputPixelFormat = kCVPixelFormatType_OneComponent8

for name in files {
    let srcPath = (inDir as NSString).appendingPathComponent(name)
    let dstPath = (outDir as NSString).appendingPathComponent(name)
    guard let srcImg = CIImage(contentsOf: URL(fileURLWithPath: srcPath)) else { continue }
    let handler = VNImageRequestHandler(ciImage: srcImg, options: [:])
    try? handler.perform([req])
    guard let maskBuf = req.results?.first?.pixelBuffer else { continue }
    var maskCI = CIImage(cvPixelBuffer: maskBuf)
    let sx = srcImg.extent.width / maskCI.extent.width
    let sy = srcImg.extent.height / maskCI.extent.height
    maskCI = maskCI.transformed(by: CGAffineTransform(scaleX: sx, y: sy))
    let clearBg = CIImage(color: .clear).cropped(to: srcImg.extent)
    let blended = srcImg.applyingFilter("CIBlendWithMask", parameters: [
        kCIInputBackgroundImageKey: clearBg,
        kCIInputMaskImageKey: maskCI
    ])
    if let cg = ctx.createCGImage(blended, from: srcImg.extent) {
        let rep = NSBitmapImageRep(cgImage: cg)
        if let png = rep.representation(using: .png, properties: [:]) {
            try? png.write(to: URL(fileURLWithPath: dstPath))
        }
    }
}
"""


def smooth_speaker_track(
    frame_detections: list[list[list[float]]],
    fps: float = 10.0,
    smooth_sec: float = 0.6,
    canvas_w: int = 1080,
    canvas_h: int = 1920,
) -> dict:
    """从逐帧归一化人脸框 [[cx, cy, w, h], ...] 锁定主讲人并做插值+中值去跳点+居中滑动平均。"""
    largest_per_frame = [max(faces, key=lambda b: b[3]) for faces in frame_detections if faces]
    if not largest_per_frame:
        raise ValueError("未在任何帧检测到人脸，无法建立圆窗跟踪轨迹")

    anchor = [statistics.median(b[i] for b in largest_per_frame) for i in range(4)]
    prev = anchor[:]
    xs: list[float | None] = []
    ys: list[float | None] = []
    hs: list[float | None] = []
    missed = 0

    for faces in frame_detections:
        chosen = None
        if faces:
            ranked = sorted(
                faces,
                key=lambda b: abs(b[0] - prev[0]) + abs(b[1] - prev[1]) + 0.5 * abs(b[3] - prev[3]),
            )
            cand = ranked[0]
            dist = abs(cand[0] - prev[0]) + abs(cand[1] - prev[1]) + 0.5 * abs(cand[3] - prev[3])
            # 多人画面拒绝突变 >12% 的干扰脸；单人画面且尺寸接近允许跳切位移
            if dist < 0.12 or (len(faces) == 1 and abs(cand[3] - prev[3]) < 0.42 * prev[3]):
                chosen = cand
        if chosen is not None:
            prev = chosen
            xs.append(chosen[0] * canvas_w)
            ys.append(chosen[1] * canvas_h)
            hs.append(chosen[3] * canvas_h)
        else:
            missed += 1
            xs.append(None)
            ys.append(None)
            hs.append(None)

    def _interp(arr: list[float | None]) -> list[float]:
        valid = [i for i, val in enumerate(arr) if val is not None]
        res = [0.0] * len(arr)
        for i, val in enumerate(arr):
            if val is not None:
                res[i] = float(val)
            else:
                lo = max((j for j in valid if j < i), default=None)
                hi = min((j for j in valid if j > i), default=None)
                if lo is None:
                    res[i] = float(arr[hi])  # type: ignore[arg-type]
                elif hi is None:
                    res[i] = float(arr[lo])  # type: ignore[arg-type]
                else:
                    ratio = (i - lo) / float(hi - lo)
                    res[i] = float(arr[lo]) + (float(arr[hi]) - float(arr[lo])) * ratio  # type: ignore[arg-type]
        return res

    def _median_filter(arr: list[float], half_w: int = 2) -> list[float]:
        return [float(statistics.median(arr[max(0, i - half_w) : i + half_w + 1])) for i in range(len(arr))]

    def _moving_avg(arr: list[float], half_w: int) -> list[float]:
        return [float(sum(arr[max(0, i - half_w) : i + half_w + 1]) / len(arr[max(0, i - half_w) : i + half_w + 1])) for i in range(len(arr))]

    win = max(1, round(smooth_sec * fps / 2.0))
    fx = [round(v, 1) for v in _moving_avg(_median_filter(_interp(xs)), win)]
    fy = [round(v, 1) for v in _moving_avg(_median_filter(_interp(ys)), win)]
    fh = [round(v, 1) for v in _moving_avg(_median_filter(_interp(hs)), win)]
    return {
        "fps": fps,
        "width": canvas_w,
        "height": canvas_h,
        "frames": len(frame_detections),
        "missedFrames": missed,
        "missRatio": round(missed / max(1, len(frame_detections)), 3),
        "x": fx,
        "y": fy,
        "faceHeight": fh,
    }


def run_macos_face_detection(video_path: Path, fps: float = 10.0) -> list[list[list[float]]]:
    if platform.system() != "Darwin" or not shutil.which("swiftc"):
        raise RuntimeError("当前环境非 macOS 或未安装 swiftc；可通过 --detections 传入预检人脸框 JSON")
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        frames_dir = root / "frames"
        frames_dir.mkdir()
        subprocess.run(
            ["ffmpeg", "-v", "error", "-i", str(video_path), "-vf", f"fps={fps},scale=540:960", "-q:v", "4", str(frames_dir / "%06d.jpg")],
            check=True,
        )
        swift_src = root / "detect_faces.swift"
        swift_bin = root / "detect_faces"
        swift_src.write_text(SWIFT_FACE_DETECTOR, encoding="utf-8")
        subprocess.run(["swiftc", "-O", str(swift_src), "-o", str(swift_bin)], check=True)
        out = subprocess.run([str(swift_bin), str(frames_dir)], capture_output=True, text=True, check=True).stdout
        return [json.loads(line)["faces"] for line in out.splitlines() if line.strip()]


def run_macos_person_segmentation(video_path: Path, out_webm: Path, fps: int = 30) -> dict:
    if platform.system() != "Darwin" or not shutil.which("swiftc"):
        raise RuntimeError("人物前景分割依赖 macOS Vision 与 swiftc")
    out_webm.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        in_dir = root / "in_png"
        out_dir = root / "out_png"
        in_dir.mkdir()
        out_dir.mkdir()
        subprocess.run(
            ["ffmpeg", "-v", "error", "-i", str(video_path), "-vf", f"fps={fps},scale=720:1280", str(in_dir / "%06d.png")],
            check=True,
        )
        swift_src = root / "seg_person.swift"
        swift_bin = root / "seg_person"
        swift_src.write_text(SWIFT_PERSON_SEGMENTER, encoding="utf-8")
        subprocess.run(["swiftc", "-O", str(swift_src), "-o", str(swift_bin)], check=True)
        subprocess.run([str(swift_bin), str(in_dir), str(out_dir)], check=True)
        subprocess.run(
            [
                "ffmpeg", "-v", "error", "-y", "-framerate", str(fps),
                "-i", str(out_dir / "%06d.png"),
                "-c:v", "libvpx-vp9", "-pix_fmt", "yuva420p", "-b:v", "2M", "-auto-alt-ref", "0",
                str(out_webm),
            ],
            check=True,
        )
    return {"status": "segmented", "output": str(out_webm)}


def compute_head_top_from_alpha_frames(
    alpha_frames: np.ndarray,
    x0_norm: float,
    x1_norm: float,
    canvas_h: int = 1920,
    solid_rows_required: int = 8,
) -> float:
    """从形状为 (T, H, W) 的 uint8 Alpha 遮罩序列中测量文字横向区间内的头顶 5% 分位像素高度。"""
    if alpha_frames.ndim != 3 or len(alpha_frames) == 0:
        return 760.0
    _, h, w = alpha_frames.shape
    c0 = max(0, min(w - 1, int(round(x0_norm * w))))
    c1 = max(c0 + 1, min(w, int(round(x1_norm * w))))
    scale_y = canvas_h / float(h)
    min_row_pixels = max(6, int((c1 - c0) * 0.06))

    tops: list[float] = []
    kernel = np.ones(solid_rows_required, dtype=np.int32)
    for frame in alpha_frames[:, :, c0:c1]:
        # 跳过 VP9 跳读可能出现的全白无效透明帧
        if float((frame > 128).mean()) > 0.97:
            continue
        row_solid = ((frame > 128).sum(axis=1) >= min_row_pixels).astype(np.int32)
        if len(row_solid) >= solid_rows_required:
            conv = np.convolve(row_solid, kernel, mode="valid")
            hits = np.where(conv == solid_rows_required)[0]
            if len(hits) > 0:
                tops.append(float(hits[0]) * scale_y)
    return float(np.percentile(tops, 5)) if tops else 760.0


def resolve_anchor_time(anchor: float | int | str, subtitles: list[dict], duration_s: float) -> float:
    if isinstance(anchor, (int, float)):
        return float(anchor)
    text = str(anchor).strip()
    if text == "end":
        return duration_s
    offset = 0.0
    for sign in ("+", "-"):
        if sign in text[1:]:
            pos = text.rindex(sign)
            offset = float(text[pos:])
            text = text[:pos]
            break
    for sub in subtitles:
        if str(sub.get("zh", "")).startswith(text):
            return float(sub["start"]) + offset
    raise ValueError(f"无法在字幕中定位时间锚点：「{anchor}」")


def place_behind_keywords(
    spec_data: dict,
    subtitles: list[dict],
    duration_s: float,
    matte_webm: Path | None = None,
    max_overlap_ratio: float = 0.18,
    min_y: int = 420,
    max_y: int = 880,
) -> list[dict]:
    title_end_s = float(spec_data.get("titleEndSec", 7.5))
    items = spec_data.get("keywords") or []
    placed: list[dict] = []

    for item in items:
        zh = str(item["zh"]).strip()
        start_s = resolve_anchor_time(item["from"], subtitles, duration_s)
        end_s = min(duration_s - 0.05, resolve_anchor_time(item["to"], subtitles, duration_s))

        if start_s < title_end_s + 0.1:
            start_s = round(title_end_s + 0.1, 3)
        if end_s - start_s < 0.65:
            continue

        target_size = int(item.get("size", 220))
        font_px = min(float(target_size), 960.0 / max(1, len(zh)))
        est_width = sum(0.55 if c.isascii() else 1.0 for c in zh) * font_px * 1.02
        x0_norm = max(0.0, (540.0 - est_width / 2.0) / 1080.0)
        x1_norm = min(1.0, (540.0 + est_width / 2.0) / 1080.0)

        if "headTopPx" in item:
            head_top = float(item["headTopPx"])
        elif matte_webm and matte_webm.exists():
            pre = min(1.5, start_s)
            raw = subprocess.run(
                [
                    "ffmpeg", "-v", "error",
                    "-ss", f"{start_s - pre:.3f}", "-c:v", "libvpx-vp9", "-i", str(matte_webm),
                    "-ss", f"{pre:.3f}", "-t", f"{end_s - start_s:.3f}",
                    "-vf", "fps=10,scale=360:640,alphaextract", "-f", "rawvideo", "-pix_fmt", "gray", "-",
                ],
                capture_output=True, check=True,
            ).stdout
            frames = np.frombuffer(raw, dtype=np.uint8).reshape(-1, 640, 360)
            head_top = compute_head_top_from_alpha_frames(frames, x0_norm, x1_norm, canvas_h=1920)
        else:
            head_top = float(spec_data.get("defaultHeadTopPx", 740.0))

        item_min_y = int(item.get("minY", min_y))
        center_y = max(item_min_y, min(max_y, round(head_top + max_overlap_ratio * font_px - font_px / 2.0)))
        actual_overlap = max(0.0, (center_y + font_px / 2.0 - head_top) / max(1.0, font_px))

        entry = {
            "id": str(item.get("id") or f"kw_{len(placed) + 1}"),
            "fromSec": round(start_s, 3),
            "toSec": round(end_s, 3),
            "zh": zh,
            "en": str(item.get("en", "")).lower().strip(),
            "fontSize": round(font_px),
            "centerY": int(center_y),
            "headTopPx": round(head_top, 1),
            "headOverlapRatio": round(actual_overlap, 3),
        }
        if "dimAt" in item:
            entry["dimAtSec"] = round(resolve_anchor_time(item["dimAt"], subtitles, duration_s), 3)
        placed.append(entry)

    return placed


def main() -> None:
    parser = argparse.ArgumentParser(description="竖屏真人口播几何视觉引擎")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_face = sub.add_parser("track-face", help="生成防抖主讲人人脸圆窗轨迹 face-track.json")
    p_face.add_argument("--video", type=Path, default=None)
    p_face.add_argument("--detections", type=Path, default=None, help="可选：预检人脸框 JSON（跨平台/测试免调 Swift）")
    p_face.add_argument("--fps", type=float, default=10.0)
    p_face.add_argument("--smooth", type=float, default=0.6)
    p_face.add_argument("--out", type=Path, required=True)

    p_seg = sub.add_parser("segment-person", help="macOS Vision 人物前景分割透明 WebM")
    p_seg.add_argument("--video", type=Path, required=True)
    p_seg.add_argument("--fps", type=int, default=30)
    p_seg.add_argument("--out", type=Path, required=True)

    p_kw = sub.add_parser("place-behind-keywords", help="按人物遮罩头顶 5% 分位高度计算人后大字安全 Y 坐标")
    p_kw.add_argument("--project", type=Path, required=True)
    p_kw.add_argument("--spec", type=Path, required=True)
    p_kw.add_argument("--matte", type=Path, default=None)

    args = parser.parse_args()
    if args.cmd == "track-face":
        if args.detections and args.detections.exists():
            dets = json.loads(args.detections.read_text(encoding="utf-8"))
        elif args.video:
            dets = run_macos_face_detection(args.video, fps=args.fps)
        else:
            raise SystemExit("需提供 --video 或 --detections")
        track = smooth_speaker_track(dets, fps=args.fps, smooth_sec=args.smooth)
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(json.dumps(track, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(json.dumps({"status": "tracked", "frames": track["frames"], "missRatio": track["missRatio"], "out": str(args.out)}, ensure_ascii=False))
    elif args.cmd == "segment-person":
        print(json.dumps(run_macos_person_segmentation(args.video, args.out, fps=args.fps), ensure_ascii=False))
    elif args.cmd == "place-behind-keywords":
        subs_path = args.project / "_work" / "subtitles.json"
        edl_path = args.project / "_work" / "edl.json"
        subs = json.loads(subs_path.read_text(encoding="utf-8")) if subs_path.exists() else []
        dur = float(json.loads(edl_path.read_text(encoding="utf-8"))["outputDurationSec"]) if edl_path.exists() else (subs[-1]["end"] + 0.5 if subs else 30.0)
        spec = json.loads(args.spec.read_text(encoding="utf-8"))
        placed = place_behind_keywords(spec, subs, dur, matte_webm=args.matte)
        out_json = args.project / "src" / "behind-keywords.json"
        out_json.parent.mkdir(parents=True, exist_ok=True)
        out_json.write_text(json.dumps(placed, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(json.dumps({"status": "placed", "count": len(placed), "out": str(out_json), "items": placed}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
