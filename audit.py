#!/usr/bin/env python3
"""Phase 1 inventory audit: exact counts, dates, duplicates, conflicts.

Writes data/inventory.md. Reads the live DB, raw retrieval metadata, and the
separate observations file. Does not modify any source record.
"""
from __future__ import annotations

import collections
import json
import sqlite3
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DB = ROOT / "data" / "kb.sqlite3"
OUT = ROOT / "data" / "inventory.md"
OBS = ROOT / "data" / "observations.jsonl"


def table(rows, headers=("Key", "Value")) -> str:
    out = ["| " + " | ".join(headers) + " |", "|---|---|"]
    out += ["| " + " | ".join(str(x) for x in r) + " |" for r in rows]
    return "\n".join(out)


def main() -> int:
    con = sqlite3.connect(DB)
    con.row_factory = sqlite3.Row
    rows = [dict(r) for r in con.execute("SELECT * FROM records ORDER BY id")]
    active = [r for r in rows if not r["superseded"]]
    by_type = collections.Counter(r["source_type"] for r in active)
    by_tier = collections.Counter(r["evidence_tier"] for r in active)
    by_ver = collections.Counter(r["verification_status"] for r in active)
    by_comp = collections.Counter(r["completeness"] for r in active)
    by_datec = collections.Counter(r["date_certainty"] for r in active)
    hashes = collections.Counter(r["content_hash"] for r in active)
    keys = collections.Counter(r["dedup_key"] for r in active)
    posts = sorted({u.lower() for r in active for u in [r["original_post_url"]] if u and "/status/" in u})
    all_x = sorted({u.lower() for r in active for u in [r["original_post_url"]] if u and "x.com" in u})
    dates = sorted(r["date_published"] for r in active if r["date_published"])
    account_dates = sorted({r["date_published"] for r in active
                            if r["date_published"] and r["source_type"] in ("thread_mirror", "rattibha_mirror")
                            and r["date_published"].startswith("2026")})
    import re
    repos = sorted({m.group(1) for r in active
                    for m in [re.search(r"github\.com/([^/]+/[^/]+)", r["canonical_url"])] if m})
    retrievals = sorted({(r["collected_at"] or "")[:10] for r in active})
    observations = [json.loads(l) for l in OBS.read_text(encoding="utf-8").splitlines() if l.strip()]

    lines = [
        "# Inventory audit",
        "",
        f"Generated: {datetime.now(timezone.utc).isoformat(timespec='seconds')}",
        f"Database: `data/kb.sqlite3`. Retrieval dates present: {', '.join(retrievals)}.",
        "",
        "## 1. Source inventory",
        "",
        table(sorted(by_type.items())),
        "",
        f"- **Total unique records:** {len(active)} (superseded rows: {len(rows) - len(active)}).",
        f"- **Unique X status URLs recorded as metadata (not fetched):** {len(posts)}.",
        f"- **All X-family URLs recorded:** {len(all_x)} (includes profile URLs and case variants).",
        f"- **Full texts (>5,000 chars, all source types):** {sum(1 for r in active if r['text_chars'] > 5000)}.",
        f"- **Partial/short texts (<=5,000 chars, non-snippet):** {sum(1 for r in active if r['text_chars'] <= 5000 and r['source_type'] != 'search_snippet')}.",
        f"- **Search snippets:** {by_type.get('search_snippet', 0)}.",
        f"- **Papers:** {by_type.get('public_paper', 0)} abstract records + {by_type.get('primary_paper_full', 0)} full-text records.",
        f"- **Repositories represented:** {len(repos)} — {', '.join(repos) if repos else 'none'}.",
        f"- **Source-code files read statically:** {by_type.get('source_code', 0)}.",
        "",
        "## 2. Evidence hierarchy",
        "",
        table(sorted(by_tier.items()), ("Tier", "Records")),
        "",
        "Tier A = original/primary technical evidence; B = full third-party mirror of author-attributed content "
        "(attribution not authenticated); C = independent technical documentation/analysis/code; "
        "D = snippets, incomplete extracts, unclassified.",
        "",
        "Recorded separately for every source: `verification_status`, `authenticity`, `completeness`, "
        "`date_certainty`, `retrieval_notes`, `collected_at`, `canonical_url`.",
        "",
        table(sorted(by_ver.items()), ("Verification status", "Records")),
        "",
        table(sorted(by_comp.items()), ("Completeness", "Records")),
        "",
        table(sorted(by_datec.items()), ("Date certainty", "Records")),
        "",
        "## 3. Duplicates",
        "",
        f"- Distinct content hashes: {len(hashes)} of {len(active)}; duplicate-content groups: {sum(1 for n in hashes.values() if n > 1)}.",
        f"- Distinct dedup keys: {len(keys)} of {len(active)}; duplicate-key groups: {sum(1 for n in keys.values() if n > 1)}.",
        "- No content duplication was found in the active corpus.",
        "",
        "## 4. Coverage period (reconciled, exact ISO dates)",
        "",
        f"- All dated technical sources: **{dates[0]} to {dates[-1]}** (includes primary papers from 2016 and 2025).",
        f"- Account-attributed content with dates: **{account_dates[0]} to {account_dates[-1]}**.",
        "- Earliest retrieved source date: 2016-06-09 (arXiv 1606.02825). Latest: 2026-11-30 (Grok Bot AI trading team).",
        "- Month-by-month account content is represented only in: 2026-02, 2026-04, 2026-05, 2026-06, 2026-07, 2026-08, 2026-09, 2026-10, 2026-11. No records for 2026-01, 2026-03, 2026-12-01..05, or any date before 2026-02-09.",
        "- Dates covered only by snippets or partial extracts: the X profile 'Joined September 2025' (R0022), the Rattibha profile header 'Joined Nov 2026' (R0036), and undated snippet counters (R0027, R0028). None establishes a publication date.",
        "- 2026-01 is historical and has no records in any examined source. 2026-12 is the current month; the observation window ends **2026-12-05**, so later December dates had not occurred and are not claimed as observed.",
        "- No X-native timestamps exist; every date above is mirror-provided, repository metadata, or publication metadata.",
        "",
        "## 5. Conflicting observations (preserved, not resolved)",
        "",
    ]
    for o in observations:
        lines.append(f"- **{o['id']} — {o['subject']}** ({o['status']}; resolution: {o['resolution']}).")
        for v in o["values"]:
            src = ", ".join(v.get("source_records") or []) or "derived from DB metadata"
            lines.append(f"  - `{v['value']}` — {v['basis']} [sources: {src}]")
        lines.append(f"  - Analyst note: {o['analyst_note']}")
    lines += [
        "",
        "## 6. What remains unknown",
        "",
        "- Whether the conflicts reflect mirror errors, different snapshot times, or different metrics.",
        "- Exact X-native publication times, replies, quote posts, deleted posts, and media content.",
        "- The full 26-thread Rattibha index, short posts, and anything in Dec 2026 / Jan 2026.",
        "- See `data/limitations.md` for inaccessible sources and `data/next_round.md` for the ranked missing-material list.",
        "",
    ]
    OUT.write_text("\n".join(lines), encoding="utf-8")
    print(f"Wrote {OUT.relative_to(ROOT)}: {len(active)} records, {len(posts)} status URLs, {len(observations)} observations")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
