import json
import shutil
import tempfile
import unittest
from pathlib import Path

from film_review import capture, clip, pending, run
from project import load, package, review, scan


@unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"), "需 FFmpeg")
class FilmTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        shutil.copy(Path(__file__).resolve().parents[2] / "core/templates/shot-plan.json", self.root)
        self.movie = self.root/"test.mp4"
        run("ffmpeg","-v","error","-f","lavfi","-i","testsrc2=size=320x180:rate=25:duration=8",
            "-f","lavfi","-i","sine=frequency=440:duration=8","-c:v","libx264","-c:a","aac",str(self.movie))
        self.file = capture(self.root,"test.mp4","v1")
        self.path = "review/v1/review.json"
        self.rec = load(self.file)

    def save(self):
        self.file.write_text(json.dumps(self.rec))

    def test_frames_clip(self):
        self.assertEqual(len(pending(self.root,self.path)),4)
        self.assertEqual(len(list(self.file.parent.glob("*.jpg"))),6)
        out = clip(self.root,self.path,3,self.root/"cut.mp4")
        self.assertIn(b"audio",run("ffprobe","-v","error","-show_streams",str(out)))
        with self.assertRaises(ValueError):
            capture(self.root,"test.mp4","v1")

    def test_replace(self):
        self.movie.write_bytes(b"replacement")
        with self.assertRaisesRegex(ValueError,"替换"):
            pending(self.root,self.path)

    def test_revision(self):
        self.rec["issues"]=[dict(id="R01",shot="SH02",at=3.2,observed="test",fix="test",
                                 accept="test",status="open")]
        self.save()
        self.assertIn("连看 SH01、SH02",pending(self.root,self.path)[-1])
        v2 = capture(self.root,"test.mp4","v2",self.path)
        data = load(v2)
        self.assertEqual(data["issues"][0]["status"],"recheck")
        data["issues"]=[]
        v2.write_text(json.dumps(data))
        with self.assertRaisesRegex(ValueError,"遗漏"):
            pending(self.root,"review/v2/review.json")

    def test_gate(self):
        cfg=dict(name="测试",version="v1",scope="成片",deliver=["test.mp4"],
                 stages=[dict(id="film",label="审片",check="film",depends=[],files=["test.mp4",self.path])])
        (self.root/"project.json").write_text(json.dumps(cfg))
        self.assertEqual(scan(self.root)[1]["film"]["status"],"未就绪")
        for s in self.rec["shots"]:
            s.update(visual="fixture",sound="fixture")
        self.save()
        review(self.root,"film","approve","fixture only")
        self.assertTrue(package(self.root).exists())
        shutil.copy(self.movie,self.root/"old.mp4")
        cfg["stages"][0]["files"].append("old.mp4")
        cfg["deliver"]=["old.mp4"]
        (self.root/"project.json").write_text(json.dumps(cfg))
        review(self.root,"film","approve","fixture only")
        with self.assertRaisesRegex(ValueError,"匹配已审成片"):
            package(self.root)
        (self.file.parent/"001-0.jpg").unlink()
        self.assertEqual(scan(self.root)[1]["film"]["status"],"未就绪")

    def test_time(self):
        self.rec["issues"]=[dict(id="R01",shot="SH01",at=3,observed="test",fix="test",
                                 accept="test",status="open")]
        self.save()
        with self.assertRaisesRegex(ValueError,"时码"):
            pending(self.root,self.path)
