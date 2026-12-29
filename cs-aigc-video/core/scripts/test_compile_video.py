import json
import unittest
import tempfile
from pathlib import Path

from compile_video import compile_pack


class VideoTest(unittest.TestCase):
    def setUp(self):
        root = Path(__file__).resolve().parents[1] / "templates"
        self.args = [json.loads((root / (n+".json")).read_text(encoding="utf-8"))
                     for n in ("shot-plan", "asset-manifest", "video-direction", "speech-ledger")]
        self.plan, self.manifest, self.direct, self.ledger = self.args

    def draft(self):
        return compile_pack(*self.args, draft=True)["nodes"]

    def test_example(self):
        n = self.draft()[0]
        self.assertEqual(n["refImages"], [])
        self.assertEqual(n["prompt"].count("你也有份。"), 1)
        self.assertIn("【限制】", n["prompt"])

    def test_review_pack(self):
        with tempfile.TemporaryDirectory() as tmp:
            for a in self.manifest["assets"]:
                f = Path(tmp) / a["id"]
                f.write_text("test only")
                if a["kind"] == "character":
                    a["view_review"] = dict(version=a["version"], expected=["front"],
                                            observed=["front"], identity=True, anatomy=True, layout=True)
                a.update(status="approved", review_note="test", file=str(f),
                         source_versions={k:"v1" for k in a["depends_on"]})
            clean = Path(tmp) / "clean"
            clean.write_text("test only")
            next(a for a in self.manifest["assets"] if a["id"]=="D01")["video_ref_file"] = str(clean)
            node = compile_pack(*self.args)["nodes"][0]
            self.assertEqual([Path(f).name for f in node["refImages"]],
                             ["C01","C02","S01","P01","clean","SH01","SH02"])

    def test_conflict_blocks_formal(self):
        self.direct["nodes"]["N01"]["timeline"][1]["camera"] = "固定机位"
        self.assertEqual(compile_pack(*self.args,draft=True)["risks"][0]["code"], "CAMERA")
        from unittest.mock import patch
        gate = {"nodes":{"N01":{"pending":[],"refs":[]}}}
        with patch("compile_video.inspect", return_value=gate):
            with self.assertRaisesRegex(ValueError,"提示词冲突"):
                compile_pack(*self.args)

    def test_overlap(self):
        part = self.ledger["lines"][0]["parts"][0]
        self.ledger["lines"].append(dict(id="L02", speaker="旁白", channel="narration",
                                          text="此刻", parts=[dict(part, text="此刻")]))
        with self.assertRaisesRegex(ValueError, "重叠"):
            self.draft()

    def test_block(self):
        with self.assertRaisesRegex(ValueError, "图片未就绪"):
            compile_pack(*self.args)

    def test_missing(self):
        self.ledger["lines"] = []
        with self.assertRaisesRegex(ValueError, "台词"):
            self.draft()

    def test_wrong_speaker(self):
        self.ledger["lines"][0]["character"] = "C99"
        with self.assertRaisesRegex(ValueError, "未出场"):
            self.draft()

    def test_map(self):
        self.plan["nodes"][0]["refs"].remove("D01")
        with self.assertRaisesRegex(ValueError, "地图"):
            self.draft()

    def test_empty(self):
        node = self.plan["nodes"][0]
        node["refs"] = ["S01"]
        node["shots"] = [dict(node["shots"][0], end=8, assets=["S01"], lines=[])]
        self.ledger["lines"] = []
        self.direct["nodes"]["N01"]["timeline"] = [dict(shot="SH01",end=8,camera="固定",action="幕布微动")]
        self.assertIn("无人空景", self.draft()[0]["prompt"])

    def test_split(self):
        node = self.plan["nodes"][0]
        shots = node["shots"]
        shots[0]["end"] = shots[1]["start"] = 4
        shots[1]["lines"] = ["L01"]
        self.plan["nodes"] = [dict(node,id=f"N0{i}",shots=[sh],refs=sh["assets"])
                              for i,sh in enumerate(shots,1)]
        info = self.direct["nodes"]["N01"]
        self.direct["nodes"] = {n["id"]:dict(info,audio_events=[],timeline=[dict(shot=n["shots"][0]["id"],
            end=4,camera="固定",action="看向同伴")]) for n in self.plan["nodes"]}
        self.ledger["lines"][0]["parts"] = [dict(node="N01",start=3,end=4,text="你也"),
                                             dict(node="N02",start=0,end=1,text="有份。")]
        nodes = self.draft()
        self.assertIn("0–1 秒", nodes[1]["prompt"])
        self.assertIn("有份。", nodes[1]["prompt"])

    def test_directing(self):
        n = self.draft()[0]
        for phrase in ("顺视线切", "前臂略沉", "短距离右移", "袖口轻擦"):
            self.assertIn(phrase, n["prompt"])
        self.assertIn("快门瞬态", n["edit"])
        self.assertNotIn("快门瞬态", n["prompt"])

    def test_wrong_actor(self):
        self.direct["nodes"]["N01"]["timeline"][0]["acting"]["C99"] = "点头"
        with self.assertRaisesRegex(ValueError, "表演角色"):
            self.draft()

    def test_false_cut(self):
        steps = self.direct["nodes"]["N01"]["timeline"]
        steps[2]["transition"] = dict(steps[1]["transition"], **{"from":"SH02"})
        with self.assertRaisesRegex(ValueError, "转场"):
            self.draft()

    def test_sound_limit(self):
        self.direct["nodes"]["N01"]["audio_events"][0]["end"] = 9
        with self.assertRaisesRegex(ValueError, "声点"):
            self.draft()

    def test_music(self):
        self.direct["nodes"]["N01"]["audio_events"] = [dict(layer="music",start=0,end=3,cue="钢琴")]
        self.assertIn("降低伴奏",self.draft()[0]["prompt"])

    def test_old_format(self):
        info = self.direct["nodes"]["N01"]
        del info["edit"], info["audio_events"]
        for step in info["timeline"]:
            for key in ("acting", "move", "transition"):
                step.pop(key, None)
        self.assertNotIn("edit", self.draft()[0])


