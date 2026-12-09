#!/usr/bin/env python3
# /// script
# requires-python = ">=3.10"
# dependencies = ["playwright"]
# ///
"""CS PPT 自动演播录屏器：以 ?record=1 打开 1920x1080 舞台，按节拍自动推进并合成为 H.264 MP4 预览视频。"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parent))
from deck_qa import find_local_browser, maybe_reexec_with_offline_uv  # noqa: E402


def record_deck_to_mp4(
    html_path: Path,
    out_mp4: Path,
    *,
    slide_sec: float = 3.0,
    beat_sec: float = 1.8,
) -> dict:
    try:
        from playwright.sync_api import sync_playwright
    except ImportError as exc:
        raise RuntimeError("自动录屏需要安装 playwright：pip install playwright") from exc

    ffmpeg_bin = shutil.which("ffmpeg")
    if not ffmpeg_bin:
        raise RuntimeError("未找到 ffmpeg，无法将录制视频转码为 MP4")

    html_path = html_path.resolve()
    out_mp4 = out_mp4.resolve()
    out_mp4.parent.mkdir(parents=True, exist_ok=True)

    launch_kwargs: dict = {"headless": True}
    browser_bin = find_local_browser()
    if browser_bin:
        launch_kwargs["executable_path"] = browser_bin

    with tempfile.TemporaryDirectory(prefix="cs-ppt-rec-") as tmp_dir:
        with sync_playwright() as p:
            browser = p.chromium.launch(**launch_kwargs)
            context = browser.new_context(
                viewport={"width": 1920, "height": 1080},
                record_video_dir=tmp_dir,
                record_video_size={"width": 1920, "height": 1080},
            )
            page = context.new_page()
            page.goto(f"{html_path.as_uri()}?record=1", wait_until="load")
            page.evaluate("document.body.classList.add('rec-mode')")
            page.wait_for_timeout(500)

            plan = page.evaluate(
                """({ defaultSlideSec, defaultBeatSec }) => {
                  const slides = Array.from(document.querySelectorAll('.slide'));
                  return slides.map((s, idx) => {
                    let maxBeat = 0;
                    s.querySelectorAll('.beat-el').forEach((el) => {
                      const b = parseInt(el.dataset.beat || '0', 10);
                      if (b > maxBeat) maxBeat = b;
                    });
                    const customDur = parseFloat(s.dataset.duration || '0');
                    return {
                      idx,
                      maxBeat,
                      holdMs: Math.round((customDur > 0 ? customDur : defaultSlideSec) * 1000),
                      beatMs: Math.round(defaultBeatSec * 1000),
                    };
                  });
                }""",
                {"defaultSlideSec": slide_sec, "defaultBeatSec": beat_sec},
            )

            steps_taken = 0
            for idx, item in enumerate(plan):
                page.wait_for_timeout(item["holdMs"] if item["maxBeat"] == 0 else item["beatMs"])
                for _ in range(item["maxBeat"]):
                    page.keyboard.press("ArrowRight")
                    steps_taken += 1
                    page.wait_for_timeout(item["beatMs"])
                if idx < len(plan) - 1:
                    page.keyboard.press("ArrowRight")
                    steps_taken += 1

            page.wait_for_timeout(800)
            video_obj = page.video
            context.close()
            browser.close()
            raw_video = Path(video_obj.path()) if video_obj else None

        if not raw_video or not raw_video.is_file():
            raise RuntimeError("未生成原始录制视频流")

        cmd = [
            ffmpeg_bin,
            "-y",
            "-i",
            str(raw_video),
            "-c:v",
            "libx264",
            "-pix_fmt",
            "yuv420p",
            "-r",
            "30",
            "-crf",
            "18",
            "-preset",
            "fast",
            "-movflags",
            "+faststart",
            str(out_mp4),
        ]
        proc = subprocess.run(cmd, capture_output=True, text=True, check=False)
        if proc.returncode != 0 or not out_mp4.is_file() or out_mp4.stat().st_size == 0:
            raise RuntimeError(f"FFmpeg 转码失败：{proc.stderr[-400:]}")

    return {
        "output_mp4": str(out_mp4),
        "slides": len(plan),
        "steps": steps_taken,
        "bytes": out_mp4.stat().st_size,
    }


def main(argv: list[str] | None = None) -> int:
    raw_argv = list(sys.argv[1:] if argv is None else argv)
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("html", help="待录制的 HTML 演示文件路径")
    ap.add_argument("--output", "-o", required=True, help="输出 MP4 路径")
    ap.add_argument("--slide-sec", type=float, default=3.0, help="无节拍页面默认停留秒数（默认 3.0）")
    ap.add_argument("--beat-sec", type=float, default=1.8, help="单个 Beat 默认停留秒数（默认 1.8）")
    args = ap.parse_args(raw_argv)

    html_path = Path(args.html)
    if not html_path.is_file():
        print(f"找不到 HTML 文件：{html_path}", file=sys.stderr)
        return 2

    try:
        import playwright  # noqa: F401
    except ImportError:
        reexec_code = maybe_reexec_with_offline_uv(Path(__file__).resolve(), raw_argv)
        if reexec_code is not None:
            return reexec_code

    try:
        report = record_deck_to_mp4(
            html_path,
            Path(args.output),
            slide_sec=max(0.5, args.slide_sec),
            beat_sec=max(0.4, args.beat_sec),
        )
    except RuntimeError as exc:
        print(str(exc), file=sys.stderr)
        return 2

    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
