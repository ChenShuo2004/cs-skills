import json
import unittest
from pathlib import Path

from check_shot_plan import check


class ShotPlanTest(unittest.TestCase):
    def setUp(self):
        sample = Path(__file__).resolve().parents[1] / "templates" / "shot-plan.json"
        self.plan = json.loads(sample.read_text(encoding="utf-8"))
        self.node = self.plan["nodes"][0]
        self.shot = self.node["shots"][1]

    def test_example(self):
        self.assertIn("2 镜，8s", check(self.plan))

    def test_cut(self):
        self.shot["in"]["P01"] = "左手握柄"
        with self.assertRaisesRegex(ValueError, "SH01 → SH02.*P01"):
            check(self.plan)

    def test_gap(self):
        self.shot["start"] = 3.5
        with self.assertRaisesRegex(ValueError, "SH02 应从"):
            check(self.plan)

    def test_refs(self):
        self.node["refs"].extend(["A", "B", "C", "D"])
        with self.assertRaisesRegex(ValueError, "参考图"):
            check(self.plan)

    def test_asset(self):
        self.shot["assets"].append("P02")
        with self.assertRaisesRegex(ValueError, "P02"):
            check(self.plan)

    def test_node(self):
        self.shot["end"] = 31
        with self.assertRaisesRegex(ValueError, "4–30"):
            check(self.plan)
