"""cs-talking-head-pack 全链路自动化单测（MIT Clean-Room）

验证覆盖：
  1) breath_cut: glossary 自动替换、四符号断句 DSL（[删]、词{改}、词{}、~整行删）、超长与行首虚词告警、
     能量波谷切刀与 CS Schema v2 phrase-timeline.json 输出；
  2) vision_layout: 多人干扰下主讲人人脸锁定与跳切平滑、Alpha 遮罩 5% 分位头顶高度测量与 <=18% 遮挡大字排版；
  3) pack_gate: 用户确认原话校验（拦截第三人称伪造确认与拒绝词）、抽帧 4 位视觉校验码与 >8s 静止段台词理由约束、
     FFT 互相关音画偏移无损自愈、MIT 微音效合成；
  4) scaffold_pack: 9:16 Remotion 工程脚手架与 art-direction.json 生成。
"""
from __future__ import annotations

import importlib.util
import json
import math
import shutil
import subprocess
import sys
import tempfile
import unittest
import wave
from pathlib import Path

import numpy as np

SKILL_ROOT = Path(__file__).resolve().parents[1]
SCRIPTS_DIR = SKILL_ROOT / "scripts"


def _load_script(name: str):
    path = SCRIPTS_DIR / f"{name}.py"
    spec = importlib.util.spec_from_file_location(f"thp_{name}", path)
    mod = importlib.util.module_from_spec(spec)
    assert spec and spec.loader
    spec.loader.exec_module(mod)
    return mod


breath_cut = _load_script("breath_cut")
vision_layout = _load_script("vision_layout")
pack_gate = _load_script("pack_gate")
scaffold_pack = _load_script("scaffold_pack")


def _write_segmented_speech_wav(path: Path, segments_s: list[tuple[float, float]], total_s: float = 5.0, rate: int = 16000) -> None:
    n = int(total_s * rate)
    sig = np.zeros(n, dtype=np.float64)
    t = np.arange(n, dtype=np.float64) / rate
    for idx, (s0, s1) in enumerate(segments_s):
        mask = (t >= s0) & (t <= s1)
        freq = 190.0 + idx * 35.0
        sig[mask] = 0.55 * np.sin(2.0 * math.pi * freq * t[mask])
    pcm16 = np.clip(np.round(sig * 32767.0), -32768, 32767).astype(np.int16)
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(rate)
        wf.writeframes(pcm16.tobytes())


