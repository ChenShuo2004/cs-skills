import json
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

from PIL import Image
from animatic import build, frame, prepare
from project import load


class PreviewTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        for p in (Path(__file__).resolve().parents[1]/"templates").glob("*.json"):
            shutil.copy(p,self.root)
        self.out = self.root/"preview"

    def test_draft_only(self):
        self.assertEqual(frame(2.5),63)
        for mode in ("client","internal"):
            with self.assertRaises(ValueError):
                build(self.root,self.out,mode)
        self.assertFalse(self.out.exists())

    def test_cut(self):
        source = self.root/"asset-manifest.json"
        manifest = load(source)
        for a in manifest["assets"]:
            path = self.root/(a["id"]+".png")
            Image.new("RGB",(320,180),"red" if a["id"]=="SH01" else "blue").save(path)
            if a["kind"] == "character":
                a["view_review"] = dict(version=a["version"], expected=["front"],
                                        observed=["front"], identity=True, anatomy=True, layout=True)
            a.update(file=str(path),status="approved",review_note="fixture",
                     source_versions={k:"v1" for k in a["depends_on"]})
            if a["id"]=="D01":
                a["video_ref_file"]=str(self.root/"S01.png")
        source.write_text(json.dumps(manifest))
        sig = prepare(self.root,True)[-1]["signatures"]
        for a in manifest["assets"]:
            a["approval_hash"] = sig[a["id"]]
        source.write_text(json.dumps(manifest))
        with self.assertRaisesRegex(ValueError,"外发"):
            build(self.root,self.out,"client")
        book = self.root/"delivery.json"
        book.write_text(json.dumps(dict(load(book),public_assets=["SH01","SH02"])))
        build(self.root,self.out,"client")
        files = list(self.out.iterdir())
        self.assertEqual(len(files),1)
        pixels = subprocess.check_output(["ffmpeg","-v","error","-i",str(files[0]),"-vf",
            "crop=2:2:960:540,format=rgb24","-f","rawvideo","-"])
        self.assertEqual(len(pixels),200*12)
        self.assertEqual([pixels[i]>200 for i in range(0,len(pixels),12)],[True]*75+[False]*125)
        with self.assertRaises(ValueError):
            build(self.root,self.out,"client")
        Image.new("RGB",(120,90),"green").save(self.root/"SH01.png")
        with self.assertRaisesRegex(ValueError,"变更"):
            build(self.root,self.root/"next","client")
