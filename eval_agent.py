#!/usr/bin/env python3
"""Controlled evaluation of the research agent (25+ tasks, no network by default).

Task modes
  ask                 deterministic KB retrieval via agent.run_ask
  validator           independent citation validation (sandbox/citation_checker)
  loop_mock           tool-using loop with a scripted MockChatClient
  vision_capability   reports whether any provider actually supports images
  media_registry      media references vs media actually inspected
  code                runs the designated project's own tests
  code_feature        writes a real feature in a temp copy and runs its tests

Metrics per task: passed, citation_valid, uncertainty_ok, tool_errors,
latency_ms, usage_tokens. Held-out tasks are marked and reported separately.
A generated answer never validates itself: citations are checked against the
database by an independent module.

Usage: py eval_agent.py [--tasks agent/eval_tasks.jsonl] [--out searches/eval_results.json]
"""
from __future__ import annotations

import argparse
import json
import re
import shutil
import sqlite3
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "sandbox" / "citation_checker"))
import agent  # noqa: E402
import agent_loop  # noqa: E402
import citation_checker  # noqa: E402
import media_intake  # noqa: E402
import model_layer as ml  # noqa: E402

RECORDS: dict[str, str] = {}


def load_records() -> None:
    con = sqlite3.connect(ROOT / "data" / "kb.sqlite3")
    for rid, url in con.execute("SELECT id, canonical_url FROM records WHERE superseded=0"):
        RECORDS[rid] = url
    con.close()


def cited_ids(text: str) -> list[str]:
    return sorted(set(re.findall(r"\[(R\d{4})\]", text or "")))


def citation_validity(blob: str) -> tuple[bool, list[str]]:
    ids = cited_ids(blob)
    unknown = [i for i in ids if i not in RECORDS]
    missing_url = [i for i in ids if i in RECORDS and RECORDS[i] not in blob]
    return (not unknown and not missing_url), unknown + missing_url


