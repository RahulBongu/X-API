#!/usr/bin/env python3
"""Tests for the build orchestrator (plan/check/record/verify) on temp state."""
from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import agent  # noqa: E402
import build_orchestrator as bo  # noqa: E402

SANDBOX = ROOT / "sandbox" / "citation_checker"


def ns(**kw):
    return type("A", (), kw)()


class TestBuildOrchestrator(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self._build = bo.BUILD
        self._memory = agent.MEMORY
        bo.BUILD = Path(self.tmp.name) / "build"
        agent.MEMORY = Path(self.tmp.name) / "memory.jsonl"

    def tearDown(self):
        bo.BUILD = self._build
        agent.MEMORY = self._memory
        self.tmp.cleanup()

    def make_plan(self):
        bo.plan(ns(slug="demo", request="Build a citation validator that checks [R####] citations against knowledge-base records. It must report unknown IDs.",
                   project=str(SANDBOX), target="@RohOnChain"))
        return bo.load("demo")

    def test_plan_maps_every_requirement(self):
        d = self.make_plan()
        self.assertGreaterEqual(len(d["requirements"]), 2)
        for r in d["requirements"]:
            self.assertIn(r["classification"], ("A", "B", "C"))
            if r["classification"] in ("A", "B"):
                self.assertTrue(r["evidence"], r["id"])
            if r["classification"] in ("B", "C"):
                self.assertTrue(r["assumption"], r["id"])

    def test_check_and_record(self):
        self.make_plan()
        self.assertEqual(bo.check(ns(slug="demo")), 0)
        bo.record(ns(slug="demo", decision="regex + URL presence", rationale="test",
                     files=["sandbox/citation_checker/citation_checker.py"], test="unittest"))
        d = bo.load("demo")
        self.assertEqual(d["status"], "implemented")
        self.assertEqual(len(d["design_decisions"]), 1)

    def test_verify_against_real_sandbox(self):
        self.make_plan()
        rc = bo.verify(ns(slug="demo", project=str(SANDBOX), timeout=120))
        self.assertEqual(rc, 0)
        d = bo.load("demo")
        self.assertEqual(d["status"], "verified")
        self.assertTrue(d["verifications"][-1]["passed"])
        self.assertGreaterEqual(d["verifications"][-1]["tests_run"], 7)

    def test_verify_failing_project(self):
        with tempfile.TemporaryDirectory() as t:
            proj = Path(t)
            (proj / "mod.py").write_text("def f():\n    return 1\n", encoding="utf-8")
            (proj / "test_mod.py").write_text("import unittest\nfrom mod import f\nclass T(unittest.TestCase):\n    def test_x(self):\n        self.assertEqual(f(), 2)\n", encoding="utf-8")
            self.make_plan()
            rc = bo.verify(ns(slug="demo", project=str(proj), timeout=120))
            self.assertEqual(rc, 1)
            self.assertEqual(bo.load("demo")["status"], "verification_failed")

    def test_check_rejects_unknown_record(self):
        d = self.make_plan()
        d["requirements"][0]["evidence"] = ["R9999"]
        bo.save(d)
        self.assertEqual(bo.check(ns(slug="demo")), 1)


if __name__ == "__main__":
    unittest.main(verbosity=2)
