import json
import shutil
import tempfile
import unittest
from pathlib import Path
from director_book import prepare, document, publish
from export_pdf_bible import THEMES
from project import load
from asset_plan import draft

THEME = THEMES["editorial-warm"]


class DirectorTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        for p in (Path(__file__).resolve().parents[1]/"templates").glob("*.json"):
            shutil.copy(p, self.root)
        self.book = load(self.root/"delivery.json")
        self.node = self.book["nodes"]["N01"]

    def save(self, data, key="delivery"):
        (self.root/(key+".json")).write_text(json.dumps(data))

    def test_public(self):
        self.book["rounds"][0]["items"][0]["owner"] = "NEVER_SHARE"
        self.save(self.book)
        data = prepare(self.root, True)
        for name in ("客户创意确认册", "导演制作手册"):
            for text in document(data, name, True, THEME):
                self.assertEqual("NEVER_SHARE" in text, name.startswith("导演"))
                self.assertEqual("【限制】" in text, name.startswith("导演"))
        self.assertEqual(data[-1]["affected_shots"]["P01"], ["SH01","SH02"])
        self.assertEqual(data[-1]["impact"]["S01_top"], ["N01"])

    def test_preview_requires_separate_record(self):
        for stage in ("D", "P"):
            self.book["confirmations"].append(dict(stage=stage, version="v02",
                date="2026-12-24", by="REVIEWER", quote="PRIVATE_NOTE"))
            self.save(self.book)
            for text in document(prepare(self.root, True), "客户创意确认册", True, THEME):
                self.assertIn("静态分镜　v02", text)
                self.assertIn("动态预演　" + ("待确认" if stage == "D" else "v02"), text)
                self.assertNotIn("PRIVATE_NOTE", text)

    def test_missing(self):
        with self.assertRaises(ValueError):
            prepare(self.root, False)

    def test_map(self):
        self.node["level"] = "L4"
        self.save(self.book)
        with self.assertRaisesRegex(ValueError, "阶段移动图"):
            prepare(self.root, True)
        self.node["level"] = "L2"
        self.node["maps"][0]["end"] = 6
        self.save(self.book)
        with self.assertRaisesRegex(ValueError, "覆盖"):
            prepare(self.root, True)

    def test_revisions(self):
        item = self.book["rounds"][0]["items"][0]
        item["state"] = "已关闭"
        self.save(self.book)
        with self.assertRaisesRegex(ValueError, "凭据"):
            prepare(self.root, True)
        item.update(evidence="测试",target="SH404")
        self.save(self.book)
        with self.assertRaisesRegex(ValueError, "修改项"):
            prepare(self.root, True)

    def test_board_outside_refs(self):
        plan = load(self.root/"shot-plan.json")
        plan["nodes"][0]["refs"].remove("SH02")
        plan["nodes"][0]["shots"][1]["board"] = True
        self.save(plan, "shot-plan")
        self.save(draft(plan), "asset-manifest")
        self.assertIn("SH02", prepare(self.root, True)[-1]["nodes"]["N01"]["assets"])

    def test_stale(self):
        manifest = load(self.root/"asset-manifest.json")
        for a in manifest["assets"]:
            p = self.root/a["id"]
            p.write_bytes(b"test")
            if a["kind"] == "character":
                a["view_review"] = dict(version=a["version"], expected=["front"],
                                        observed=["front"], identity=True, anatomy=True, layout=True)
            a.update(file=str(p), status="approved", review_note="test",
                     source_versions={k:"v1" for k in a["depends_on"]})
            if a["id"] == "D01":
                clean = self.root/"clean"
                clean.write_bytes(b"test")
                a["video_ref_file"] = str(clean)
        self.save(manifest, "asset-manifest")
        signatures = prepare(self.root, True)[-1]["signatures"]
        for a in manifest["assets"]:
            a["approval_hash"] = signatures[a["id"]]
        self.save(manifest, "asset-manifest")
        old = prepare(self.root, False)[-1]
        (self.root/"P01").write_bytes(b"replaced")
        new = prepare(self.root, True)[-1]
        self.assertNotEqual(old["nodes"], new["nodes"])
        self.assertIn("上游", new["assets"]["SH02"])
        with self.assertRaisesRegex(ValueError,"签核"):
            prepare(self.root, False)

    def test_atomic(self):
        out = self.root/"out"
        def fail(*args):
            raise RuntimeError("test")
        with self.assertRaises(RuntimeError):
            publish(self.root,out,True,THEME,fail,None)
        self.assertFalse(out.exists())
        out.mkdir()
        with self.assertRaises(ValueError):
            publish(self.root,out,True,THEME,fail,None)

    def test_historical_cuts(self):
        from export_pdf_bible import validate_bible_durations
        data = {"part4":{"storyboard_rows":[["SHOT-001","0–1秒","1秒"],["SHOT-002","1–5秒","4秒"]]},
                "shots":[{"code":"V01","dur":"0–5秒 / 严格5秒"}]}
        self.assertEqual(validate_bible_durations(data), [])
        data["shots"][0]["dur"] = "0–3秒"
        self.assertTrue(validate_bible_durations(data))
