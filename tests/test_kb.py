#!/usr/bin/env python3
"""Self-tests for the knowledge base. Uses a temporary DB; does not touch data/kb.sqlite3."""
from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import collect  # noqa: E402
import research_kb as kb  # noqa: E402


class TestSafety(unittest.TestCase):
    def test_x_hosts_blocked(self):
        for url in ("https://x.com/RohOnChain", "https://twitter.com/i/web/status/1",
                    "https://mobile.twitter.com/x", "https://t.co/abc", "https://pbs.twimg.com/media/x.jpg"):
            ok, reason = collect.is_permitted(url)
            self.assertFalse(ok, url)
            self.assertIn("blocked", reason)

    def test_permitted_host(self):
        ok, _ = collect.is_permitted("https://threadnavigator.com/thread/1/")
        self.assertTrue(ok)


class TestKB(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.db = Path(self.tmp.name) / "test.sqlite3"
        kb.DB = self.db
        kb.init_db()
        self.con = kb.connect()

    def tearDown(self):
        self.con.close()
        self.tmp.cleanup()

    def add(self, url, text, **kw):
        rec = {"canonical_url": url, "source_urls": [url], "source_type": kw.get("source_type", "thread_mirror"),
               "title": kw.get("title", "Test thread"), "author": "Roan", "handle": "@RohOnChain",
               "date_published": kw.get("date", "2026-05-13"), "date_precision": "day",
               "retrieval_notes": "test", "verification_status": "mirror_verbatim",
               "topics": kw.get("topics", ["Markov chains"]), "text": text}
        status = kb.upsert(self.con, rec)
        self.con.commit()
        return status

    def test_dedup_same_url_and_same_text(self):
        self.assertTrue(self.add("https://a.example/1", "Alpha beta Markov chain article").startswith("new:"))
        self.assertTrue(self.add("https://a.example/1", "Alpha beta Markov chain article").startswith("unchanged:"))

    def test_dedup_same_text_different_mirror(self):
        self.add("https://a.example/2", "Gamma delta Frank-Wolfe projection details")
        status = self.add("https://b.example/2", "Gamma delta Frank-Wolfe projection details")
        self.assertTrue(status.startswith("merged-duplicate:"), status)
        row = self.con.execute("SELECT also_urls FROM records WHERE id=?", (status.split(":")[1],)).fetchone()
        self.assertIn("https://b.example/2", row["also_urls"])

    def test_changed_text_creates_version(self):
        self.add("https://a.example/3", "Original version about Kelly criterion")
        status = self.add("https://a.example/3", "Revised version about Kelly criterion and sizing")
        self.assertTrue(status.startswith("new-version:"), status)
        old = self.con.execute("SELECT superseded FROM records WHERE canonical_url=?", ("https://a.example/3",)).fetchone()
        self.assertEqual(old["superseded"], 1)

    def test_import_without_url_is_idempotent(self):
        # Same text, no URL: the key must derive from content, not from time.
        first = self.add(None, "Unique text imported without a source URL.")
        second = self.add(None, "Unique text imported without a source URL.")
        self.assertTrue(first.startswith("new:"), first)
        self.assertTrue(second.startswith("unchanged:"), second)

    def test_fts_search_and_filters(self):
        self.add("https://a.example/4", "A long article about Bregman projection and arbitrage.",
                 source_type="rattibha_mirror", date="2026-04-08", topics=["arbitrage"])
        self.add("https://a.example/5", "A different article about neural networks.",
                 source_type="github_document", date="2026-07-01", topics=["AI"])
        mq, _ = kb.match_query("Bregman projection")
        rows = self.con.execute("SELECT r.id FROM records_fts f JOIN records r ON r.rowid=f.rowid WHERE records_fts MATCH ?", (mq,)).fetchall()
        self.assertEqual(len(rows), 1)
        args = type("A", (), {"type": "rattibha_mirror", "verification": None, "from_date": "2026-04-01",
                              "to_date": None, "topic": None, "author": None, "include_superseded": False})()
        where, params = kb.build_where(args)
        n = self.con.execute(f"SELECT COUNT(*) n FROM records r WHERE 1=1 {where}", params).fetchone()["n"]
        self.assertEqual(n, 1)

    def test_ask_citations(self):
        self.add("https://a.example/6", "The framework uses a Bregman projection to remove arbitrage from prices before execution.",
                 title="Projection method")
        original_ask = kb.ask
        args = type("A", (), {"query": "Bregman projection", "limit": 3, "per_record": 1,
                              "type": None, "verification": None, "from_date": None, "to_date": None,
                              "topic": None, "author": None, "include_superseded": False})()
        # capture stdout
        import io
        import contextlib
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            original_ask(args)
        out = buf.getvalue()
        self.assertIn("[R0001]", out)
        self.assertIn("https://a.example/6", out)
        self.assertIn("SOURCES", out)


if __name__ == "__main__":
    unittest.main(verbosity=2)