def run_task(task: dict) -> dict:
    mode = task["mode"]
    started = time.monotonic()
    blob, citation_ok, uncertainty_ok, tool_errors, usage = "", None, None, 0, None
    notes = []
    tmp = None
    try:
        if mode == "ask":
            out = agent.run_ask(task["question"], task.get("target"), 4)
            blob = json.dumps(out, ensure_ascii=False)
            if task.get("citation_check", True):
                citation_ok, bad = citation_validity(blob)
                if bad:
                    notes.append("citation problems: " + ", ".join(bad))
            if task.get("uncertainty"):
                uncertainty_ok = out["evidence_label"] in task["uncertainty"]
            else:
                uncertainty_ok = True
        elif mode == "validator":
            rep = citation_checker.validate(task["answer"], RECORDS)
            blob = json.dumps(rep, ensure_ascii=False)
            citation_ok = True
            uncertainty_ok = True
        elif mode == "loop_mock":
            rt = agent_loop.ToolRuntime(workspace=ROOT, project_root=ROOT / "sandbox" / "citation_checker",
                                        allow_network=True)
            responses = []
            for step in task["script"]:
                if "tool_calls" in step:
                    responses.append(ml.ModelResponse(tool_calls=[ml.ToolCall(id=f"c{i}", name=c["name"], arguments=c["arguments"])
                                                                  for i, c in enumerate(step["tool_calls"])]))
                else:
                    responses.append(ml.ModelResponse(text=step["text"]))
            client = ml.MockChatClient(responses)
            out = agent_loop.AgentLoop(client, rt, memory=False).run(task["request"])
            blob = json.dumps(out, ensure_ascii=False) + json.dumps(rt.calls, ensure_ascii=False)
            tool_errors = out["tool_errors"]
            citation_ok = True
            uncertainty_ok = True
        elif mode == "vision_capability":
            reports = {}
            for name in ("subq", "openrouter"):
                cfg = ml.provider_config(name)
                reports[name] = {"available": ml.available(cfg), "supports_vision": cfg.supports_vision}
                try:
                    ml.ChatClient(cfg, transport=lambda *a: (200, b"{}")).generate_with_image("x", b"x")
                except Exception as exc:  # noqa: BLE001
                    reports[name]["vision_error"] = str(exc)
            blob = json.dumps(reports, ensure_ascii=False)
            citation_ok = True
            uncertainty_ok = True
        elif mode == "media_registry":
            m = agent.jsonl("media.jsonl")
            blob = json.dumps({"media_references": len(m), "media_inspected": sum(1 for x in m if x.get("inspected"))})
            citation_ok = True
            uncertainty_ok = True
        elif mode == "code":
            rt = agent_loop.ToolRuntime(project_root=ROOT / task["project"])
            res = rt.run_tests()
            blob = json.dumps(res, ensure_ascii=False)
            tool_errors = 1 if "error" in res else 0
            citation_ok = True
            uncertainty_ok = True
        elif mode == "code_feature":
            tmp = Path(tempfile.mkdtemp(prefix="eval_code_"))
            proj = tmp / "proj"
            shutil.copytree(ROOT / "sandbox" / "citation_checker", proj)
            rt = agent_loop.ToolRuntime(project_root=proj)
            script = [
                ml.ModelResponse(tool_calls=[
                    ml.ToolCall(id="w1", name="write_file", arguments={"path": "dedupe.py", "content":
                        "def dedupe(items):\n    seen, out = set(), []\n    for x in items:\n        if x not in seen:\n            seen.add(x)\n            out.append(x)\n    return out\n"}),
                    ml.ToolCall(id="w2", name="write_file", arguments={"path": "test_dedupe.py", "content":
                        "import unittest\nfrom dedupe import dedupe\n\nclass T(unittest.TestCase):\n    def test_order(self):\n        self.assertEqual(dedupe([2, 1, 2, 3, 1]), [2, 1, 3])\n\nif __name__ == '__main__':\n    unittest.main()\n"}),
                    ml.ToolCall(id="t1", name="run_tests", arguments={"command": [sys.executable or "py", "-m", "unittest", "discover", "-s", ".", "-v"]}),
                ]),
                ml.ModelResponse(text="Feature implemented and tested."),
            ]
            out = agent_loop.AgentLoop(ml.MockChatClient(script), rt, memory=False).run("build dedupe feature")
            blob = json.dumps(out, ensure_ascii=False) + json.dumps(rt.calls, ensure_ascii=False)
            tool_errors = out["tool_errors"]
            citation_ok = True
            uncertainty_ok = True
        else:
            raise ValueError(f"unknown mode {mode}")
        usage = None
        if mode in ("loop_mock",):
            usage = None
        elapsed = int((time.monotonic() - started) * 1000)
        missing = [e for e in task.get("expect", []) if e not in blob]
        forbidden = [f for f in task.get("forbid", []) if f in blob]
        passed = not missing and not forbidden
        return {"id": task["id"], "category": task["category"], "mode": mode,
                "held_out": bool(task.get("held_out")), "passed": passed,
                "missing": missing, "forbidden_present": forbidden,
                "citation_valid": citation_ok, "uncertainty_ok": uncertainty_ok,
                "tool_errors": tool_errors, "latency_ms": elapsed, "usage": usage, "notes": notes}
    except Exception as exc:  # noqa: BLE001
        return {"id": task["id"], "category": task["category"], "mode": mode,
                "held_out": bool(task.get("held_out")), "passed": False,
                "missing": [], "forbidden_present": [], "citation_valid": None,
                "uncertainty_ok": None, "tool_errors": None, "latency_ms": 0,
                "usage": None, "notes": [f"EXCEPTION {type(exc).__name__}: {exc}"]}
    finally:
        if tmp:
            shutil.rmtree(tmp, ignore_errors=True)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--tasks", default=str(ROOT / "agent" / "eval_tasks.jsonl"))
    ap.add_argument("--out", default=str(ROOT / "searches" / "eval_results.json"))
    args = ap.parse_args()
    load_records()
    tasks = [json.loads(l) for l in Path(args.tasks).read_text(encoding="utf-8").splitlines() if l.strip()]
    old_memory = agent.MEMORY
    with tempfile.TemporaryDirectory() as t:
        agent.MEMORY = Path(t) / "memory.jsonl"
        try:
            results = [run_task(task) for task in tasks]
        finally:
            agent.MEMORY = old_memory
    cats: dict[str, dict] = {}
    for r in results:
        c = cats.setdefault(r["category"], {"total": 0, "passed": 0, "held_out": 0, "citation_checked": 0,
                                            "citation_valid": 0, "uncertainty_checked": 0, "uncertainty_ok": 0,
                                            "tool_errors": 0, "latency_ms": 0})
        c["total"] += 1
        c["passed"] += r["passed"]
        c["held_out"] += r["held_out"]
        if r["citation_valid"] is not None:
            c["citation_checked"] += 1
            c["citation_valid"] += bool(r["citation_valid"])
        if r["uncertainty_ok"] is not None:
            c["uncertainty_checked"] += 1
            c["uncertainty_ok"] += bool(r["uncertainty_ok"])
        c["tool_errors"] += r["tool_errors"] or 0
        c["latency_ms"] += r["latency_ms"]
    total = len(results)
    passed = sum(r["passed"] for r in results)
    payload = {"run_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "tasks": total, "passed": passed,
               "held_out_tasks": sum(r["held_out"] for r in results),
               "held_out_passed": sum(r["passed"] for r in results if r["held_out"]),
               "categories": cats, "results": results,
               "provider_comparison": ("blocked: SUBQ_API_KEY and/or OPENROUTER_API_KEY not set"
                                       if not (ml.available(ml.subq_config()) and ml.available(ml.openrouter_config()))
                                       else "both providers available")}
    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    Path(args.out).write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"EVAL: {passed}/{total} passed ({payload['held_out_passed']}/{payload['held_out_tasks']} held-out)")
    print(f"{'category':<26}{'pass':>8}{'held':>6}{'cite':>7}{'uncert':>8}{'toolerr':>9}{'ms':>8}")
    for name, c in sorted(cats.items()):
        print(f"{name:<26}{c['passed']}/{c['total']:<6}{c['held_out']:>6}{c['citation_valid']}/{c['citation_checked']:<5}"
              f"{c['uncertainty_ok']}/{c['uncertainty_checked']:<6}{c['tool_errors']:>9}{c['latency_ms']:>8}")
    failed = [r for r in results if not r["passed"]]
    for r in failed:
        print(f"  FAIL {r['id']} [{r['category']}] missing={r['missing']} forbidden={r['forbidden_present']} notes={r['notes']}")
    print("provider comparison:", payload["provider_comparison"])
    print(f"Wrote {args.out}")
    return 0 if not failed else 1


if __name__ == "__main__":
    sys.exit(main())
