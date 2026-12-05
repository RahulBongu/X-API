#!/usr/bin/env python3
"""Research orchestrator: plans, tracks, retries and reports investigations.

State is persisted per target in agent/state/<target_id>.json so a run can be
resumed in a future session. Steps are deterministic local checks over the
existing archive (no X access, no network). A failing step is retried up to
MAX_ATTEMPTS times and then marked blocked with the exact error.

Usage:
  py orchestrator.py init @RohOnChain
  py orchestrator.py run  @RohOnChain
  py orchestrator.py status @RohOnChain
  py orchestrator.py retry @RohOnChain --step S04
  py orchestrator.py coverage @RohOnChain
"""
from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
import agent  # noqa: E402
import targets  # noqa: E402

STATE_DIR = ROOT / "agent" / "state"
MAX_ATTEMPTS = 2


def now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def state_path(t: dict) -> Path:
    return STATE_DIR / f"{t['target_id']}.json"


def load(t: dict) -> dict:
    p = state_path(t)
    if p.exists():
        return json.loads(p.read_text(encoding="utf-8"))
    return {"target": t, "created_at": now(), "updated_at": now(), "steps": [], "search_log": []}


def save(state: dict) -> None:
    STATE_DIR.mkdir(parents=True, exist_ok=True)
    state["updated_at"] = now()
    state_path(state["target"]).write_text(json.dumps(state, ensure_ascii=False, indent=2), encoding="utf-8")


def default_steps() -> list[dict]:
    return [
        {"id": "S01", "kind": "resolve_target", "desc": "Normalize the target and locate its archive."},
        {"id": "S02", "kind": "inventory", "desc": "Count records, dates and evidence tiers in the archive."},
        {"id": "S03", "kind": "gaps", "desc": "Load documented gap dispositions and outstanding work."},
        {"id": "S04", "kind": "media_accessibility", "desc": "Record media references vs media actually inspected."},
        {"id": "S05", "kind": "retrieval_smoke", "desc": "Ask a probe question and validate that citations resolve."},
        {"id": "S06", "kind": "source_links", "desc": "Record canonical source URLs and original-post metadata."},
        {"id": "S07", "kind": "user_intake", "desc": "Check whether user-supplied material is pending import."},
    ]


def init(t: dict, force: bool = False) -> dict:
    state = load(t)
    if state["steps"] and not force:
        return state
    state["steps"] = [dict(s, status="pending", attempts=0, last_error=None, evidence=None) for s in default_steps()]
    state["created_at"] = state.get("created_at") or now()
    save(state)
    return state


def run_step(step: dict, t: dict) -> dict:
    kind = step["kind"]
    if kind == "resolve_target":
        info = targets.check(t)
        return {"namespace": info["namespace"], "db_exists": info["database_exists"], "records": info["records"]}
    if kind == "inventory":
        db, _, _ = agent.resolve_db(t["raw"])
        if not db.exists():
            raise FileNotFoundError(f"no archive database at {db}")
        import sqlite3
        con = sqlite3.connect(db)
        con.row_factory = sqlite3.Row
        n = con.execute("SELECT COUNT(*) FROM records").fetchone()[0]
        dates = con.execute("SELECT MIN(date_published), MAX(date_published) FROM records WHERE date_published IS NOT NULL").fetchone()
        tiers = dict(con.execute("SELECT evidence_tier, COUNT(*) FROM records GROUP BY evidence_tier").fetchall())
        con.close()
        return {"records": n, "first_date": dates[0], "last_date": dates[1], "tiers": tiers}
    if kind == "gaps":
        gaps = agent.jsonl("gap_dispositions.jsonl")
        counts = {s: sum(1 for g in gaps if g["disposition"] == s) for s in ("resolved", "partially_resolved", "unresolved")}
        return {"gap_file": "data/gap_dispositions.jsonl" if gaps else None, "counts": counts}
    if kind == "media_accessibility":
        m = agent.jsonl("media.jsonl")
        return {"media_references": len(m), "media_inspected": sum(1 for x in m if x.get("inspected")),
                "note": "Media are reference-only unless the actual file was supplied and viewed."}
    if kind == "retrieval_smoke":
        out = agent.run_ask("Bregman projection theorem", target=t["raw"])
        ids = [s["id"] for s in out["sources"]]
        if not ids:
            raise RuntimeError("probe question returned no sources")
        return {"question": "Bregman projection theorem", "evidence_label": out["evidence_label"], "citations": ids}
    if kind == "source_links":
        rows = []
        import sqlite3
        db, _, _ = agent.resolve_db(t["raw"])
        con = sqlite3.connect(db)
        urls = [r[0] for r in con.execute("SELECT DISTINCT original_post_url FROM records WHERE original_post_url IS NOT NULL")]
        con.close()
        rows = sorted({u.lower() for u in urls})
        return {"x_urls_recorded_as_metadata": len(rows), "example": rows[:3]}
    if kind == "user_intake":
        pending = ROOT / "agent" / "intake"
        files = sorted(p.name for p in pending.glob("*")) if pending.exists() else []
        return {"intake_dir": str(pending.relative_to(ROOT)), "pending_files": files}
    raise ValueError(f"unknown step kind: {kind}")


