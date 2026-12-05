#!/usr/bin/env python3
"""Build orchestrator: product request -> evidence-mapped requirements -> verified feature.

Workflow (persisted under build/<slug>/):
  plan    retrieve archive evidence for each request clause and classify it
          A = supported by full records, B = partial evidence (assumption
          required), C = unsupported (blocked or reversible assumption)
  check   validate that every requirement is mapped and every cited ID exists
  record  append implementation decisions with the files they touched
  verify  run the designated project's own unittest suite and store the result

Only the designated local project's tests are executed; no third-party code.
"""
from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
import agent  # noqa: E402

BUILD = ROOT / "build"
SUFFICIENT = {"full", "full_text_of_file", "full_file", "abstract"}


def now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def slugify(s: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")
    return slug[:60] or "feature"


def dir_for(slug: str) -> Path:
    return BUILD / slug


def load(slug: str) -> dict:
    p = dir_for(slug) / "requirements.json"
    if not p.exists():
        raise SystemExit(f"No plan for {slug!r}; run: py build_orchestrator.py plan {slug} --request \"...\"")
    return json.loads(p.read_text(encoding="utf-8"))


def save(d: dict) -> None:
    d["updated_at"] = now()
    (dir_for(d["slug"]) / "requirements.json").write_text(json.dumps(d, ensure_ascii=False, indent=2), encoding="utf-8")


def clauses(request: str) -> list[str]:
    parts = re.split(r"(?<=[.;])\s+|\s+and\s+(?=\w)|,\s*(?=\w+\s+\w+)", request)
    out = []
    for p in parts:
        p = p.strip(" .;,")
        if len(p) > 12:
            out.append(p)
    return out or [request.strip()]


def plan(args) -> dict:
    slug = args.slug or slugify(args.request)
    reqs = []
    for i, text in enumerate(clauses(args.request), 1):
        out = agent.run_ask(text, target=args.target, limit=3)
        ids = [s["id"] for s in out["sources"]]
        primary = [s for s in out["sources"] if s["completeness"] in SUFFICIENT
                   and (s["tier"] == "A" or s["verification"] in
                        ("primary_source", "primary_source_full", "official_documentation"))]
        full = [s for s in out["sources"] if s["completeness"] in SUFFICIENT]
        if primary:
            cls, assumption = "A", None
        elif full:
            cls, assumption = "B", "Evidence is full but attributed/secondary; design relies on convention, not proven specification."
        elif ids:
            cls, assumption = "B", "Evidence is partial; design must not exceed what the mirrors show."
        else:
            cls, assumption = "C", "No archive evidence; use a reversible, documented assumption."
        reqs.append({"id": f"REQ{i}", "text": text, "classification": cls,
                     "evidence": ids, "evidence_label": out["evidence_label"],
                     "assumption": assumption})
    d = {"slug": slug, "request": args.request, "project": args.project,
         "target": args.target or "account:rohonchain", "created_at": now(),
         "worker_model": "none (model-agnostic)", "requirements": reqs,
         "design_decisions": [], "implemented": [], "status": "planned"}
    dir_for(slug).mkdir(parents=True, exist_ok=True)
    save(d)
    print(f"PLAN {slug}: {len(reqs)} requirements "
          f"(A={sum(r['classification']=='A' for r in reqs)}, "
          f"B={sum(r['classification']=='B' for r in reqs)}, C={sum(r['classification']=='C' for r in reqs)})")
    for r in reqs:
        print(f"  {r['id']} [{r['classification']}] {r['text'][:90]}")
        print(f"        evidence={', '.join(r['evidence']) or 'none'}  label={r['evidence_label']}")
    return d


def check(args) -> int:
    d = load(args.slug)
    import sqlite3
    con = sqlite3.connect(ROOT / "data" / "kb.sqlite3")
    known = {r[0] for r in con.execute("SELECT id FROM records")}
    con.close()
    problems = []
    for r in d["requirements"]:
        if r["classification"] in ("A", "B") and not r["evidence"]:
            problems.append(f"{r['id']}: {r['classification']} without evidence")
        for rid in r["evidence"]:
            if rid not in known:
                problems.append(f"{r['id']}: unknown record {rid}")
        if r["classification"] == "C" and not r.get("assumption"):
            problems.append(f"{r['id']}: C without documented assumption")
    if problems:
        print("CHECK FAILED:")
        for p in problems:
            print("  -", p)
        return 1
    print(f"CHECK OK: {len(d['requirements'])} requirements mapped; every cited record exists.")
    return 0


def record(args) -> int:
    d = load(args.slug)
    d["design_decisions"].append({"at": now(), "decision": args.decision, "rationale": args.rationale or ""})
    for f in args.files or []:
        d["implemented"].append({"at": now(), "file": f, "test": args.test})
    d["status"] = "implemented"
    save(d)
    print(f"Recorded {len(args.files or [])} files and 1 decision for {args.slug}.")
    return 0


def verify(args) -> int:
    d = load(args.slug)
    project = Path(args.project or d["project"] or "")
    if not project or not project.exists():
        print(f"ERROR: project directory not found: {project}")
        return 2
    cmd = [sys.executable or "py", "-m", "unittest", "discover", "-s", str(project), "-v"]
    proc = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace",
                          timeout=args.timeout, cwd=str(project))
    out = (proc.stdout or "") + (proc.stderr or "")
    ran = re.search(r"Ran (\d+) tests?", out)
    ok = proc.returncode == 0
    result = {"at": now(), "command": " ".join(cmd), "project": str(project),
              "returncode": proc.returncode, "tests_run": int(ran.group(1)) if ran else None,
              "passed": ok, "output_tail": out[-1500:]}
    d.setdefault("verifications", []).append(result)
    d["status"] = "verified" if ok else "verification_failed"
    save(d)
    print(f"VERIFY {d['slug']}: {'PASS' if ok else 'FAIL'} ({result['tests_run']} tests, rc={proc.returncode})")
    if not ok:
        print(out[-1500:])
    return 0 if ok else 1


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("plan"); p.add_argument("slug", nargs="?"); p.add_argument("--request", required=True)
    p.add_argument("--project"); p.add_argument("--target")
    p = sub.add_parser("check"); p.add_argument("slug")
    p = sub.add_parser("record"); p.add_argument("slug"); p.add_argument("--decision", required=True)
    p.add_argument("--rationale"); p.add_argument("--files", nargs="*"); p.add_argument("--test")
    p = sub.add_parser("verify"); p.add_argument("slug"); p.add_argument("--project"); p.add_argument("--timeout", type=int, default=120)
    args = ap.parse_args()
    if args.cmd == "plan":
        plan(args); return 0
    if args.cmd == "check":
        return check(args)
    if args.cmd == "record":
        return record(args)
    return verify(args)


if __name__ == "__main__":
    sys.exit(main())
