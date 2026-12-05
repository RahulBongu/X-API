#!/usr/bin/env python3
"""Tests for the controlled evaluation suite (task coverage and honest metrics)."""
from __future__ import annotations

import json
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PY = sys.executable or "py"
TASKS = ROOT / "agent" / "eval_tasks.jsonl"
REQUIRED = {"existing_rohonchain", "exact_source_retrieval", "conflicting_observations",
            "unsupported_missing", "technical_reasoning", "citation_correctness",
            "tool_selection_failure", "image_analysis", "coding_task"}


class TestEvalSuite(unittest.TestCase):
    def test_task_set(self):
        tasks = [json.loads(l) for l in TASKS.read_text(encoding="utf-8").splitlines() if l.strip()]
        self.assertGreaterEqual(len(tasks), 25)
        self.assertEqual(len({t["id"] for t in tasks}), len(tasks), "duplicate task ids")
        cats = {t["category"] for t in tasks}
        self.assertTrue(REQUIRED <= cats, REQUIRED - cats)
        self.assertGreaterEqual(sum(1 for t in tasks if t.get("held_out")), 3)
        for t in tasks:
            self.assertTrue(t.get("expect") or t.get("forbid"), t["id"])

    def test_eval_runs_and_reports_metrics(self):
        proc = subprocess.run([PY, str(ROOT / "eval_agent.py")], capture_output=True, text=True,
                              encoding="utf-8", errors="replace", timeout=300)
        out = proc.stdout + proc.stderr
        self.assertIn("EVAL:", out)
        self.assertNotIn("Traceback", out)
        self.assertIn("held-out", out)
        results = json.loads((ROOT / "searches" / "eval_results.json").read_text(encoding="utf-8"))
        self.assertGreaterEqual(results["tasks"], 25)
        self.assertEqual(results["provider_comparison"].split(":")[0], "blocked")
        # Metrics must be real: citations checked by an independent validator.
        self.assertGreater(results["categories"]["existing_rohonchain"]["citation_checked"], 0)
        # A failure rate of 100% would indicate a broken harness.
        self.assertGreater(results["passed"], 0)
        for r in results["results"]:
            self.assertIn("latency_ms", r)
            self.assertIn("held_out", r)


if __name__ == "__main__":
    unittest.main(verbosity=2)
