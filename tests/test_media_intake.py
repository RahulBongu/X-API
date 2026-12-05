#!/usr/bin/env python3
"""Tests for the media intake workflow (idempotency, honest inspection states)."""
from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import media_intake  # noqa: E402

PNG = b"\x89PNG\r\n\x1a\n" + b"\x00" * 32
MP4 = b"\x00\x00\x00\x18ftypmp42" + b"\x00" * 32


class TestMediaIntake(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self._registry = media_intake.REGISTRY
        self._deriv = media_intake.DERIVATIVES
        media_intake.REGISTRY = Path(self.tmp.name) / "registry.jsonl"
        media_intake.DERIVATIVES = Path(self.tmp.name) / "derivatives"
        self.png = Path(self.tmp.name) / "shot.png"
        self.png.write_bytes(PNG)
        self.mp4 = Path(self.tmp.name) / "clip.mp4"
        self.mp4.write_bytes(MP4)

    def tearDown(self):
        media_intake.REGISTRY = self._registry
        media_intake.DERIVATIVES = self._deriv
        self.tmp.cleanup()

    def reg(self, path, post_url=None):
        return media_intake.register(type("A", (), {"file": str(path), "post_url": post_url, "note": "test"})())

    def rec(self, mid, kind, findings="", method="read tool image view"):
        return media_intake.record(type("A", (), {"media_id": mid, "method": method,
                                                  "kind": kind, "findings": findings})())

    def test_register_is_idempotent(self):
        self.assertEqual(self.reg(self.png), 0)
        self.assertEqual(self.reg(self.png, "https://example.test/post/1"), 0)
        rows = media_intake.rows()
        self.assertEqual(len(rows), 1)
        self.assertIn("https://example.test/post/1", rows[0]["associated_urls"])
        self.assertFalse(rows[0]["inspected"])

    def test_classification(self):
        self.assertEqual(media_intake.classify(self.png), "image/png")
        self.assertEqual(media_intake.classify(self.mp4), "video/mp4")

    def test_inspection_lifecycle(self):
        self.reg(self.png)
        self.assertEqual(self.rec("M0001", "full", ""), 2)  # findings required
        self.assertEqual(self.rec("M0001", "full", "visible text: IR = IC x sqrt(N)"), 0)
        row = media_intake.rows()[0]
        self.assertTrue(row["inspected"])
        self.assertEqual(row["inspection"]["kind"], "full")
        self.assertTrue((media_intake.DERIVATIVES / "M0001.txt").exists())

    def test_video_metadata_only(self):
        self.reg(self.mp4)
        self.assertEqual(self.rec("M0001", "metadata", method="ffprobe not available"), 0)
        row = media_intake.rows()[0]
        self.assertFalse(row["inspected"])
        self.assertIn("No playback", row["limits"])

    def test_refuses_inspection_of_missing_file(self):
        self.reg(self.png)
        self.png.unlink()
        self.assertEqual(self.rec("M0001", "partial", "some findings"), 2)
        self.assertFalse(media_intake.rows()[0]["inspected"])

    def test_missing_file_registration(self):
        self.assertEqual(self.reg(Path(self.tmp.name) / "nope.png"), 2)


if __name__ == "__main__":
    unittest.main(verbosity=2)
