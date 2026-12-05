#!/usr/bin/env python3
"""Tests for target normalization and namespace isolation (no network, no X access)."""
from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import targets  # noqa: E402


class TestNormalize(unittest.TestCase):
    def test_username_forms(self):
        for raw, user in (("@RohOnChain", "rohonchain"), ("RohOnChain", "rohonchain"),
                          ("https://x.com/RohOnChain", "rohonchain"),
                          ("https://twitter.com/RohOnChain", "rohonchain")):
            t = targets.normalize(raw)
            self.assertEqual(t["kind"], "account")
            self.assertEqual(t["username"], user)
            self.assertEqual(t["canonical_key"], "account:rohonchain")

    def test_post_forms(self):
        for raw in ("https://x.com/RohOnChain/status/2042285940572635265",
                    "https://twitter.com/i/web/status/2042285940572635265",
                    "2042285940572635265"):
            t = targets.normalize(raw)
            self.assertEqual(t["kind"], "post")
            self.assertEqual(t["post_id"], "2042285940572635265")
            self.assertEqual(t["canonical_key"], "post:2042285940572635265")

    def test_placeholder_rejected(self):
        for raw in ("", "[PASTE ANY X USERNAME, PROFILE URL, POST URL, OR POST ID HERE]", "   "):
            with self.assertRaises(ValueError):
                targets.normalize(raw)

    def test_stable_ids(self):
        a = targets.normalize("@example_user")
        b = targets.normalize("https://x.com/example_user")
        self.assertEqual(a["target_id"], b["target_id"])
        self.assertEqual(targets.namespace(a), targets.namespace(b))


class TestNamespaces(unittest.TestCase):
    def test_legacy_reuse(self):
        t = targets.normalize("@RohOnChain")
        self.assertEqual(targets.namespace(t), ROOT)

    def test_isolated_init(self):
        old_root = targets.RESEARCH_ROOT
        with tempfile.TemporaryDirectory() as d:
            targets.RESEARCH_ROOT = Path(d) / "research"
            t = targets.normalize("@another_account")
            info = targets.init(t)
            self.assertTrue(info["created_target_json"])
            self.assertTrue((Path(info["database"])).exists())
            check = targets.check(t)
            self.assertEqual(check["records"], 0)
            self.assertEqual(check["identity_issues"], [])
            second = targets.init(t)
            self.assertFalse(second["created_target_json"])
        targets.RESEARCH_ROOT = old_root


if __name__ == "__main__":
    unittest.main(verbosity=2)
