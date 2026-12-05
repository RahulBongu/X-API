#!/usr/bin/env python3
"""Tests for the master-instruction archive artifacts (derived, no new scraping)."""
from __future__ import annotations

import json
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PY = sys.executable or "py"


def jl(name: str) -> list[dict]:
    p = ROOT / "data" / name
    return [json.loads(l) for l in p.read_text(encoding="utf-8").splitlines() if l.strip()]


class TestArchiveArtifacts(unittest.TestCase):
    def test_media_references_not_inspected(self):
        m = jl("media.jsonl")
        self.assertGreater(len(m), 50)
        self.assertTrue(all(x["inspected"] is False for x in m))
        self.assertTrue(all(x["access"] == "reference_only_not_fetched" for x in m))
        self.assertTrue(all(x["record_id"].startswith("R") for x in m))

    def test_resources_and_search_log(self):
        r = jl("resources.jsonl")
        s = jl("search_log.jsonl")
        self.assertGreaterEqual(len(r), 10)
        self.assertGreaterEqual(len(s), 8)
        self.assertTrue(any(x["status"].startswith("blocked") for x in s))
        self.assertTrue(any(x["status"] == "not_found" for x in s))

    def test_gaps_jsonl(self):
        g = jl("gaps.jsonl")
        self.assertEqual(len(g), 14)
        self.assertEqual(sum(1 for x in g if x["disposition"] == "resolved"), 4)
        self.assertEqual(sum(1 for x in g if x["disposition"] == "unresolved"), 4)

    def test_required_documents_exist(self):
        for name in ("profile.md", "executive_summary.md", "coverage_report.md", "timeline.md",
                     "topic_map.md", "important_posts.md", "important_threads.md",
                     "images_and_charts.md", "videos_and_audio.md", "technical_methods.md",
                     "claims_and_verification.md", "repositories_and_resources.md", "contradictions.md"):
            p = ROOT / name
            self.assertTrue(p.exists(), name)
            self.assertGreater(len(p.read_text(encoding="utf-8")), 80, name)

    def test_coverage_honesty(self):
        c = (ROOT / "coverage_report.md").read_text(encoding="utf-8")
        self.assertIn("T-2a3de4b6e152", c)
        self.assertIn("2016-06-09", c)
        self.assertIn("2026-12-05", c)
        self.assertIn("0 inspected", c)
        self.assertIn("No completeness score", c)
        v = (ROOT / "videos_and_audio.md").read_text(encoding="utf-8")
        self.assertIn("No video or audio was accessed", v)


if __name__ == "__main__":
    unittest.main(verbosity=2)
