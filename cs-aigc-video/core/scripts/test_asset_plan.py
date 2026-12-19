import json
import tempfile
import unittest
from pathlib import Path

from asset_plan import draft, inspect


class AssetTest(unittest.TestCase):
    def setUp(self):
        templates = Path(__file__).resolve().parents[1] / "templates"
        self.plan = json.loads((templates / "shot-plan.json").read_text())
        self.manifest = draft(self.plan)
        self.assertEqual(self.manifest, json.loads((templates / "asset-manifest.json").read_text()))
        self.rows = {a["id"]: a for a in self.manifest["assets"]}
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)

    def approve_fixture(self):
        for key, row in self.rows.items():
            path = self.root / key
            path.write_text("test only")
            row.update(file=str(path), status="approved", review_note="test",
                       source_versions={k: "v1" for k in row["depends_on"]})
        clean = self.root / "clean"
        clean.write_text("test only")
        self.rows["D01"]["video_ref_file"] = str(clean)

    def report(self):
        return inspect(self.plan, self.manifest)

    def test_initial(self):
        report = self.report()
        self.assertEqual(sum(v == "待制作" for v in report["assets"].values()), 4)
        self.assertFalse(report["nodes"]["N01"]["refs"])

    def test_order(self):
        self.approve_fixture()
        refs = self.report()["nodes"]["N01"]["refs"]
        self.assertEqual([r["id"] for r in refs], self.plan["nodes"][0]["refs"])
        self.assertEqual(refs[4]["file"], str(self.root / "clean"))

    def test_version(self):
        self.approve_fixture()
        self.rows["S01"]["version"] = "v2"
        self.assertEqual(set(self.report()["nodes"]["N01"]["pending"]),
                         {"S01_top", "D01", "SH01", "SH02"})

    def test_missing(self):
        self.approve_fixture()
        (self.root / "C01").unlink()
        self.assertEqual(set(self.report()["nodes"]["N01"]["pending"]), {"C01","SH01","SH02"})

    def test_map(self):
        self.approve_fixture()
        self.rows["D01"]["video_ref_file"] = self.rows["D01"]["file"]
        self.assertFalse(self.report()["nodes"]["N01"]["refs"])

    def test_review(self):
        self.approve_fixture()
        self.rows["SH02"]["status"] = "self_checked"
        self.assertEqual(self.report()["nodes"]["N01"]["pending"], ["SH02"])

    def test_cycle(self):
        self.rows["S01"]["depends_on"] = ["D01"]
        with self.assertRaises(ValueError):
            self.report()

    def test_extra_cast(self):
        self.plan["assets"].append("C03")
        self.plan["nodes"][0]["refs"].append("C03")
        with self.assertRaisesRegex(ValueError, "未出场"):
            draft(self.plan)
