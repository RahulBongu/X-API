#!/usr/bin/env python3
"""Bounded live smoke test for the configured reasoning provider.

Never prints or stores credentials. Without --approve it performs no request.
Exit codes: 0 success, 1 validation failure, 3 provider unavailable, 4 approval missing.

Usage:
  py scripts/live_check.py --dry-run
  py scripts/live_check.py --approve [--provider subq] [--max-tokens 512]
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "sandbox" / "citation_checker"))
import agent  # noqa: E402
import agent_loop  # noqa: E402
import citation_checker  # noqa: E402
import model_layer as ml  # noqa: E402

QUESTION = ("Which record documents the mutual exclusion constraint defect? "
            "Search the knowledge base before answering and cite record IDs.")


def safe_client(cfg: ml.ProviderConfig, max_requests: int = 4, max_tokens: int = 512):
    return ml.ChatClient(cfg, max_requests=max_requests)


def plan(cfg: ml.ProviderConfig, max_tokens: int, max_steps: int = 3) -> dict:
    out_rate = cfg.output_cost_per_mtok
    return {
        "provider": cfg.name,
        "endpoint": cfg.base_url.rstrip("/") + "/chat/completions",
        "model": cfg.model,
        "requests": {"smoke": 1, "tool_loop_max": max_steps + 1},
        "max_tokens_per_request": max_tokens,
        "max_tool_calls": 3,
        "worst_case_output_cost_usd": round((max_tokens * (max_steps + 2) * out_rate) / 1e6, 6) if out_rate else None,
        "input_cost_per_mtok": cfg.input_cost_per_mtok,
        "output_cost_per_mtok": cfg.output_cost_per_mtok,
        "note": "Estimate only; actual reasoning tokens are billed as output.",
    }


def records_map() -> dict[str, str]:
    import sqlite3
    con = sqlite3.connect(ROOT / "data" / "kb.sqlite3")
    out = {r[0]: r[1] for r in con.execute("SELECT id, canonical_url FROM records WHERE superseded=0")}
    con.close()
    return out


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--provider", default="subq", choices=["subq", "openrouter", "nvidia"])
    ap.add_argument("--model", default=None, help="override the provider model ID (e.g. an NVIDIA catalog ID)")
    ap.add_argument("--max-tokens", type=int, default=512)
    ap.add_argument("--approve", action="store_true", help="explicit approval for billable requests")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    cfg = ml.provider_config(args.provider)
    if args.model:
        cfg.model = args.model
    if args.dry_run:
        print(json.dumps(plan(cfg, args.max_tokens), indent=2))
        return 0
    if not args.approve:
        print("APPROVAL REQUIRED: re-run with --approve after reviewing --dry-run.")
        return 4
    if not ml.available(cfg):
        print(f"PROVIDER UNAVAILABLE: {cfg.api_key_env} is not set.")
        return 3
    if not cfg.model:
        print(f"MODEL REQUIRED: select a model for {cfg.name} (NVIDIA_MODEL or --model). See https://build.nvidia.com/models")
        return 2

    client = safe_client(cfg, max_tokens=args.max_tokens)
    summary: dict = {"provider": cfg.name, "model": cfg.model, "requests": []}

    # 1) bounded smoke request
    try:
        resp = client.generate(
            [{"role": "user", "content": "Reply with exactly SMOKE_OK and nothing else."}],
            max_tokens=args.max_tokens, reasoning_effort="low")
    except ml.ProviderError as exc:
        print(f"PROVIDER ERROR (smoke): {ml.redact(str(exc), cfg)}")
        return 3
    summary["requests"].append({"kind": "smoke", "ok": True, "model_returned": resp.model,
                                "latency_ms": resp.latency_ms, "usage": resp.usage.to_dict(),
                                "finish_reason": resp.finish_reason,
                                "content": (resp.text or "")[:80]})
    print(f"SMOKE OK model={resp.model} latency_ms={resp.latency_ms} usage={resp.usage.to_dict()}")

    # 2) real tool-calling loop (the model decides; nothing is simulated)
    runtime = agent_loop.ToolRuntime(db_path=ROOT / "data" / "kb.sqlite3")
    loop = agent_loop.AgentLoop(client, runtime, max_steps=3, max_tool_calls=3,
                                guard=runtime.missing_reference, memory=False)
    try:
        out = loop.run(QUESTION)
    except ml.ProviderError as exc:
        print(f"PROVIDER ERROR (tool loop): {ml.redact(str(exc), cfg)}")
        return 3
    summary["requests"].append({"kind": "tool_loop", "tools_used": out["tools_used"],
                                "tool_calls": out["tool_calls"], "tool_errors": out["tool_errors"],
                                "citation_check": out["citation_check"],
                                "usage": out["usage"]})
    if out["tool_calls"] == 0:
        print("NO TOOL CALL OBSERVED: the model answered without calling a tool (not simulated).")
    else:
        print(f"TOOL LOOP OK tools={out['tools_used']} citations={out['citation_check']}")

    # 3) independent validation of the answer's citations
    check = citation_checker.validate(out["answer"], records_map())
    summary["independent_validation"] = check
    print(f"INDEPENDENT VALIDATION valid={check['valid']} unknown={check['unknown']} url_missing={check['url_missing_for']}")
    summary["usage_total"] = client.usage.to_dict()
    (ROOT / "searches").mkdir(exist_ok=True)
    (ROOT / "searches" / "live_check_result.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    return 0 if check["valid"] else 1


if __name__ == "__main__":
    sys.exit(main())
