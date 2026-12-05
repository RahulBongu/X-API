#!/usr/bin/env python3
"""Regression tests for the AI research agent (offline, no X access)."""
from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import agent  # noqa: E402

PY = sys.executable or "py"


class TestAgent(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self._old_memory = agent.MEMORY
        agent.MEMORY = Path(self.tmp.name) / "memory.jsonl"

    def tearDown(self):
        agent.MEMORY = self._old_memory
        self.tmp.cleanup()

    def test_retrieval_and_citations(self):
        out = agent.run_ask("Bregman projection theorem")
        self.assertIn(out["evidence_label"], ("MIXED EVIDENCE (see source labels)",
                                             "MIRROR-ATTRIBUTED (unverified attribution)",
                                             "VERIFIED PRIMARY EVIDENCE"))
        ids = [s["id"] for s in out["sources"]]
        self.assertTrue(ids, "no sources")
        for s in out["sources"]:
            self.assertRegex(s["id"], r"^R\d{4}$")
            self.assertTrue(s["url"].startswith("https://"))
        self.assertIn("R0039", ids)

    def test_uncertainty_labels(self):
        self.assertEqual(agent.run_ask("quantum banana teleportation")["evidence_label"], "NO EVIDENCE")
        self.assertEqual(agent.run_ask("exact 12 steps", target="2042285940572635265")["evidence_label"],
                         "INSUFFICIENT EVIDENCE")
        self.assertEqual(agent.run_ask("What did the author post in December 2026?")["evidence_label"], "NO EVIDENCE")

    def test_target_scoping(self):
        kept = agent.run_ask("Markov", target="2042285940572635265")
        self.assertEqual([s["id"] for s in kept["sources"]][0], "R0037")
        absent = agent.run_ask("anything", target="9999999999999999999")
        self.assertEqual(absent["evidence_label"], "NO EVIDENCE")

    def test_memory_is_idempotent(self):
        agent.run_ask("Bregman projection")
        agent.run_ask("Bregman projection")
        rows = [json.loads(l) for l in agent.MEMORY.read_text(encoding="utf-8").splitlines() if l.strip()]
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["times_asked"], 2)
        agent.run_ask("Kelly sizing")
        rows = [json.loads(l) for l in agent.MEMORY.read_text(encoding="utf-8").splitlines() if l.strip()]
        self.assertEqual(len(rows), 2)

    def test_conflict_and_card_tools(self):
        conflict = agent.run_ask("What conflicts exist about follower count?")
        self.assertIn("OBS002", json.dumps(conflict, ensure_ascii=False))
        card = agent.run_ask("Show card TC03")
        blob = json.dumps(card, ensure_ascii=False)
        self.assertIn("TC03", blob)
        self.assertIn("Analyst-derived verification", blob)

    def test_no_code_execution_or_network(self):
        src = (ROOT / "agent.py").read_text(encoding="utf-8")
        for banned in ("exec(", "eval(", "subprocess", "os.system", "urllib.request", "requests."):
            self.assertNotIn(banned, src, banned)

    def test_math_notation_normalization(self):
        # sqrt in the question must score against the article's √N notation (E17).
        out = agent.run_ask("What does IR = IC sqrt N assume about signals?")
        self.assertIn("R0035", [s["id"] for s in out["sources"]])

    def test_strict_matches_fill_with_ranked_or_candidates(self):
        # The strict AND query finds 3 records; R0040 must still fill the context (E18).
        out = agent.run_ask("Baum-Welch Viterbi hidden Markov")
        self.assertIn("R0040", [s["id"] for s in out["sources"]])

    def test_incidental_single_term_match_is_rejected(self):
        out = agent.run_ask("quantum banana teleportation")
        self.assertEqual(out["evidence_label"], "NO EVIDENCE")

    def test_tool_failure_is_reported_not_fatal(self):
        from unittest import mock
        with mock.patch.object(agent, "tool_search_kb", side_effect=RuntimeError("simulated outage")):
            out = agent.run_ask("Bregman projection")
        blob = json.dumps(out, ensure_ascii=False)
        self.assertIn("simulated outage", blob)
        self.assertIn("failed", blob)
        self.assertEqual(out["evidence_label"], "NO EVIDENCE")

    def test_no_secret_leakage(self):
        out = agent.run_ask("Bregman projection")
        blob = json.dumps(out, ensure_ascii=False)
        for secret in ("API_KEY", "TOKEN=", "SECRET", "PASSWORD"):
            self.assertNotIn(secret, blob)
        rows = agent.MEMORY.read_text(encoding="utf-8")
        self.assertNotIn("API_KEY", rows)

    def test_golden_eval_passes(self):
        proc = subprocess.run([PY, str(ROOT / "agent.py"), "eval"], capture_output=True,
                              text=True, encoding="utf-8")
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        self.assertIn("EVAL:", proc.stdout)


if __name__ == "__main__":
    unittest.main(verbosity=2)
