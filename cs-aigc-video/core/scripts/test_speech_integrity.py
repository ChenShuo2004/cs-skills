#!/usr/bin/env python3
"""回归：审定全文与节点提示词之间的漏句、改词和分配错误。"""

import copy
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from gala_prompt_builder import estimate_node_duration
from speech_integrity import parse_speech
from validate_gala_sop import validate_markdown

BASE = Path(__file__).resolve().parent.parent
SKILL_ROOT = BASE.parent
SCRIPTS = BASE / "scripts"
GALA_EXAMPLES = SKILL_ROOT / "packs/gala/examples"


class SpeechIntegrityTests(unittest.TestCase):
    def setUp(self):
        self.md = (GALA_EXAMPLES / "delivery-sop-sample.md").read_text()
        self.ledger = json.loads((GALA_EXAMPLES / "delivery-sop-speech-ledger.json").read_text())

    def check_bad(self, md=None, ledger=None):
        errors, _, summary = validate_markdown(md if md is not None else self.md,
                                              speech_ledger=ledger if ledger is not None else self.ledger)
        self.assertTrue(errors)
        self.assertEqual(summary["speech_coverage"], "failed")
        return errors

    def test_full_coverage_and_unverified_status(self):
        errors, _, result = validate_markdown(self.md, speech_ledger=self.ledger)
        self.assertEqual(errors, [])
        self.assertEqual(result["speech_coverage"], "verified")
        self.assertEqual(validate_markdown(self.md)[2]["speech_coverage"], "not_checked")

    def test_missing_whole_sentence_and_changed_word(self):
        self.check_bad(self.md.replace('台词：“走，今夜咱们坐主桌！”', '台词：“走！”'))
        self.check_bad(self.md.replace('台词：“走，今夜咱们坐主桌！”', '台词：“走，今晚咱们坐主桌！”'))
        self.check_bad(self.md.replace('5.0–7.0 秒｜老板 / 对身旁同伴与前方镜头 / 台词：“走，今夜咱们坐主桌！”', '5.0–7.0 秒｜老板 / 对身旁同伴与前方镜头 / 台词：“待补”'))
        line = next(l for l in self.md.splitlines() if l.startswith('5.0–7.0 秒｜老板'))
        self.check_bad(self.md.replace(line, ''))  # 删除完整时间行，结构仍可通过但覆盖必须失败。

    def test_wrong_speaker_channel_node_and_time(self):
        for field, value in (("node", "N99"), ("start", 5.1)):
            ledger = copy.deepcopy(self.ledger)
            ledger["lines"][3]["parts"][0][field] = value
            self.check_bad(ledger=ledger)
        for field, value in (("speaker", "销售"), ("channel", "narration")):
            ledger = copy.deepcopy(self.ledger)
            ledger["lines"][3][field] = value
            self.check_bad(ledger=ledger)

    def test_duplicate_reorder_and_unallocated_source(self):
        for change in ("duplicate", "reorder", "unallocated", "truncated"):
            ledger = copy.deepcopy(self.ledger)
            if change == "duplicate":
                ledger["lines"].append(copy.deepcopy(ledger["lines"][0]))
            elif change == "reorder":
                ledger["lines"][1:3] = reversed(ledger["lines"][1:3])
            elif change == "unallocated":
                ledger["lines"][0]["parts"] = []
            else:
                ledger["lines"][0]["text"] += "这句不能漏掉。"
            self.check_bad(ledger=ledger)

    def test_split_source_across_nodes_preserves_full_text(self):
        ledger = copy.deepcopy(self.ledger)
        first, second = ledger["lines"][3:5]
        self.assertNotEqual(first["parts"][0]["node"], second["parts"][0]["node"])
        first["text"] += second["text"]
        first["parts"] += second["parts"]
        del ledger["lines"][4]
        self.assertEqual(validate_markdown(self.md, speech_ledger=ledger)[0], [])
        first["parts"].pop()
        self.check_bad(ledger=ledger)

    def test_empty_missing_quotes_multi_speaker_and_negative_time(self):
        for text in ('', '1–3 秒｜老板 / 台词：', '1–3 秒｜老板 / 台词：“……”',
                     '1–3 秒｜甲乙 / 台词：甲：“好！”乙：“走！”',
                     '无。\n1–3 秒｜老板 / 台词：“走！”',
                     '语言：普通话\n老板 / 台词：“走！”'):
            self.assertTrue(parse_speech(text, "dialogue")[1], text)
        self.assertEqual(parse_speech('无（所有角色闭口）。', 'dialogue')[1], [])
        self.check_bad(self.md.replace('5.0–7.0 秒｜老板', '-1–7.0 秒｜老板'))

    def test_speech_capacity_overlap_and_empty_module(self):
        for old, new in (('5.0–7.0 秒｜老板', '5.0–5.1 秒｜老板'),
                         ('2.8–3.8 秒｜设计', '2.5–3.8 秒｜设计'),
                         ('【角色台词】\n无（纯空景无人镜头，全程无任何角色说话）。', '【角色台词】\n')):
            self.assertIn(old, self.md)
            self.check_bad(self.md.replace(old, new))

    def test_oversized_duration_is_not_clamped_into_valid_recommendation(self):
        result = estimate_node_duration(dialogue_chars=300, pace="warm")
        self.assertFalse(result["single_node_feasible"])
        self.assertIsNone(result["recommended_duration_sec"])
        self.assertGreater(result["required_duration_sec"], 30)
        proc = subprocess.run([sys.executable, str(SCRIPTS / 'gala_prompt_builder.py'),
                               'calc-duration', '--dialogue-chars', '300', '--json'], capture_output=True, text=True)
        self.assertEqual(proc.returncode, 1)
        self.assertTrue(json.loads(proc.stdout)["overflow_30s"])

    def test_export_rejects_missing_dialogue_before_writing_files(self):
        from export_pdf_bible import make_sample_data
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            data = make_sample_data('回归台词', '测试企业', 'editorial-warm', 'v1', 60)
            data["shots"][0]["dialogue"] = ''
            config, output = root / 'input.json', root / 'output.md'
            config.write_text(json.dumps(data, ensure_ascii=False))
            proc = subprocess.run([sys.executable, str(SCRIPTS / 'export_pdf_bible.py'), 'build',
                                   str(config), '--skip-pdf', '--rules', 'none', '--out-md', str(output)],
                                  capture_output=True, text=True)
            self.assertEqual(proc.returncode, 1, proc.stdout + proc.stderr)
            self.assertIn('正文为空', proc.stderr)
            self.assertFalse(output.exists())

    def test_export_checks_the_same_ledger_before_writing_files(self):
        from export_pdf_bible import make_sample_data
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            data = make_sample_data('回归台词', '测试企业', 'editorial-warm', 'v1', 60)
            # 用明确无声的节点构建小型导出正样本，随后添加未落镜的原稿句子。
            for shot in data['shots']:
                shot['dialogue'] = '无（本镜无角色人声）。'
                shot['narration'] = '无（本镜无旁白）。'
            data['speech_ledger'] = {'script_version': 'test-v1', 'lines': []}
            config, output = root / 'input.json', root / 'output.md'
            config.write_text(json.dumps(data, ensure_ascii=False))
            cmd = [sys.executable, str(SCRIPTS / 'export_pdf_bible.py'), 'build', str(config),
                   '--skip-pdf', '--rules', 'none', '--out-md', str(output)]
            proc = subprocess.run(cmd, capture_output=True, text=True)
            self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
            self.assertIn('verified', proc.stdout)
            original = output.read_bytes()
            data['speech_ledger']['lines'] = copy.deepcopy(self.ledger['lines'])
            config.write_text(json.dumps(data, ensure_ascii=False))
            proc = subprocess.run(cmd, capture_output=True, text=True)
            self.assertEqual(proc.returncode, 1, proc.stdout + proc.stderr)
            self.assertIn('未落入提示词', proc.stderr)
            self.assertEqual(output.read_bytes(), original)


if __name__ == '__main__':
    unittest.main()
