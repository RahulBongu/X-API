#!/usr/bin/env python3
r"""Target normalization and isolated namespace setup for public-source research.

This module does NOT contact X. It only parses identifiers you provide and
creates/validates local storage. The existing @RohOnChain archive at C:\xapi is
reused only when the normalized target is account:rohonchain.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent
RESEARCH_ROOT = ROOT / "research"
LEGACY_KEY = "account:rohonchain"
USER_RE = re.compile(r"^[A-Za-z0-9_]{1,15}$")
STATUS_RE = re.compile(r"/(?:status|i/web/status)/(\d{10,25})")
USER_IN_URL_RE = re.compile(r"(?:twitter|x)\.com/([A-Za-z0-9_]{1,15})", re.I)


def utcnow() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def normalize(raw: str) -> dict:
    s = (raw or "").strip()
    if not s or "PASTE ANY" in s.upper() or s.startswith("["):
        raise ValueError("No real target supplied (placeholder or empty input).")
    kind = "account"
    username = None
    post_id = None
    if s.startswith("@") and USER_RE.match(s[1:]):
        username = s[1:].lower()
    elif s.isdigit() and 10 <= len(s) <= 25:
        kind, post_id = "post", s
    elif USER_RE.match(s):
        username = s.lower()
    else:
        um = USER_IN_URL_RE.search(s)
        sm = STATUS_RE.search(s)
        if sm:
            kind, post_id = "post", sm.group(1)
        elif um:
            username = um.group(1).lower()
        elif re.search(r"conversation|thread", s, re.I):
            kind = "conversation"
            post_id = hashlib.sha1(s.encode("utf-8")).hexdigest()[:16]
        else:
            raise ValueError(f"Cannot interpret target: {s!r}")
    if kind == "account" and not username:
        raise ValueError(f"Account target without username: {s!r}")
    key = (f"post:{post_id}" if kind in ("post", "conversation") else f"account:{username}")
    if kind == "conversation":
        key = f"conversation:{post_id}"
    return {
        "raw": s,
        "kind": kind,
        "username": username,
        "post_id": post_id,
        "canonical_key": key,
        "target_id": "T-" + hashlib.sha1(key.encode("utf-8")).hexdigest()[:12],
        "normalized_at": utcnow(),
    }


def namespace(t: dict) -> Path:
    return ROOT if t["canonical_key"] == LEGACY_KEY else RESEARCH_ROOT / t["target_id"]


def init(t: dict) -> dict:
    ns = namespace(t)
    ns.mkdir(parents=True, exist_ok=True)
    for sub in ("data", "data/raw", "cards"):
        (ns / sub).mkdir(parents=True, exist_ok=True)
    meta = ns / "target.json"
    if not meta.exists():
        meta.write_text(json.dumps(t, ensure_ascii=False, indent=2), encoding="utf-8")
        created = True
    else:
        created = False
    db_path = ns / "data" / "kb.sqlite3"
    if not db_path.exists():
        sys.path.insert(0, str(ROOT))
        import research_kb as kb
        old = kb.DB
        kb.DB = db_path
        try:
            kb.init_db()
        finally:
            kb.DB = old
    return {"namespace": str(ns), "database": str(db_path), "created_target_json": created}


def check(t: dict) -> dict:
    ns = namespace(t)
    db = ns / "data" / "kb.sqlite3"
    result = {"namespace": str(ns), "database_exists": db.exists(), "records": 0, "identity_issues": []}
    if not db.exists():
        return result
    import sqlite3
    con = sqlite3.connect(db)
    con.row_factory = sqlite3.Row
    result["records"] = con.execute("SELECT COUNT(*) FROM records").fetchone()[0]
    if t["username"]:
        bad = [r["id"] for r in con.execute("SELECT id,handle,author FROM records")
               if (r["handle"] or "").lower() not in ("", "@" + t["username"].lower())]
        result["identity_issues"] = bad
    con.close()
    return result


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("normalize"); p.add_argument("target")
    p = sub.add_parser("init"); p.add_argument("target")
    p = sub.add_parser("list")
    p = sub.add_parser("check"); p.add_argument("target")
    args = ap.parse_args()
    if args.cmd == "list":
        if not RESEARCH_ROOT.exists():
            print("No isolated namespaces yet.")
        else:
            for p in sorted(RESEARCH_ROOT.glob("T-*/target.json")):
                d = json.loads(p.read_text(encoding="utf-8"))
                print(f"{d['target_id']}  {d['canonical_key']}  {p.parent}")
        return 0
    try:
        t = normalize(args.target)
    except ValueError as exc:
        print(f"ERROR: {exc}")
        return 2
    if args.cmd == "normalize":
        print(json.dumps(t, ensure_ascii=False, indent=2))
    elif args.cmd == "init":
        print(json.dumps(init(t), ensure_ascii=False, indent=2))
    else:
        print(json.dumps(check(t), ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
