"""cs-code-video QA 视觉校验码与 media_guard HDR/FFT 音画同步单测"""
from __future__ import annotations

import json
import math
import shutil
import subprocess
import sys
import tempfile
import unittest
import wave
from pathlib import Path

SKILL_ROOT = Path(__file__).resolve().parents[1]
QA_SCRIPT = SKILL_ROOT / "scripts" / "qa.py"
GUARD_SCRIPT = SKILL_ROOT / "scripts" / "media_guard.py"


def _write_chirp_wav(path: Path, duration_s: float = 4.0, rate: int = 16000) -> None:
    n = int(duration_s * rate)
    frames = bytearray()
    for i in range(n):
        t = i / rate
        env = math.exp(-((t - 0.9) * 11.0) ** 2) + 0.85 * math.exp(-((t - 2.5) * 13.0) ** 2)
        val = int(round(env * math.sin(2.0 * math.pi * (200.0 + 190.0 * t) * t) * 20000))
        frames.extend(int(val).to_bytes(2, "little", signed=True))
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(rate)
        wf.writeframes(bytes(frames))


@unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"), "requires ffmpeg/ffprobe")
class CodeVideoQaAndMediaGuardTests(unittest.TestCase):
    def test_qa_visual_token_gate_blocks_blind_scores_and_passes_verified(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            wav_path = root / "ref.wav"
            _write_chirp_wav(wav_path, 3.0)
            mp4_path = root / "sample.mp4"
            subprocess.run(
                [
                    "ffmpeg", "-v", "error", "-y",
                    "-f", "lavfi", "-i", "testsrc=size=640x360:rate=30:duration=3",
                    "-i", str(wav_path),
                    "-c:v", "libx264", "-preset", "ultrafast", "-pix_fmt", "yuv420p",
                    "-c:a", "aac", "-shortest", str(mp4_path),
                ],
                check=True,
            )
            qa_dir = root / "qa"
            res = subprocess.run([sys.executable, str(QA_SCRIPT), str(mp4_path), str(qa_dir)], capture_output=True, text=True, check=True)
            self.assertIn("sheet.png", res.stdout)
            self.assertTrue((qa_dir / ".visual_token.json").exists())

            # 未填分和视觉校验码时必须拦截
            fail1 = subprocess.run([sys.executable, str(QA_SCRIPT), "--verify-log", str(qa_dir)], capture_output=True, text=True)
            self.assertNotEqual(fail1.returncode, 0)

            token = json.loads((qa_dir / ".visual_token.json").read_text(encoding="utf-8"))["code"]
            wrong_code = "9999" if token != "9999" else "1111"
            log_path = qa_dir / "review_log.md"
            raw_log = log_path.read_text(encoding="utf-8")

            # 填错视觉校验码必须拦截
            filled_wrong = raw_log.replace("视觉校验码：（打开 qa/sheet.png 读取右上角 4 位数字填入此处）", f"视觉校验码：{wrong_code}")
            filled_wrong = filled_wrong.replace("|  |  |", "| 8.5 | 抽帧核验清楚 |")
            log_path.write_text(filled_wrong, encoding="utf-8")
            fail2 = subprocess.run([sys.executable, str(QA_SCRIPT), "--verify-log", str(qa_dir)], capture_output=True, text=True)
            self.assertNotEqual(fail2.returncode, 0)

            # 填对真实视觉校验码且 8 项 >=8 时通过
            filled_ok = filled_wrong.replace(f"视觉校验码：{wrong_code}", f"视觉校验码：{token}")
            log_path.write_text(filled_ok, encoding="utf-8")
            ok = subprocess.run([sys.executable, str(QA_SCRIPT), "--verify-log", str(qa_dir)], capture_output=True, text=True)
            self.assertEqual(ok.returncode, 0, ok.stderr)
            self.assertTrue(json.loads(ok.stdout)["visualCodeVerified"])

    def test_media_guard_hdr_probe_and_av_sync_fix(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            ref_wav = root / "ref.wav"
            _write_chirp_wav(ref_wav, 4.0)

            delayed_mp4 = root / "delayed.mp4"
            subprocess.run(
                [
                    "ffmpeg", "-v", "error", "-y",
                    "-f", "lavfi", "-i", "color=c=navy:s=320x180:r=30:d=4",
                    "-i", str(ref_wav),
                    "-af", "adelay=45:all=1,apad", "-t", "4",
                    "-color_primaries", "bt2020", "-color_trc", "arib-std-b67", "-colorspace", "bt2020nc",
                    "-c:v", "libx264", "-preset", "ultrafast", "-pix_fmt", "yuv420p",
                    "-x264-params", "colorprim=bt2020:transfer=arib-std-b67:colormatrix=bt2020nc",
                    "-c:a", "aac", str(delayed_mp4),
                ],
                check=True,
            )

            hdr_check = subprocess.run([sys.executable, str(GUARD_SCRIPT), "probe-hdr", str(delayed_mp4)], capture_output=True, text=True, check=True)
            hdr_info = json.loads(hdr_check.stdout)
            self.assertTrue(hdr_info["is_hdr"])

            # 检测 +45ms 延迟应返回非 0 并标 out_of_sync
            sync_bad = subprocess.run([sys.executable, str(GUARD_SCRIPT), "av-sync", str(delayed_mp4), str(ref_wav)], capture_output=True, text=True)
            self.assertNotEqual(sync_bad.returncode, 0)
            self.assertEqual(json.loads(sync_bad.stdout)["status"], "out_of_sync")

            # --fix 应无损修复并复测通过
            sync_fix = subprocess.run([sys.executable, str(GUARD_SCRIPT), "av-sync", str(delayed_mp4), str(ref_wav), "--fix"], capture_output=True, text=True, check=True)
            fix_info = json.loads(sync_fix.stdout)
            self.assertEqual(fix_info["status"], "fixed")
            self.assertLessEqual(abs(fix_info["after_offset_ms"]), 12.0)


if __name__ == "__main__":
    unittest.main()