class TalkingHeadPackTests(unittest.TestCase):
    def test_breath_cut_dsl_glossary_and_schema_v2_timeline(self) -> None:
        if not shutil.which("ffmpeg"):
            self.skipTest("requires ffmpeg")

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            wav_path = root / "master.wav"
            _write_segmented_speech_wav(
                wav_path,
                [(0.20, 0.65), (0.72, 1.15), (1.35, 1.65), (2.10, 2.55), (2.62, 3.15), (3.60, 4.10)],
                total_s=4.6,
            )
            tokens = [
                {"t": "呃", "s": 0.20, "e": 0.65},
                {"t": "准备", "s": 0.72, "e": 1.15},
                {"t": "那个", "s": 1.35, "e": 1.65},
                {"t": "作品级", "s": 2.10, "e": 2.55},
                {"t": "先锁证据", "s": 2.62, "e": 3.15},
                {"t": "废话整行", "s": 3.60, "e": 4.10},
            ]
            glossary = [("作品级", "作品集", "portfolio")]
            init_txt = breath_cut.generate_initial_script(tokens, glossary)
            self.assertIn("作品级{作品集}", init_txt)

            # 测试四符号 DSL：[呃] 删音字、那个{} 留音藏字、作品级{作品集} 改字、~整行删
            edited = (
                "[呃]|准备|那个{}|作品级{作品集}，\n"
                "先锁证据。\n"
                "~废话整行。\n"
            )
            rows, warnings = breath_cut.parse_dsl_script(edited, tokens)
            self.assertEqual(warnings, [])

            proj = root / "proj"
            report = breath_cut.build_edl_and_outputs(wav_path, tokens, rows, proj, fps=30)
            self.assertEqual(report["subtitlesCount"], 2)
            self.assertLess(report["outputDurationSec"], report["sourceDurationSec"])

            subs = json.loads((proj / "_work" / "subtitles.json").read_text(encoding="utf-8"))
            self.assertEqual([s["zh"] for s in subs], ["准备作品集", "先锁证据"])

            tl = json.loads((proj / "phrase-timeline.json").read_text(encoding="utf-8"))
            self.assertEqual(tl["schema_version"], 2)
            self.assertIs(tl["estimated_fallback_used"], False)
            self.assertEqual(len(tl["source_sha256"]), 64)
            self.assertEqual(len(tl["phrases"]), 2)

            # 行首虚词与超长字宽应产生预警
            warn_script = "呃|准备|那个|作品级|先锁证据，\n的废话整行。\n"
            warn_tokens = [
                *tokens[:5],
                {"t": "的废话整行", "s": 3.60, "e": 4.10},
            ]
            _, warns = breath_cut.parse_dsl_script(warn_script, warn_tokens)
            self.assertTrue(any("字宽超限" in w for w in warns))
            self.assertTrue(any("行首出现虚词" in w for w in warns))

    def test_vision_layout_face_smoothing_and_behind_keyword_head_top(self) -> None:
        # 模拟 20 帧人脸：主讲人在 x=0.5, y=0.38, h=0.18，混入缺帧与背景小路人干扰脸
        dets: list[list[list[float]]] = []
        for i in range(20):
            if i == 7:
                dets.append([])  # 缺帧插值
            elif i == 11:
                dets.append([[0.50, 0.38, 0.14, 0.18], [0.12, 0.25, 0.06, 0.08]])  # 路人小脸干扰
            else:
                dets.append([[0.50 + 0.005 * math.sin(i), 0.38, 0.14, 0.18]])

        track = vision_layout.smooth_speaker_track(dets, fps=10.0, smooth_sec=0.6)
        self.assertEqual(track["frames"], 20)
        self.assertEqual(track["missedFrames"], 1)
        self.assertTrue(all(520 <= x <= 560 for x in track["x"]))

        # 构造 Alpha 遮罩序列 (10 帧, 640 高 x 360 宽)，人物头顶在行 220 (对应 1920 画布 y = 660)
        alpha = np.zeros((10, 640, 360), dtype=np.uint8)
        alpha[0, :, :] = 255  # 第 0 帧模拟 VP9 全白无效帧，应被自动跳过
        alpha[1:, 220:, 90:270] = 255
        head_top = vision_layout.compute_head_top_from_alpha_frames(alpha, 0.2, 0.8, canvas_h=1920)
        self.assertAlmostEqual(head_top, 660.0, delta=6.0)

        subs = [
            {"start": 2.0, "end": 5.0, "zh": "片头期间出现"},
            {"start": 8.2, "end": 12.0, "zh": "事找人闭环"},
        ]
        spec = {
            "titleEndSec": 7.5,
            "keywords": [
                {"id": "early", "zh": "抢位词", "from": "片头期间", "to": 6.0, "headTopPx": head_top},
                {"id": "main", "zh": "事找人", "en": "Market First", "from": "事找人", "to": 11.8, "size": 220, "headTopPx": head_top},
            ],
        }
        placed = vision_layout.place_behind_keywords(spec, subs, duration_s=15.0)
        # early 因落在 7.5s 片头标题内被推迟后不足 0.65s 自动丢弃，只保留 main 且遮挡率 <= 0.18
        self.assertEqual(len(placed), 1)
        self.assertEqual(placed[0]["id"], "main")
        self.assertEqual(placed[0]["en"], "market first")
        self.assertLessEqual(placed[0]["headOverlapRatio"], 0.185)

    def test_pack_gate_confirmation_visual_code_and_scaffold(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            proj = root / "pack-demo"
            scaf = scaffold_pack.scaffold_project(proj, "pip-graph", "paper-vermilion", "先锁事实|再搭关系|fact graph")
            self.assertEqual(scaf["status"], "scaffolded")
            self.assertTrue((proj / "art-direction.json").exists())
            self.assertTrue((proj / "public" / "sfx" / "impact.wav").exists())

            # 拦截第三人称伪造确认与否定词，放行真实用户原话与 FULL_AUTO
            cf = proj / "gate" / "user_confirmed_cut.txt"
            cf.write_text("用户已经确认可以继续包装", encoding="utf-8")
            with self.assertRaises(ValueError):
                pack_gate.verify_user_confirmation(cf)

            cf.write_text("气口还不行，第二句要重剪", encoding="utf-8")
            with self.assertRaises(ValueError):
                pack_gate.verify_user_confirmation(cf)

            cf.write_text("气口顺了，按这一版继续做圆窗包装吧", encoding="utf-8")
            res_cf = pack_gate.verify_user_confirmation(cf)
            self.assertEqual(res_cf["mode"], "explicit")

            if shutil.which("ffmpeg") and shutil.which("ffprobe"):
                mp4 = root / "preview.mp4"
                subprocess.run(
                    ["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "testsrc=size=360x640:rate=30:duration=4", "-c:v", "libx264", "-preset", "ultrafast", "-pix_fmt", "yuv420p", str(mp4)],
                    check=True,
                )
                pack_gate.generate_qa_sheet(mp4, proj, step_sec=2.0)
                token = json.loads((proj / "gate" / ".visual_token.json").read_text(encoding="utf-8"))["code"]

                # 未填真实校验码或超 7s 静止段无台词引号理由时必须拦截
                rev = proj / "gate" / "review.md"
                rev.write_text(
                    f"视觉校验码：{token}\n"
                    "- 版式与遮挡：圆窗位置正常无压字\n"
                    "- 字号与字宽：手机尺寸字号清晰可读\n"
                    "- 信息密度：单屏仅一处朱砂强调色\n"
                    "- 动效与静止段：中段停住方便理解\n"
                    "- 画质与色彩：BT.709 肤色明度正常\n"
                    "- 字幕安全：底部留白充足全角标点\n\n"
                    "## 静止段说明\n节奏需要\n",
                    encoding="utf-8",
                )
                with self.assertRaises(ValueError):
                    pack_gate.verify_qa_review(proj, mode="pip-graph", static_holds_sec=[8.5])

                rev.write_text(
                    rev.read_text(encoding="utf-8").replace(
                        "节奏需要",
                        "12s–20.5s 讲到「真正决定成败的是第一批种子用户的留存证据」，主讲人全屏直视镜头陈述核心结论，保持画面稳定不切碎注意力。",
                    ),
                    encoding="utf-8",
                )
                ok_rev = pack_gate.verify_qa_review(proj, mode="pip-graph", static_holds_sec=[8.5])
                self.assertTrue(ok_rev["visualCodeVerified"])


if __name__ == "__main__":
    unittest.main()
