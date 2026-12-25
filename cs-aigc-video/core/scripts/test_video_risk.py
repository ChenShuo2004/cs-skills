import json
import unittest
from copy import deepcopy
from pathlib import Path
from preflight_video import preflight


class RiskTest(unittest.TestCase):
    def setUp(self):
        root = Path(__file__).resolve().parents[1]/"templates"
        self.inputs = [json.loads((root/(n+".json")).read_text(encoding="utf-8"))
                       for n in ("shot-plan","asset-manifest","video-direction","speech-ledger")]
        self.node = self.inputs[2]["nodes"]["N01"]
        self.steps = self.node["timeline"]

    def codes(self):
        return {r["code"] for r in preflight(*self.inputs)[0]["findings"]}

    def test_clean(self):
        self.assertFalse(self.codes())

    def test_changes(self):
        self.steps[1]["camera"] = "固定机位"
        self.steps[1]["action"] = "C01 左手握柄递近，C02 止步。"
        self.steps[0]["acting"]["C02"] = "跟读"
        self.node["audio_events"].append(dict(layer="music",start=0,end=3,cue="弦乐"))
        saved = deepcopy(self.inputs)
        report, candidate = preflight(*self.inputs)
        self.assertEqual(self.inputs,saved)
        self.assertEqual(len(report["changes"]),3)
        self.assertEqual([r["code"] for r in report["remaining"]],["LIPS"])
        self.inputs[2] = candidate
        self.assertFalse(preflight(*self.inputs)[0]["changes"])

    def test_intentional(self):
        self.steps[1]["camera"] = "先固定机位，随后移动"
        self.node["sound"] = "开头无配乐，结尾开始演奏"
        self.node["audio_events"].append(dict(layer="music",start=6,end=8,cue="弦乐"))
        self.assertFalse(self.codes())

    def test_space(self):
        self.inputs[0]["nodes"][0]["refs"] = ["D01"]
        self.assertTrue({"IDENTITY","SPACE","PROP"} <= self.codes())

    def test_action(self):
        self.steps[1]["action"] = "瞬间换装，背景突变，杯子凭空出现，交到同伴手里。"
        self.assertTrue({"APPEARANCE","GEOGRAPHY","OBJECT","CONTACT"} <= self.codes())

    def test_pace(self):
        self.inputs[3]["lines"][0]["parts"][0]["end"] = 1.2
        self.assertIn("PACE",self.codes())

    def test_lips(self):
        self.steps[0]["acting"]["C01"] = "全程闭口"
        self.assertIn("MUTE",self.codes())

    def test_complex(self):
        self.steps[1]["camera"] = "推近后环绕再甩摇"
        self.assertIn("MOTION",self.codes())

    def test_style_and_meta_and_micro(self):
        self.inputs[2]["style"] = "UE5超写实细微毛孔，3D国漫全动态"
        self.node["scene"] = "公开预检：无人物空场"
        self.steps[0]["scale"] = "远景背影"
        self.steps[0]["action"] = "远景背影中眼睫轻颤、喉结轻动。"
        self.inputs[3]["lines"][0]["text"] = "什么炮灰命运，"
        self.inputs[3]["lines"][0]["parts"][0]["text"] = "什么炮灰命运，"
        self.inputs[3]["lines"][0]["parts"][0]["end"] = 1.5
        self.assertTrue({"STYLE_CONFLICT", "META_POLLUTION", "SCALE_MICRO", "SHORT_SHOT"} <= self.codes())
