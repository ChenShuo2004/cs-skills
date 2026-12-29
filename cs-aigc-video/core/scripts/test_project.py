import json
import shutil
import subprocess
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

from project import TEMPLATE, handoff, load, package, review, scan
from compile_video import compile_pack
from export_pdf_bible import find_chrome
from text_manual import build


class ProjectTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        self.cfg = load(TEMPLATE)
        self.cfg["stages"] = self.cfg["stages"][:2]
        self.cfg["deliver"] = ["script.md"]
        self.save()
        for f in ("brief.md", "script.md", "speech-ledger.json"):
            (self.root/f).write_text("sample")
        review(self.root, "brief", "approve", "test fixture")
        review(self.root, "script", "approve", "test fixture")

    def save(self):
        (self.root/"project.json").write_text(json.dumps(self.cfg))

    def test_pack(self):
        with zipfile.ZipFile(package(self.root)) as z:
            self.assertEqual(z.namelist(), ["script.md"])
        with self.assertRaises(FileExistsError):
            package(self.root)

    def test_change(self):
        (self.root/"brief.md").write_text("changed")
        self.assertIn("改后待复核", handoff(self.root))
        review(self.root,"brief","approve","test")
        self.assertEqual(scan(self.root)[1]["script"]["status"],"改后待复核")
        with self.assertRaises(ValueError):
            package(self.root)

    def test_scope(self):
        self.cfg["deliver"].append("brief.md")
        self.save()
        with self.assertRaises(ValueError):
            package(self.root)

    def test_revise(self):
        review(self.root,"script","revise","test")
        with self.assertRaises(ValueError):
            review(self.root,"script","checked","test")
        self.assertIn("需返修",handoff(self.root))

    def test_private(self):
        (self.root/"script.md").write_text("file:///Users/test")
        review(self.root,"script","approve","test")
        with self.assertRaises(ValueError):
            package(self.root)

    def test_escape(self):
        self.cfg["stages"][0]["files"] = ["../test"]
        self.save()
        with self.assertRaises(ValueError):
            scan(self.root)

    def prepare_demo(self):
        (self.root/"project.json").unlink()
        (self.root/"reviews.jsonl").unlink()
        subprocess.run([sys.executable, str(Path(__file__).with_name("project.py")),
                        str(self.root), "init", "合影", "--text-manual"], check=True)
        self.cfg = load(self.root/"project.json")
        (self.root/"brief.md").write_text("模拟测试，8秒分享荣誉")
        (self.root/"script.md").write_text("同伴往画外让。获奖者举杯：“你也有份。”两人共同托住奖杯。")
        self.save()
        (self.root/"director.md").write_text("先看退出，再看邀请。接杯时停机位，快门声切出。")
        (self.root/"art-direction.json").write_text('{"style":"细绒毛毡"}')
        for f in ("speech-ledger","asset-manifest","shot-plan","video-direction"):
            shutil.copy(TEMPLATE.parent/(f+".json"), self.root)
        self.assertIn("S01_top 等待上游",handoff(self.root))
        manifest = load(self.root/"asset-manifest.json")
        for row in manifest["assets"]:
            image = self.root/row["id"]
            image.write_text("test")
            if row["kind"] == "character":
                row["view_review"] = dict(version=row["version"], expected=["front"],
                                        observed=["front"], identity=True, anatomy=True, layout=True)
            row.update(status="approved",file=str(image),review_note="test",
                       source_versions={x:"v1" for x in row["depends_on"]})
        clean = self.root/"clean"
        clean.write_text("map")
        next(a for a in manifest["assets"] if a["id"]=="D01")["video_ref_file"]=str(clean)
        (self.root/"asset-manifest.json").write_text(json.dumps(manifest))
        prompts = compile_pack(load(self.root/"shot-plan.json"),manifest,
                               load(self.root/"video-direction.json"),load(self.root/"speech-ledger.json"))
        (self.root/"video-prompts.json").write_text(json.dumps(prompts))
        for stage in self.cfg["stages"][:-1]:
            review(self.root,stage["id"],"approve","test")

    def test_demo(self):
        self.prepare_demo()
        (self.root/"C01").write_text("changed")
        self.assertEqual(scan(self.root)[1]["assets"]["status"],"改后待复核")
        self.assertIn("等待上游",handoff(self.root))

    @unittest.skipUnless(find_chrome(None), "需要 Chromium")
    def test_manual_roundtrip(self):
        self.prepare_demo()
        build(self.root)
        review(self.root,"manual","approve","simulation only")
        with zipfile.ZipFile(package(self.root)) as z:
            self.assertEqual(len(z.namelist()),3)
            for f in z.namelist():
                data = z.read(f)
                if f.endswith(".pdf"):
                    self.assertTrue(data.startswith(b"%PDF-"))
                    if sys.platform == "darwin" and shutil.which("swift"):
                        code = """import PDFKit
let doc = PDFDocument(url:URL(fileURLWithPath:CommandLine.arguments[1]))!
print(doc.string ?? "")
"""
                        contents = subprocess.check_output(["swift","-e",code,str(self.root/f)],text=True)
                        self.assertIn("你也有份", "".join(contents.split()))
                        self.assertNotIn("file://",contents)
                else:
                    self.assertIn("你也有份。",data.decode())
                    self.assertIn("快门瞬态",data.decode())
                    self.assertNotIn(str(self.root),data.decode())
                    self.assertNotIn("羊光之下",data.decode())
        with self.assertRaises(ValueError):
            build(self.root)
        (self.root/"script.md").write_text("修改后的剧本")
        self.assertIn("重新导出",scan(self.root)[1]["manual"]["issue"])
