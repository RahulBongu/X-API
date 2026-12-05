#!/usr/bin/env python3
"""List, search and render the separate technical knowledge cards.

Cards are analyst artifacts, not source records. `show` prints the card with
every linked KB record ID; use `py research_kb.py search` or `ask --id` to read
the supporting source text.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
CARDS = ROOT / "cards"


def load():
    return json.loads((CARDS / "index.json").read_text(encoding="utf-8"))


def render(c: dict) -> str:
    out = [f"# {c['id']} — {c['name']}", "", f"**Purpose:** {c['purpose']}", "",
           "## Author-stated claims (attributed mirrors; not authenticated originals)", ""]
    for x in c["author_stated"]:
        out.append(f"- [{x['record']}] ({x['date']}) {x['claim']}")
    out += ["", "## Primary / independent sources", ""]
    for x in c["primary_sources"]:
        out.append(f"- [{x['record']}] {x['what']}")
    out += ["", "## Mathematics / architecture", "", c["math"], "",
            "## Assumptions and dependencies", ""]
    out += [f"- {a}" for a in c["assumptions"]]
    out += ["", "## Reproducible implementation details", "", c["implementation"], "",
            "## Failure modes", ""]
    out += [f"- {f}" for f in c["failure_modes"]]
    out += ["", "## Analyst-derived verification (independent of the author)", ""]
    out += [f"- {a}" for a in c["analyst_derived"]]
    out += ["", "## Verification summary", "", c["verification"], "",
            f"**Confidence:** {c['confidence']}", "",
            f"**Missing evidence:** {'; '.join(c['missing_evidence'])}", "",
            f"**Related:** {', '.join(c['related'])}", "",
            f"Generated: {c['generated_at']}"]
    return "\n".join(out)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("list")
    p = sub.add_parser("show"); p.add_argument("id")
    p = sub.add_parser("search"); p.add_argument("query")
    args = ap.parse_args()
    idx = load()
    if args.cmd == "list":
        for c in idx:
            print(f"{c['id']}  {c['name']}  [records: {', '.join(c['records'])}]")
    elif args.cmd == "show":
        matches = [c for c in idx if c["id"].lower() == args.id.lower()]
        if not matches:
            print("Unknown card id")
            return 1
        data = json.loads((CARDS / matches[0]["file"]).read_text(encoding="utf-8"))
        print(render(data))
    else:
        q = args.query.lower()
        found = 0
        for c in idx:
            data = json.loads((CARDS / c["file"]).read_text(encoding="utf-8"))
            blob = json.dumps(data, ensure_ascii=False).lower()
            if q in blob:
                print(f"{c['id']}  {c['name']}")
                found += 1
        print(f"Cards matching: {found}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
