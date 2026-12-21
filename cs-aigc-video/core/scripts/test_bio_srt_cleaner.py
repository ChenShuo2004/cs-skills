"""Unit tests for packs/biography/scripts/bio_srt_cleaner.py."""

from __future__ import annotations

import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

BIO_SCRIPTS_DIR = Path(__file__).resolve().parents[2] / "packs" / "biography" / "scripts"
if str(BIO_SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(BIO_SCRIPTS_DIR))

from bio_srt_cleaner import clean_text, fmt_ms, process_srt, to_ms  # noqa: E402


class BioSrtCleanerTests(unittest.TestCase):
    def test_chinese_punctuation_cleanup(self) -> None:
        raw = "十一年前，他在北京开启了新征程！“梦想”，从未止步……（2015年）"
        cleaned = clean_text(raw, strip_punct=True, preserve_terms=[])
        self.assertEqual(cleaned, "十一年前 他在北京开启了新征程 梦想 从未止步 2015年")
        for ch in "，。！？；：“”‘’（）【】《》、…":
            self.assertNotIn(ch, cleaned)

    def test_preserve_english_apostrophe_and_terms_casing(self) -> None:
        raw = "eleven years ago, it's bank's proudest moment at spb and strategic committee!"
        cleaned = clean_text(
            raw,
            strip_punct=True,
            preserve_terms=["Eleven years ago", "Bank's", "SPB", "Strategic Committee"],
        )
        self.assertEqual(
            cleaned,
            "Eleven years ago it's Bank's proudest moment at SPB and Strategic Committee",
        )
        self.assertIn("it's", cleaned)
        self.assertIn("Bank's", cleaned)

    def test_keep_punct_mode_preserves_decimals_and_punctuation(self) -> None:
        raw = "Growth reached 12.5% in Q4, 2025."
        kept = clean_text(raw, strip_punct=False, preserve_terms=["Q4"])
        self.assertEqual(kept, "Growth reached 12.5% in Q4, 2025.")

        # Strip mode removes dots/commas cleanly without collapsing spaces awkwardly
        stripped = clean_text(raw, strip_punct=True, preserve_terms=["Q4"])
        self.assertEqual(stripped, "Growth reached 12 5% in Q4 2025")

    def test_timecode_conversion_and_negative_clamp(self) -> None:
        self.assertEqual(to_ms("01", "02", "03", "456"), 3_723_456)
        self.assertEqual(fmt_ms(3_723_456), "01:02:03,456")
        self.assertEqual(fmt_ms(-500), "00:00:00,000")

    def test_process_srt_positive_and_negative_shift(self) -> None:
        srt = (
            "1\n"
            "00:00:05,250 --> 00:00:09,750\n"
            "Welcome to spb, everyone!\n\n"
            "2\n"
            "00:00:10,000 --> 00:00:14,500\n"
            "他带领团队，走过风雨。\n"
        )
        shifted_pos = process_srt(srt, shift_seconds=13.5, strip_punct=True, preserve_terms=["SPB"])
        self.assertIn("00:00:18,750 --> 00:00:23,250", shifted_pos)
        self.assertIn("00:00:23,500 --> 00:00:28,000", shifted_pos)
        self.assertIn("Welcome to SPB everyone", shifted_pos)
        self.assertIn("他带领团队 走过风雨", shifted_pos)

        # Negative shift clamps at 00:00:00,000 rather than going negative
        shifted_neg = process_srt(srt, shift_seconds=-10.0, strip_punct=False, preserve_terms=[])
        self.assertIn("00:00:00,000 --> 00:00:00,000", shifted_neg)
        self.assertIn("00:00:00,000 --> 00:00:04,500", shifted_neg)

    def test_cli_utf8_bom_and_default_output_path(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            in_path = Path(tmp) / "memoir.srt"
            in_path.write_text(
                "\ufeff1\n00:00:01,000 --> 00:00:03,000\nhello, world!\n",
                encoding="utf-8",
            )
            proc = subprocess.run(
                [
                    sys.executable,
                    str(BIO_SCRIPTS_DIR / "bio_srt_cleaner.py"),
                    str(in_path),
                    "--shift",
                    "2.0",
                    "--preserve",
                    "Hello",
                ],
                capture_output=True,
                text=True,
            )
            self.assertEqual(proc.returncode, 0, proc.stderr)
            out_path = Path(tmp) / "memoir_cleaned.srt"
            self.assertTrue(out_path.is_file())
            text = out_path.read_text(encoding="utf-8")
            self.assertIn("00:00:03,000 --> 00:00:05,000", text)
            self.assertIn("Hello world", text)


if __name__ == "__main__":
    unittest.main()
