#!/usr/bin/env python3
"""Phase 5 retrieval tests: 20 questions plus structural checks.

Uses subprocesses against the real read-only corpus for answers, and a temp DB
for import mutations. Every `ask` citation is validated against the DB.
"""
from __future__ import annotations

import json
import re
import sqlite3
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import research_kb as kb  # noqa: E402

PY = sys.executable or "py"
DB = ROOT / "data" / "kb.sqlite3"
QUESTIONS = [q.strip() for q in (ROOT / "searches" / "questions.txt").read_text(encoding="utf-8").splitlines() if q.strip()]


def run(args: list[str]) -> str:
    p = subprocess.run([PY, str(ROOT / "research_kb.py")] + args, capture_output=True,
                       text=True, encoding="utf-8", errors="replace")
    return (p.stdout or "") + (p.stderr or "")


def record_map() -> dict:
    con = sqlite3.connect(DB)
    con.row_factory = sqlite3.Row
    out = {r["id"]: dict(r) for r in con.execute("SELECT * FROM records")}
    con.close()
    return out


class TestQuestions(unittest.TestCase):
    def test_at_least_twenty_questions(self):
        self.assertGreaterEqual(len(QUESTIONS), 20, len(QUESTIONS))

    def test_all_questions_produce_output(self):
        for q in QUESTIONS:
            out = run(["ask", q, "--limit", "4", "--per-record", "2"])
            self.assertTrue(out.strip(), q)
            self.assertIn("QUESTION:", out)

    def test_citations_identify_real_sources(self):
        recs = record_map()
        for q in QUESTIONS:
            out = run(["ask", q, "--limit", "4", "--per-record", "2"])
            cited = set(re.findall(r"\[(R\d{4})\]", out))
            for rid in cited:
                self.assertIn(rid, recs, f"{q}: unknown citation {rid}")
            # Every cited record's URL must appear in the SOURCES section.
            tail = out.split("SOURCES (original URLs and provenance):")[-1]
            for rid in cited:
                self.assertIn(f"[{rid}]", tail, f"{q}: no source block for {rid}")
                block = re.search(rf"\[{rid}\].*?(?=\n  \[R|\Z)", tail, re.S)
                self.assertIsNotNone(block, f"{q}: unparsable source block for {rid}")
                self.assertIn(recs[rid]["canonical_url"], block.group(0), f"{q}: wrong URL for {rid}")

    def test_exact_phrase(self):
        out = run(["search", '"Bregman divergence"', "--limit", "5"])
        self.assertIn("RESULTS:", out)
        self.assertNotIn("RESULTS: 0", out)
        self.assertTrue(any(x in out for x in ("R0039", "R0012")))

    def test_concept_search(self):
        out = run(["ask", "Frank Wolfe conditional gradient", "--limit", "4", "--per-record", "1"])
        self.assertIn("R0039", out)
        self.assertIn("arxiv.org", out)

    def test_evidence_labels(self):
        out = run(["search", "Bregman", "--tier", "A", "--limit", "5"])
        self.assertIn("evidence=A/", out)
        self.assertNotIn("evidence=B/", out)

    def test_source_url_and_date(self):
        out = run(["ask", "Markov regime transition matrix", "--id", "R0034", "--limit", "2"])
        self.assertIn("https://en.rattibha.com/thread/2054217651015340148", out)
        self.assertIn("2026-05-13", out)
        self.assertIn("evidence=B/full", out)

    def test_conflicting_claims_preserved(self):
        obs = [json.loads(l) for l in (ROOT / "data" / "observations.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
        recs = record_map()
        by_id = {o["id"]: o for o in obs}
        self.assertEqual(len(by_id["OBS001"]["values"]), 2)
        self.assertEqual(len(by_id["OBS002"]["values"]), 3)
        for o in obs:
            for v in o["values"]:
                for rid in v.get("source_records", []):
                    self.assertIn(rid, recs, f"{o['id']} cites missing record {rid}")

    def test_inaccessible_and_incomplete(self):
        out = run(["ask", "exact 12 steps", "--id", "R0037", "--limit", "3"])
        self.assertIn("INSUFFICIENT EVIDENCE", out)
        self.assertNotIn("Step 1.", out)
        self.assertIn("https://en.rattibha.com/thread/2042285940572635265", out)
        self.assertIn("12-step", (ROOT / "data" / "limitations.md").read_text(encoding="utf-8"))

    def test_absent_thread_id(self):
        out = run(["ask", "What is the exact publication date of the Kelly thread 2021050990942711849?"])
        self.assertIn("NO EVIDENCE", out)

    def test_absent_period(self):
        out = run(["ask", "What did the author post in December 2026?"])
        self.assertIn("NO EVIDENCE", out)

    def test_snippet_only_claim(self):
        out = run(["ask", "88K followers", "--type", "search_snippet", "--limit", "3"])
        self.assertIn("search_snippet_unverified", out)
        self.assertIn("INSUFFICIENT EVIDENCE", out)

    def test_cards_link_to_real_records(self):
        idx = json.loads((ROOT / "cards" / "index.json").read_text(encoding="utf-8"))
        recs = record_map()
        self.assertGreaterEqual(len(idx), 8)
        for c in idx:
            for rid in c["records"]:
                self.assertIn(rid, recs, f"{c['id']} cites missing {rid}")
        out = subprocess.run([PY, str(ROOT / "cards.py"), "show", "TC03"], capture_output=True,
                             text=True, encoding="utf-8").stdout
        self.assertIn("Analyst-derived verification", out)

    def test_inventory_reconciles_periods(self):
        subprocess.run([PY, str(ROOT / "audit.py")], capture_output=True)
        text = (ROOT / "data" / "inventory.md").read_text(encoding="utf-8")
        self.assertIn("2016-06-09 to 2026-11-30", text)
        self.assertIn("2026-02-09 to 2026-11-30", text)
        self.assertIn("December 2026 and January 2026", text)


class TestIncrementalImports(unittest.TestCase):
    def test_duplicate_and_incremental(self):
        import contextlib
        import io
        import shutil
        original = kb.DB
        with tempfile.TemporaryDirectory() as d:
            db = Path(d) / "copy.sqlite3"
            shutil.copy(DB, db)
            kb.DB = db
            c0 = sqlite3.connect(db)
            baseline = c0.execute("SELECT COUNT(*) FROM records").fetchone()[0]
            c0.close()
            try:
                def call(paths, **kw):
                    defaults = dict(files=paths, url=None, title=None, date=None, author=None,
                                    handle=None, note=None, type=None, verification=None,
                                    topics=None, original_post_url=None, tier=None,
                                    authenticity=None, completeness=None, date_certainty=None)
                    defaults.update(kw)
                    a = type("A", (), defaults)()
                    buf = io.StringIO()
                    with contextlib.redirect_stdout(buf):
                        kb.import_files(a)
                    return buf.getvalue()
                f = Path(d) / "new.md"
                f.write_text("Unique test material about barrier Frank-Wolfe projection.", encoding="utf-8")
                a = call([str(f)], url="https://example.test/thread/2", tier="C")
                b = call([str(f)], url="https://example.test/thread/2", tier="C")
                self.assertIn("new=", a)
                self.assertIn("unchanged=", b)
                con = sqlite3.connect(db)
                n = con.execute("SELECT COUNT(*) FROM records").fetchone()[0]
                con.close()
                self.assertEqual(n, baseline + 1)
            finally:
                kb.DB = original


if __name__ == "__main__":
    unittest.main(verbosity=2)
