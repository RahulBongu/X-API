#!/usr/bin/env python3
"""AI research agent over the local @RohOnChain knowledge base.

Architecture (no giant prompt, no external LLM, stdlib only):

  plan     rule-based intent routing: question -> ordered tool calls
  tools    search_kb, get_record, show_card, conflicts, coverage, media, observations
  execute  run tools against SQLite FTS5 + JSONL artifacts
  answer   extractive synthesis with [R####] citations and an evidence label
  memory   persistent JSONL of interactions (deduplicated, idempotent)
  evaluate golden question set with expected/forbidden evidence strings

The agent never fetches X, never executes repository code, and never invents a
source. If the archive lacks evidence it says NO EVIDENCE or INSUFFICIENT EVIDENCE.

Usage:
  py agent.py ask "How is the Bregman projection theorem stated?"
  py agent.py ask "exact 12 steps" --target 2042285940572635265
  py agent.py eval
  py agent.py memory [--limit 10]
  py agent.py tools
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sqlite3
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
import research_kb as kb  # noqa: E402
import targets  # noqa: E402

# Question boilerplate that carries no retrieval signal (extends research_kb.STOP).
STOP_EXTRA = {"say", "says", "said", "archive", "archives", "mean", "means", "meaning",
              "mention", "mentions", "mentioned", "talk", "talks", "discuss", "discussed",
              "discussion", "exactly", "actually", "really"}

AGENT_HOME = ROOT / "agent"
MEMORY = AGENT_HOME / "memory.jsonl"
GOLDEN = AGENT_HOME / "golden_questions.json"

SUFFICIENT = {"full", "full_text_of_file", "full_file", "abstract"}
PRIMARY = {"primary_source", "primary_source_full", "official_documentation"}


def now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def data_path(name: str) -> Path:
    return ROOT / "data" / name


def jsonl(name: str) -> list[dict]:
    p = data_path(name)
    if not p.exists():
        return []
    return [json.loads(l) for l in p.read_text(encoding="utf-8").splitlines() if l.strip()]


# ---------------------------------------------------------------------------
# tools
# ---------------------------------------------------------------------------


def clean_query(query: str) -> str:
    words = [w for w in query.split() if w.strip('",.:;?!()').lower() not in STOP_EXTRA]
    return " ".join(words) or query


def _norm_notation(s: str) -> str:
    """Normalize math notation for relevance scoring only. Stored records are unchanged."""
    return (s or "").lower().replace("\u221a", " sqrt ").replace("\u00d7", " x ").replace("\u2212", "-")


def tool_search_kb(con, query: str, limit: int = 5, record_id: str | None = None) -> dict:
    mq, toks = kb.match_query(clean_query(query))
    where, params = kb.build_where(argparse.Namespace(id=record_id))
    sql = f"""SELECT r.*, bm25(records_fts) AS score,
              snippet(records_fts, 3, '[', ']', ' … ', 12) AS snip
              FROM records_fts f JOIN records r ON r.rowid=f.rowid
              WHERE records_fts MATCH ? {where} ORDER BY score LIMIT ?"""
    # Fetch a wider candidate pool than requested so relevance can be judged
    # before the final cut (bm25 alone can bury a multi-term match below rank 4).
    candidate_limit = max(limit * 4, 20)
    try:
        rows = [dict(r) for r in con.execute(sql, [mq] + params + [candidate_limit])]
        if " AND " in mq and len(rows) < limit:
            # Strict matches did not fill the requested context: add OR
            # candidates (deduplicated) and let coverage ranking decide.
            orq, _ = kb.match_query(clean_query(query), "OR")
            seen = {r["id"] for r in rows}
            rows += [dict(r) for r in con.execute(sql, [orq] + params + [candidate_limit]) if r["id"] not in seen]
    except sqlite3.OperationalError:
        rows = []
    # Rank by how many distinct query terms each candidate actually covers.
    # An OR fallback can otherwise keep a single incidental-term match. Terms of
    # length 1 (e.g. the N in √N) are not scored; IR/IC of length 2 are.
    terms = [t.strip('"').lower() for t in toks]
    if len(terms) >= 2:
        def coverage(r: dict) -> int:
            hay = _norm_notation((r["text"] or "") + " " + (r["title"] or "") + " " + (r["topics"] or ""))
            return sum(1 for t in terms if len(t) > 1 and t in hay)
        scored = sorted(((coverage(r), r) for r in rows), key=lambda x: (-x[0], x[1]["score"]))
        rows = [r for cov, r in scored if cov >= 2][:limit]
    else:
        rows = rows[:limit]
    return {"tool": "search_kb", "query": query, "terms": toks, "results": rows}


def tool_get_record(con, record_id: str, max_chars: int = 1200) -> dict:
    r = con.execute("SELECT * FROM records WHERE id=?", (record_id,)).fetchone()
    if not r:
        return {"tool": "get_record", "record_id": record_id, "found": False}
    d = dict(r)
    return {"tool": "get_record", "record_id": record_id, "found": True,
            "record": {k: d[k] for k in ("id", "title", "canonical_url", "date_published", "date_certainty",
                                        "source_type", "evidence_tier", "authenticity", "completeness",
                                        "verification_status", "topics", "original_post_url")},
            "excerpt": (d["text"] or "")[:max_chars]}


def tool_show_card(card_id: str | None) -> dict:
    cards = ROOT / "cards"
    if not (cards / "index.json").exists():
        return {"tool": "show_card", "found": False}
    index = json.loads((cards / "index.json").read_text(encoding="utf-8"))
    if card_id:
        hit = [c for c in index if c["id"].lower() == card_id.lower()]
    else:
        hit = index
    if not hit:
        return {"tool": "show_card", "found": False, "cards": [c["id"] for c in index]}
    if card_id:
        data = json.loads((cards / hit[0]["file"]).read_text(encoding="utf-8"))
        return {"tool": "show_card", "found": True, "card": data}
    return {"tool": "show_card", "found": True, "cards": [{"id": c["id"], "name": c["name"]} for c in hit]}


def tool_conflicts(subject_terms: list[str] | None = None) -> dict:
    obs = jsonl("observations.jsonl")
    if subject_terms:
        obs = [o for o in obs if any(t in (o["subject"] + " " + json.dumps(o["values"])).lower() for t in subject_terms)]
    return {"tool": "conflicts", "observations": obs}


def tool_coverage() -> dict:
    gaps = jsonl("gap_dispositions.jsonl")
    return {"tool": "coverage",
            "counts": {s: sum(1 for g in gaps if g["disposition"] == s) for s in ("resolved", "partially_resolved", "unresolved")},
            "gaps": [{"id": g["id"], "question": g["question"], "disposition": g["disposition"]} for g in gaps],
            "report": "coverage_report.md" if (ROOT / "coverage_report.md").exists() else None}


def tool_media() -> dict:
    m = jsonl("media.jsonl")
    return {"tool": "media", "references": len(m), "inspected": sum(1 for x in m if x.get("inspected")),
            "note": "Media are reference-only; none was downloaded or viewed."}


# ---------------------------------------------------------------------------
# planner
# ---------------------------------------------------------------------------

TOOLBOX = {
    "search_kb": "Full-text search over source records (FTS5). Args: query, limit, record_id?",
    "get_record": "Look up one record's metadata and excerpt. Args: record_id",
    "show_card": "List or show technical cards. Args: card_id?",
    "conflicts": "Preserved conflicting observations. Args: subject_terms?",
    "coverage": "Gap dispositions and coverage counts.",
    "media": "Media reference counts and how many were actually inspected.",
}


def plan(question: str, record_id: str | None = None) -> list[dict]:
    q = question.lower()
    steps: list[dict] = []
    card = re.search(r"\btc\d{2}\b", question, re.I)
    if card:
        steps.append({"tool": "show_card", "args": {"card_id": card.group(0).upper()}})
    elif any(w in q for w in ("card", "cards")):
        steps.append({"tool": "show_card", "args": {}})
    if any(w in q for w in ("conflict", "contradict", "disagree", "different", "inconsisten")):
        terms = [w for w in re.findall(r"[a-z]{4,}", q) if w not in kb.STOP][:4]
        steps.append({"tool": "conflicts", "args": {"subject_terms": terms}})
    if any(w in q for w in ("missing", "gap", "inaccessible", "unavailable", "coverage", "not present")):
        steps.append({"tool": "coverage", "args": {}})
    if any(w in q for w in ("image", "video", "media", "chart", "screenshot", "audio")):
        steps.append({"tool": "media", "args": {}})
    idm = re.search(r"\b(R\d{4})\b", question)
    if idm:
        steps.append({"tool": "get_record", "args": {"record_id": idm.group(1)}})
    if record_id:
        steps.append({"tool": "get_record", "args": {"record_id": record_id}})
    if not steps or not any(s["tool"] in ("search_kb", "get_record") for s in steps):
        steps.append({"tool": "search_kb", "args": {"query": question, "limit": 5, "record_id": record_id}})
    return steps


def execute(con, steps: list[dict]) -> list[dict]:
    out = []
    for s in steps:
        name, a = s["tool"], s["args"]
        try:
            if name == "search_kb":
                out.append(tool_search_kb(con, a["query"], a.get("limit", 5), a.get("record_id")))
            elif name == "get_record":
                out.append(tool_get_record(con, a["record_id"]))
            elif name == "show_card":
                out.append(tool_show_card(a.get("card_id")))
            elif name == "conflicts":
                out.append(tool_conflicts(a.get("subject_terms")))
            elif name == "coverage":
                out.append(tool_coverage())
            elif name == "media":
                out.append(tool_media())
            else:
                out.append({"tool": name, "error": f"unknown tool {name}"})
        except Exception as exc:  # noqa: BLE001 - a failing tool must not kill the answer
            out.append({"tool": name, "error": f"{type(exc).__name__}: {exc}"})
    return out


# ---------------------------------------------------------------------------
# synthesis
# ---------------------------------------------------------------------------


def evidence_label(results: list[dict]) -> str:
    recs = [r for x in results if x.get("tool") == "search_kb" and "results" in x for r in x["results"]]
    recs += [x["record"] for x in results if x.get("tool") == "get_record" and x.get("found")]
    if not recs:
        return "NO EVIDENCE"
    if not any(r["completeness"] in SUFFICIENT for r in recs):
        return "INSUFFICIENT EVIDENCE"
    if all(r["verification_status"] in PRIMARY for r in recs):
        return "VERIFIED PRIMARY EVIDENCE"
    if all(r["evidence_tier"] == "B" for r in recs):
        return "MIRROR-ATTRIBUTED (unverified attribution)"
    return "MIXED EVIDENCE (see source labels)"


def synthesize(question: str, results: list[dict]) -> dict:
    label = evidence_label(results)
    answer_lines: list[str] = []
    sources: list[dict] = []
    seen = set()

    for x in results:
        if x.get("error"):
            answer_lines.append(f"- Tool `{x['tool']}` failed: {x['error']}")
            continue
        if x["tool"] == "search_kb":
            for r in x["results"]:
                snip = re.sub(r"\s+", " ", r["snip"]).strip()
                answer_lines.append(f"- {snip}  [{r['id']}]")
                if r["id"] not in seen:
                    seen.add(r["id"])
                    sources.append({"id": r["id"], "title": r["title"], "url": r["canonical_url"],
                                    "date": r["date_published"], "date_certainty": r["date_certainty"],
                                    "tier": r["evidence_tier"], "completeness": r["completeness"],
                                    "verification": r["verification_status"],
                                    "original_post_url": r["original_post_url"]})
        elif x["tool"] == "get_record":
            if not x["found"]:
                answer_lines.append(f"- Record {x['record_id']} does not exist in the archive.")
                continue
            rec = x["record"]
            answer_lines.append(f"- [{rec['id']}] {rec['title'] or '(untitled)'} | date={rec['date_published'] or 'unknown'}"
                                f" ({rec['date_certainty']}) | evidence={rec['evidence_tier']}/{rec['completeness']} | {rec['verification_status']}")
            if x["excerpt"]:
                answer_lines.append(f"  Excerpt: {re.sub(r'\s+', ' ', x['excerpt'])[:600]}")
            if rec["id"] not in seen:
                seen.add(rec["id"])
                sources.append({"id": rec["id"], "title": rec["title"], "url": rec["canonical_url"],
                                "date": rec["date_published"], "date_certainty": rec["date_certainty"],
                                "tier": rec["evidence_tier"], "completeness": rec["completeness"],
                                "verification": rec["verification_status"], "original_post_url": rec["original_post_url"]})
        elif x["tool"] == "show_card":
            if not x["found"]:
                answer_lines.append("- No matching card.")
            elif "card" in x:
                c = x["card"]
                answer_lines.append(f"- Card {c['id']}: {c['name']}. Verification: {c['verification']} Confidence: {c['confidence']}")
                for line in c.get("analyst_derived", [])[:3]:
                    answer_lines.append(f"  Analyst-derived verification: {line}")
                answer_lines.append(f"  Related records: {', '.join(c['related'][:12])}")
            else:
                answer_lines.append("- Cards: " + ", ".join(f"{c['id']} {c['name']}" for c in x["cards"]))
        elif x["tool"] == "conflicts":
            if not x["observations"]:
                answer_lines.append("- No preserved conflicting observations match.")
            for o in x["observations"][:4]:
                vals = "; ".join(f"{v['value']} [{'/'.join(v.get('source_records') or ['derived'])}]" for v in o["values"])
                answer_lines.append(f"- Conflict {o['id']} ({o['subject']}, {o['resolution']}): {vals}")
        elif x["tool"] == "coverage":
            answer_lines.append(f"- Gap dispositions: {x['counts']['resolved']} resolved, "
                                f"{x['counts']['partially_resolved']} partially resolved, {x['counts']['unresolved']} unresolved/inaccessible.")
            for g in x["gaps"][:6]:
                answer_lines.append(f"  {g['id']} [{g['disposition']}] {g['question']}")
        elif x["tool"] == "media":
            answer_lines.append(f"- Media references: {x['references']}; actually inspected: {x['inspected']}. {x['note']}")

    return {"question": question, "evidence_label": label, "answer": answer_lines, "sources": sources}


# ---------------------------------------------------------------------------
# memory
# ---------------------------------------------------------------------------


def memory_add(entry: dict) -> dict:
    AGENT_HOME.mkdir(parents=True, exist_ok=True)
    key = hashlib.sha256((entry["question"] + "|" + ",".join(entry["source_ids"])).encode()).hexdigest()[:16]
    rows = jsonl_rows(MEMORY)
    for r in rows:
        if r["key"] == key:
            r["times_asked"] = r.get("times_asked", 1) + 1
            r["last_asked_at"] = now()
            MEMORY.write_text("\n".join(json.dumps(x, ensure_ascii=False) for x in rows) + "\n", encoding="utf-8")
            return {"status": "incremented", "key": key, "times_asked": r["times_asked"]}
    entry = dict(entry, key=key, times_asked=1, first_asked_at=now(), last_asked_at=now())
    with MEMORY.open("a", encoding="utf-8") as f:
        f.write(json.dumps(entry, ensure_ascii=False) + "\n")
    return {"status": "added", "key": key}


def jsonl_rows(path: Path) -> list[dict]:
    if not path.exists():
        return []
    return [json.loads(l) for l in path.read_text(encoding="utf-8").splitlines() if l.strip()]


# ---------------------------------------------------------------------------
# target scoping
# ---------------------------------------------------------------------------


def resolve_db(target: str | None) -> tuple[Path, str | None, dict | None]:
    """Return (db_path, record_id_scope, target_info). Never contacts X."""
    if not target:
        return kb.DB, None, None
    t = targets.normalize(target)
    ns = targets.namespace(t)
    db = ns / "data" / "kb.sqlite3" if ns != ROOT else ROOT / "data" / "kb.sqlite3"
    scope = None
    if t["kind"] == "post":
        scope = t["post_id"]
    return db, scope, t


def record_for_post_id(con, post_id: str) -> str | None:
    for r in con.execute("SELECT id, canonical_url, original_post_url FROM records WHERE superseded=0"):
        if post_id in ((r["canonical_url"] or "") + (r["original_post_url"] or "")):
            return r["id"]
    return None


# ---------------------------------------------------------------------------
# public entry points
# ---------------------------------------------------------------------------


def run_ask(question: str, target: str | None = None, limit: int = 5) -> dict:
    db, scope, tinfo = resolve_db(target)
    # A post target belongs to whichever namespace actually retained it: check
    # the main archive first, then the isolated namespace for that target.
    candidates = [db]
    main_db = ROOT / "data" / "kb.sqlite3"
    if scope and db != main_db and main_db.exists():
        candidates.insert(0, main_db)
    db = next((c for c in candidates if c.exists()), db)
    if not db.exists():
        return {"question": question, "evidence_label": "NO EVIDENCE",
                "answer": [f"- No archive database exists for this target ({db}). Initialize it with targets.py."],
                "sources": [], "target": tinfo}
    old = kb.DB
    kb.DB = db
    try:
        con = kb.connect()
        record_id = None
        if scope:
            record_id = record_for_post_id(con, scope)
            if not record_id and main_db.exists() and db != main_db:
                con.close()
                con = sqlite3.connect(main_db)
                con.row_factory = sqlite3.Row
                record_id = record_for_post_id(con, scope)
            if not record_id:
                con.close()
                return {"question": question, "evidence_label": "NO EVIDENCE",
                        "answer": [f"- Post/thread {scope} is not retained in this archive (no full mirrored text). "
                                   "No answer can be given without evidence."],
                        "sources": [], "target": tinfo}
        guard = kb.absent_reference(con, question)
        if guard:
            con.close()
            return {"question": question, "evidence_label": "NO EVIDENCE",
                    "answer": [f"- {guard}"], "sources": [], "target": tinfo}
        steps = plan(question, record_id)
        results = execute(con, steps)
        con.close()
    finally:
        kb.DB = old
    out = synthesize(question, results)
    out["target"] = tinfo
    out["tools_used"] = [s["tool"] for s in steps]
    memory_add({"question": question, "source_ids": [s["id"] for s in out["sources"]],
                "evidence_label": out["evidence_label"], "tools_used": out["tools_used"],
                "target": tinfo["canonical_key"] if tinfo else "account:rohonchain"})
    return out


def print_answer(out: dict) -> None:
    print(f"QUESTION: {out['question']}")
    if out.get("target"):
        print(f"TARGET: {out['target']['canonical_key']} ({out['target']['kind']})")
    print(f"EVIDENCE LABEL: {out['evidence_label']}")
    for line in out["answer"]:
        print(line)
    if out["sources"]:
        print("\nSOURCES:")
        for s in out["sources"]:
            print(f"  [{s['id']}] {s['title'] or '(untitled)'}")
            print(f"      date={s['date'] or 'unknown'} ({s['date_certainty']})  evidence={s['tier']}/{s['completeness']}  verification={s['verification']}")
            print(f"      {s['url']}")
            if s.get("original_post_url"):
                print(f"      original post (metadata only, not fetched): {s['original_post_url']}")


def evaluate() -> int:
    spec = json.loads(GOLDEN.read_text(encoding="utf-8"))
    passed, failed = 0, []
    for case in spec["cases"]:
        out = run_ask(case["question"], target=case.get("target"), limit=case.get("limit", 5))
        blob = json.dumps(out, ensure_ascii=False)
        missing = [e for e in case.get("expect", []) if e not in blob]
        forbidden = [f for f in case.get("forbid", []) if f in blob]
        if not missing and not forbidden:
            passed += 1
        else:
            failed.append({"id": case["id"], "missing": missing, "forbidden_present": forbidden,
                           "label": out["evidence_label"]})
    total = len(spec["cases"])
    print(f"EVAL: {passed}/{total} passed")
    for f in failed:
        print(f"  FAIL {f['id']} label={f['label']} missing={f['missing']} forbidden={f['forbidden_present']}")
    return 0 if not failed else 1


def run_loop(args) -> int:
    from agent_loop import AgentLoop, OfflinePlannerClient, ToolRuntime
    import model_layer as ml
    db, _, tinfo = resolve_db(getattr(args, "target", None))
    if not db.exists():
        print(f"NO ARCHIVE: no database exists for this target ({db}). Initialize it with targets.py.")
        return 2
    runtime = ToolRuntime(project_root=Path(args.project) if args.project else None,
                          allow_network=args.allow_network, db_path=db)
    model = args.model
    if model == "auto":
        if ml.available(ml.subq_config()):
            model = "subq"
        elif ml.ready(ml.nvidia_config()):
            model = "nvidia"
        else:
            model = "offline"
    if model == "offline":
        client = OfflinePlannerClient()
    else:
        cfg = ml.provider_config(model)
        if not ml.available(cfg):
            print(f"PROVIDER UNAVAILABLE: {cfg.api_key_env} is not set; cannot call {cfg.name}/{cfg.model or '(no model)'}.")
            print("No silent fallback. Re-run with --model offline to use the deterministic planner.")
            return 2
        if not cfg.model:
            print(f"MODEL REQUIRED: {cfg.name} needs an explicit model ID (NVIDIA_MODEL). See https://build.nvidia.com/models")
            return 2
        client = ml.ChatClient(cfg)
    loop = AgentLoop(client, runtime, max_steps=args.max_steps, guard=runtime.missing_reference)
    out = loop.run(args.request)
    meta = {k: v for k, v in out.items() if k != "answer"}
    print(json.dumps(meta, indent=2, ensure_ascii=False)[:1800])
    print("\nANSWER:\n" + out["answer"])
    return 0 if out["citation_check"]["valid"] else 1


def providers_cmd(args) -> int:
    import model_layer as ml
    for cfg in (ml.subq_config(), ml.openrouter_config(), ml.nvidia_config()):
        print(f"{cfg.name}: model={cfg.model or '(none selected)'}  base={cfg.base_url}  key_env={cfg.api_key_env}  "
              f"available={ml.available(cfg)}  ready={ml.ready(cfg)}  tools={cfg.supports_tools}  vision={cfg.supports_vision}")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("ask"); p.add_argument("question"); p.add_argument("--target"); p.add_argument("--limit", type=int, default=5)
    sub.add_parser("eval")
    p = sub.add_parser("memory"); p.add_argument("--limit", type=int, default=10)
    sub.add_parser("tools")
    p = sub.add_parser("providers"); p.set_defaults(fn=providers_cmd)
    p = sub.add_parser("loop"); p.add_argument("request")
    p.add_argument("--model", default="auto", choices=["auto", "subq", "openrouter", "nvidia", "offline"])
    p.add_argument("--max-steps", type=int, default=6)
    p.add_argument("--allow-network", action="store_true")
    p.add_argument("--project")
    p.add_argument("--target", help="username, profile URL or post ID selecting the archive/namespace")
    p.set_defaults(fn=run_loop)
    args = ap.parse_args()
    if args.cmd == "providers" or args.cmd == "loop":
        return args.fn(args)
    if args.cmd == "ask":
        print_answer(run_ask(args.question, args.target, args.limit))
        return 0
    if args.cmd == "eval":
        return evaluate()
    if args.cmd == "memory":
        rows = jsonl_rows(MEMORY)
        for r in rows[-args.limit:]:
            print(f"{r['last_asked_at']}  x{r.get('times_asked',1)}  {r['evidence_label']:<32} {r['question'][:80]}")
        print(f"Memory entries: {len(rows)} ({MEMORY.relative_to(ROOT)})")
        return 0
    for name, desc in TOOLBOX.items():
        print(f"{name:<12} {desc}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
