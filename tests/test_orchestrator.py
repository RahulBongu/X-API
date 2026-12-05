#!/usr/bin/env python3
"""Tests for the research orchestrator (state, retries, coverage). No network."""
from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import agent  # noqa: E402
import orchestrator  # noqa: E402
import targets  # noqa: E402


class TestOrchestrator(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self._state = orchestrator.STATE_DIR
        self._memory = agent.MEMORY
        orchestrator.STATE_DIR = Path(self.tmp.name) / "state"
        agent.MEMORY = Path(self.tmp.name) / "memory.jsonl"
        self.t = targets.normalize("@RohOnChain")

    def tearDown(self):
        orchestrator.STATE_DIR = self._state
        agent.MEMORY = self._memory
        self.tmp.cleanup()

    def test_full_run_all_steps_done(self):
        state = orchestrator.init(self.t, force=True)
        self.assertEqual(len(state["steps"]), 7)
        state = orchestrator.run(self.t)
        self.assertEqual([s["status"] for s in state["steps"]], ["done"] * 7)
        inv = state["steps"][1]["evidence"]
        import sqlite3
        n = sqlite3.connect(ROOT / "data" / "kb.sqlite3").execute("SELECT COUNT(*) FROM records").fetchone()[0]
        self.assertEqual(inv["records"], n)
        self.assertEqual(inv["first_date"], "2016-06-09")
        self.assertEqual(state["steps"][3]["evidence"]["media_inspected"], 0)
        self.assertIn("R0039", state["steps"][4]["evidence"]["citations"])

    def test_rerun_does_not_repeat_done_steps(self):
        orchestrator.init(self.t, force=True)
        orchestrator.run(self.t)
        state = orchestrator.run(self.t)
        self.assertTrue(all(s["attempts"] == 1 for s in state["steps"]))

    def test_retry_resets_only_one_step(self):
        orchestrator.init(self.t, force=True)
        orchestrator.run(self.t)
        state = orchestrator.load(self.t)
        hit = [s for s in state["steps"] if s["id"] == "S05"][0]
        hit.update(status="pending", attempts=0, last_error=None)
        orchestrator.save(state)
        state = orchestrator.run(self.t)
        s05 = [s for s in state["steps"] if s["id"] == "S05"][0]
        self.assertEqual(s05["status"], "done")
        self.assertEqual(s05["attempts"], 1)

    def test_failure_is_retried_then_blocked(self):
        orchestrator.init(self.t, force=True)
        state = orchestrator.load(self.t)
        step = state["steps"][0]
        step["kind"] = "does_not_exist"
        orchestrator.save(state)
        state = orchestrator.run(self.t)          # attempt 1 -> failed
        self.assertEqual(state["steps"][0]["status"], "failed")
        state = orchestrator.run(self.t)          # attempt 2 -> blocked
        self.assertEqual(state["steps"][0]["status"], "blocked")
        self.assertEqual(state["steps"][0]["attempts"], orchestrator.MAX_ATTEMPTS)
        self.assertIn("unknown step kind", state["steps"][0]["last_error"])

    def test_state_is_persisted_json(self):
        orchestrator.init(self.t, force=True)
        p = orchestrator.state_path(self.t)
        self.assertTrue(p.exists())
        data = json.loads(p.read_text(encoding="utf-8"))
        self.assertEqual(data["target"]["canonical_key"], "account:rohonchain")


if __name__ == "__main__":
    unittest.main(verbosity=2)