def run(t: dict) -> dict:
    state = load(t)
    if not state["steps"]:
        state = init(t)
    for step in state["steps"]:
        if step["status"] in ("done", "blocked"):
            continue
        step["attempts"] += 1
        step["status"] = "running"
        save(state)
        try:
            step["evidence"] = run_step(step, t)
            step["status"] = "done"
            step["last_error"] = None
        except Exception as exc:  # noqa: BLE001
            step["last_error"] = f"{type(exc).__name__}: {exc}"
            step["status"] = "failed" if step["attempts"] < MAX_ATTEMPTS else "blocked"
        save(state)
    return state


def summary(state: dict, verbose: bool = True) -> str:
    counts = {}
    for s in state["steps"]:
        counts[s["status"]] = counts.get(s["status"], 0) + 1
    lines = [f"TARGET: {state['target']['canonical_key']}  ({state['target']['target_id']})",
             f"STEPS: " + ", ".join(f"{k}={v}" for k, v in sorted(counts.items()))]
    if verbose:
        for s in state["steps"]:
            ev = json.dumps(s["evidence"], ensure_ascii=False) if s["evidence"] else ""
            err = f"  ERROR: {s['last_error']}" if s["last_error"] else ""
            lines.append(f"  {s['id']} [{s['status']:<7}] x{s['attempts']} {s['desc']}{err}")
            if ev:
                lines.append(f"        {ev[:220]}")
    return "\n".join(lines)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name in ("init", "run", "status", "coverage", "retry"):
        p = sub.add_parser(name)
        p.add_argument("target")
        if name == "retry":
            p.add_argument("--step", required=True)
    args = ap.parse_args()
    try:
        t = targets.normalize(args.target)
    except ValueError as exc:
        print(f"ERROR: {exc}")
        return 2
    if args.cmd == "init":
        print(summary(init(t, force=True), verbose=False))
    elif args.cmd == "run":
        print(summary(run(t)))
    elif args.cmd == "status":
        print(summary(load(t)))
    elif args.cmd == "coverage":
        state = load(t)
        inv = next((s for s in state["steps"] if s["kind"] == "inventory"), None)
        med = next((s for s in state["steps"] if s["kind"] == "media_accessibility"), None)
        print(json.dumps({"target": state["target"]["canonical_key"],
                          "inventory": inv["evidence"] if inv else None,
                          "media": med["evidence"] if med else None,
                          "steps_blocked": [s["id"] for s in state["steps"] if s["status"] == "blocked"]},
                         ensure_ascii=False, indent=2))
    else:
        state = load(t)
        hit = [s for s in state["steps"] if s["id"].upper() == args.step.upper()]
        if not hit:
            print(f"No step {args.step}")
            return 1
        hit[0].update(status="pending", attempts=0, last_error=None)
        save(state)
        print(f"Reset {hit[0]['id']} to pending")
    return 0


if __name__ == "__main__":
    sys.exit(main())
