#!/usr/bin/env python3
"""Phase 8 regression tests: recovered sources, gap dispositions, validation, timeline."""
from __future__ import annotations

import json
import sqlite3
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PY = sys.executable or "py"
DB = ROOT / "data" / "kb.sqlite3"


def records() -> dict:
    con = sqlite3.connect(DB)
    con.row_factory = sqlite3.Row
    out = {r["id"]: dict(r) for r in con.execute("SELECT * FROM records")}
    con.close()
    return out


class TestPhase8(unittest.TestCase):
    def test_recovered_records_preserved(self):
        recs = records()
        for rid in ("R0051", "R0052", "R0053", "R0054", "R0055", "R0056"):
            self.assertIn(rid, recs)
            self.assertTrue(recs[rid]["collected_at"].startswith("2026-12-05"))
            self.assertTrue(recs[rid]["canonical_url"].startswith("https://"))
            self.assertGreater(len(recs[rid]["text"]), 200)
        self.assertEqual(recs["R0051"]["evidence_tier"], "B")
        self.assertEqual(recs["R0055"]["evidence_tier"], "D")
        self.assertEqual(recs["R0056"]["completeness"], "index_only")

    def test_no_record_ids_lost(self):
        recs = records()
        for i in range(1, 51):
            self.assertIn(f"R{i:04d}", recs)

    def test_gap_dispositions(self):
        gaps = [json.loads(l) for l in (ROOT / "data" / "gap_dispositions.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
        self.assertEqual(len(gaps), 14)
        self.assertEqual([g["gap_number"] for g in gaps], list(range(1, 15)))
        recs = records()
        for g in gaps:
            for rid in g["existing_evidence"] + g["new_records"]:
                self.assertIn(rid, recs, f"{g['id']} cites missing {rid}")
            self.assertIn(g["disposition"], ("resolved", "partially_resolved", "unresolved"))
        statuses = {g["disposition"] for g in gaps}
        self.assertIn("resolved", statuses)
        self.assertIn("partially_resolved", statuses)
        self.assertIn("unresolved", statuses)

    def test_mutual_exclusion_validation_note(self):
        p = ROOT / "data" / "verification" / "mutual_exclusion.md"
        text = p.read_text(encoding="utf-8")
        self.assertIn("Confirmed semantic error", text)
        self.assertIn("sum >= 1", text)
        self.assertIn("sum <= 1", text)
        self.assertIn("third-party", text)
        self.assertIn("R0042", text)

    def test_observations_extended(self):
        obs = [json.loads(l) for l in (ROOT / "data" / "observations.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
        self.assertGreaterEqual(len(obs), 9)
        ids = {o["id"] for o in obs}
        self.assertIn("OBS008", ids)
        self.assertIn("OBS009", ids)
        recs = records()
        for o in obs:
            for v in o["values"]:
                for rid in v.get("source_records", []):
                    self.assertIn(rid, recs, f"{o['id']} cites missing {rid}")
        dec = next(o for o in obs if o["id"] == "OBS009")
        self.assertIn("2026-12-05", json.dumps(dec))

    def test_cards_extended(self):
        idx = json.loads((ROOT / "cards" / "index.json").read_text(encoding="utf-8"))
        self.assertGreaterEqual(len(idx), 14)
        ids = {c["id"] for c in idx}
        self.assertTrue({"TC11", "TC12", "TC13", "TC14"} <= ids)
        recs = records()
        for c in idx:
            for rid in c["records"]:
                self.assertIn(rid, recs, f"{c['id']} cites missing {rid}")
        text = subprocess.run([PY, str(ROOT / "cards.py"), "show", "TC01"], capture_output=True,
                              text=True, encoding="utf-8").stdout
        self.assertIn("Confirmed semantic error", text)

    def test_coverage_timeline_exact(self):
        subprocess.run([PY, str(ROOT / "audit.py")], capture_output=True)
        text = (ROOT / "data" / "inventory.md").read_text(encoding="utf-8")
        for fragment in ("2016-06-09", "2026-11-30", "2026-02-09", "2026-01",
                         "2026-12-05", "current month", "snippets or partial extracts"):
            self.assertIn(fragment, text)

    def test_new_questions_return_no_evidence_for_missing_threads(self):
        out = subprocess.run([PY, str(ROOT / "research_kb.py"), "ask",
                              "What did the Hermes weather thread 2046219882547777545 say in full?"],
                             capture_output=True, text=True, encoding="utf-8").stdout
        self.assertIn("NO EVIDENCE", out)


if __name__ == "__main__":
    unittest.main(verbosity=2)
