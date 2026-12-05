#!/usr/bin/env python3
"""Documented, idempotent migration: add evidence-hierarchy fields.

Preserves every existing record ID. Adds columns to data/kb.sqlite3 and derives
values from source_type + verification_status + documented exceptions. Writes a
migration note under data/migrations/. Safe to re-run.
"""
from __future__ import annotations

import json
import sqlite3
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DB = ROOT / "data" / "kb.sqlite3"
NOTE = ROOT / "data" / "migrations" / "2026-12-05_evidence_hierarchy.md"

COLUMNS = {
    "evidence_tier": "TEXT NOT NULL DEFAULT 'D'",
    "authenticity": "TEXT NOT NULL DEFAULT 'unassessed'",
    "completeness": "TEXT NOT NULL DEFAULT 'unknown'",
    "date_certainty": "TEXT NOT NULL DEFAULT 'unknown'",
    "evidence_notes": "TEXT NOT NULL DEFAULT ''",
}

EXCEPTIONS = {
    "R0012": ("day_conflict", "ThreadNavigator: 2026-02-09; Rattibha mirror: 2026-03-11. Both preserved."),
    "R0036": ("mirror_day", "Teaser only; article body absent. Incomplete extract, tier D."),
}


def assign(r: sqlite3.Row) -> tuple[str, str, str, str, str]:
    st, vf = r["source_type"], r["verification_status"]
    if st in ("public_paper", "primary_paper_full"):
        return ("A", "primary_publication", "abstract" if st == "public_paper" else "full",
                "publication_day", "Primary academic source; no author attribution.")
    if st in ("thread_mirror", "rattibha_mirror"):
        if vf == "mirror_verbatim_incomplete":
            return ("D", "attributed_mirror_unauthenticated", "teaser", "mirror_day",
                    "Attributed mirror, incomplete; authenticity of attribution not independently established.")
        if vf == "mirror_verbatim_partial":
            return ("D", "attributed_mirror_unauthenticated", "profile_header_only", "unknown",
                    "Partial profile metadata from an attributed mirror; counters conflict with other sources.")
        return ("B", "attributed_mirror_unauthenticated", "full", "mirror_day",
                "Full third-party mirror of content attributed to @RohOnChain; not authenticated original X content.")
    if st == "github_document":
        return ("C", "public_repository_or_analysis", "full_text_of_file", "unknown",
                "Independent repository file or third-party analysis; author attribution is a repo claim.")
    if st == "source_code":
        return ("C", "public_repository_code", "full_file", "commit_unknown",
                "Public code read statically; not executed. Attribution is a repository claim.")
    if st == "official_doc":
        return ("C", "official_documentation", "full", "unknown",
                "Official library/protocol documentation; independent of the author.")
    if st == "search_snippet":
        return ("D", "search_index", "snippet", "unknown",
                "Search-engine indexed snippet; discovery clue only.")
    return ("D", "unassessed", "unknown", "unknown", "Unclassified source.")


def main() -> int:
    con = sqlite3.connect(DB)
    con.row_factory = sqlite3.Row
    existing = {r[1] for r in con.execute("PRAGMA table_info(records)")}
    added = []
    for col, ddl in COLUMNS.items():
        if col not in existing:
            con.execute(f"ALTER TABLE records ADD COLUMN {col} {ddl}")
            added.append(col)
    counts: dict[str, int] = {}
    for r in con.execute("SELECT * FROM records").fetchall():
        tier, auth, comp, datec, note = assign(r)
        # Records that arrived with explicit hierarchy metadata keep it.
        if r["evidence_tier"] not in ("D", ""):
            tier = r["evidence_tier"]
        if r["authenticity"] not in ("unassessed", ""):
            auth = r["authenticity"]
        if r["completeness"] not in ("unknown", ""):
            comp = r["completeness"]
        if r["date_certainty"] not in ("unknown", ""):
            datec = r["date_certainty"]
        if r["id"] in EXCEPTIONS:
            datec, extra = EXCEPTIONS[r["id"]]
            note = (note + " " + extra).strip()
        con.execute("""UPDATE records SET evidence_tier=?, authenticity=?, completeness=?,
                       date_certainty=?, evidence_notes=? WHERE id=?""",
                    (tier, auth, comp, datec, note, r["id"]))
        counts[tier] = counts.get(tier, 0) + 1
    con.commit()
    tiers = dict(con.execute("SELECT evidence_tier, COUNT(*) FROM records GROUP BY evidence_tier").fetchall())
    total = con.execute("SELECT COUNT(*) FROM records").fetchone()[0]
    con.close()
    NOTE.parent.mkdir(parents=True, exist_ok=True)
    NOTE.write_text(
        "# Migration: evidence hierarchy (2026-12-05)\n\n"
        f"Database: `{DB.relative_to(ROOT)}`. Rows preserved: {total}. Added columns: "
        + (", ".join(f"`{c}`" for c in added) if added else "none (already present)")
        + ".\n\n"
        "| Tier | Rows | Rule |\n|---|---:|---|\n"
        "| A | " + str(tiers.get("A", 0)) + " | Original/primary technical evidence (primary academic full text or abstract) |\n"
        "| B | " + str(tiers.get("B", 0)) + " | Full third-party mirrors of content attributed to the author; attribution not authenticated |\n"
        "| C | " + str(tiers.get("C", 0)) + " | Independent technical documentation, analysis, or public source code |\n"
        "| D | " + str(tiers.get("D", 0)) + " | Search snippets, incomplete extracts, unclassified |\n\n"
        "Authenticity, completeness, date_certainty and verification_status are stored as separate fields. "
        "No record IDs changed; no rows were deleted. Re-running is idempotent.\n",
        encoding="utf-8")
    print(f"Migration complete: {total} rows, tiers={tiers}, added={added}")
    print(f"Note: {NOTE.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