class FixedPromptTest(unittest.TestCase):
    def test_each_segment(self):
        obj = VideoTest()
        obj.setUp()
        prompt = obj.draft()[0]["prompt"]
        for name in ("景别","机位","运镜","画面","动作","环境动态","结束画面"):
            self.assertEqual(prompt.count("\n"+name+"："),3)
        self.assertIn("14. 视频结尾",prompt)
        self.assertNotIn("待确认",prompt)
        del obj.direct["nodes"]["N01"]["timeline"][0]["opening"]
        self.assertIn("画面：待确认",obj.draft()[0]["prompt"])

    def test_director_enhancements(self):
        obj = VideoTest()
        obj.setUp()
        obj.direct["acting_fingerprints"] = {"C01": "紧张时先收右手与肩线，视线落目标再收回"}
        obj.direct["voice_profiles"] = {"C01": "沉稳低音｜音量中/语速稳/尾音收"}
        node = obj.direct["nodes"]["N01"]
        node["lighting"] = {"master": "西侧柔光前上方落向舞台", "change": "快门亮闪后衰减回归母状态"}
        node["lens"] = {"focal": "关系镜 45mm，特写 75mm", "dof": "中景深，眼神与杯沿可读"}
        node["blocking"] = "以红幕中心为参照，C01 在左，C02 在右，间距半臂"
        node["timeline"][0]["focal"] = "45mm"
        node["timeline"][0]["focus"] = "初始焦点在 C01 双眼"
        node["timeline"][0]["physics"] = "举杯时前臂微沉显出金属重量，衣摆延迟半拍回落"
        part = obj.ledger["lines"][0]["parts"][0]
        part["delivery"] = "音量中/语速稳/气息轻/咬字清楚/尾音收"
        part["offscreen"] = True
        part["listener_silent"] = ["C02"]
        prompt = obj.draft()[0]["prompt"]
        for expected in (
            "光线母状态：西侧柔光前上方落向舞台",
            "光线变化与回归：快门亮闪后衰减回归母状态",
            "焦段与透视母状态：关系镜 45mm，特写 75mm",
            "空间基准与站位：以红幕中心为参照",
            "表演指纹：紧张时先收右手与肩线",
            "固定声线：沉稳低音",
            "双人中景（45mm）",
            "焦点与景深：初始焦点在 C01 双眼",
            "受力与惯性：举杯时前臂微沉显出金属重量",
            "（画外续说）",
            "配音五维：音量中/语速稳/气息轻/咬字清楚/尾音收",
            "画内听者（C02）全程闭口不发声",
        ):
            self.assertIn(expected, prompt)
