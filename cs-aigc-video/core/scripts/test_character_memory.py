import json
import unittest
from copy import deepcopy
from pathlib import Path

from character_memory import replay
from preflight_video import preflight
from compile_video import compile_pack


class MemoryTest(unittest.TestCase):
    def setUp(self):
        root = Path(__file__).resolve().parents[1]/"templates"
        self.inputs = [json.loads((root/(f+".json")).read_text(encoding="utf-8"))
                       for f in ("shot-plan","asset-manifest","video-direction","speech-ledger")]
        self.plan, _, self.direction, self.ledger = self.inputs
        self.mem = json.loads((root/"character-memory.json").read_text(encoding="utf-8"))
        self.direction["character_memory"] = self.mem

    def run_memory(self):
        return replay(self.plan,self.direction,self.ledger)

    def test_share(self):
        before = deepcopy(self.inputs)
        pack = compile_pack(*self.inputs,draft=True)
        self.assertFalse(pack.get("risks"))
        frame = pack["character_history"]["N01"]["SH02"]
        self.assertEqual(frame["C01"]["end"]["right"],"P01:握柄")
        self.assertEqual(frame["C02"]["end"]["left"],"P01:托底")
        self.assertEqual(frame["C02"]["start"]["emotion"],"迟疑")
        self.assertIn("右肩后撤",pack["nodes"][0]["prompt"])
        self.assertEqual(before,self.inputs)

    def test_return(self):
        a,b = self.plan["nodes"][0]["shots"]
        gap = dict(a,id="SHgap",assets=["S01"],lines=[],start=3,end=4)
        self.plan["nodes"] = [dict(id="N01",shots=[a,gap]),dict(id="N02",shots=[dict(b,start=4)])]
        hist, risks = self.run_memory()
        self.assertFalse(risks)
        self.assertEqual(hist["N01"]["SHgap"],{})
        self.assertEqual(hist["N02"]["SH02"]["C02"]["previous"],"SH01")

    def test_unexplained(self):
        self.mem["shots"]["SH02"]["C01"]["start"] = {"voice":"沙哑","right":"空手"}
        report,_ = preflight(*self.inputs)
        self.assertEqual([r["code"] for r in report["remaining"]],["CAST_JUMP"]*2)
        self.assertFalse(report["changes"])

    def test_wardrobe(self):
        self.mem["shots"]["SH02"]["C01"].update(start={"outfit":"风衣"},reason="场间换装")
        self.assertFalse(self.run_memory()[1])

    def test_speaker(self):
        self.ledger["lines"][0]["speaker"]="同伴"
        self.assertEqual(self.run_memory()[1][0]["code"],"CAST_SPEAKER")

    def test_variant(self):
        p = self.mem["profiles"]
        p["C03"] = dict(p["C01"],person="C01",identity="另一张脸")
        self.plan["nodes"][0]["shots"][1]["assets"][0]="C03"
        self.mem["shots"]["SH02"]={"C03":{"reason":"换装"}}
        self.assertEqual(self.run_memory()[1][0]["code"],"FACE_ID")

    def test_unknown_prop(self):
        self.mem["profiles"]["C01"]["initial"]["right"]="P02:握柄"
        self.assertTrue(any(r["code"]=="CAST_PROP" for r in self.run_memory()[1]))

    def test_duplicate(self):
        self.mem["profiles"]["C02"]["person"]="C01"
        with self.assertRaisesRegex(ValueError,"重复出场"):
            self.run_memory()

    def test_legacy(self):
        del self.direction["character_memory"]
        self.assertNotIn("character_history",compile_pack(*self.inputs,draft=True))

    def test_exclusive(self):
        self.mem["exclusive_props"]=["P01"]
        self.assertEqual(self.run_memory()[1][0]["code"],"PROP_OWNER")
        self.mem["shots"]["SH02"]["C01"].update(end={"right":"空手"},reason="交给同伴")
        self.assertFalse(self.run_memory()[1])
