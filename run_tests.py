#!/usr/bin/env python3
"""Run the ten-plus test questions and write searches/test_results.md.

Each answer is produced by research_kb.py ask, which prints [R####] citations
followed by the original source URL, date and verification status. Nothing is
added or rewritten by this script.
"""
from __future__ import annotations

import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent
QUESTIONS = ROOT / "searches" / "questions.txt"
OUT = ROOT / "searches" / "test_results.md"
PY = sys.executable or "py"


def run(args: list[str]) -> str:
    proc = subprocess.run([PY, str(ROOT / "research_kb.py")] + args,
                          capture_output=True, text=True, encoding="utf-8", errors="replace")
    return (proc.stdout or "") + (proc.stderr or "")


def main() -> int:
    questions = [q.strip() for q in QUESTIONS.read_text(encoding="utf-8").splitlines() if q.strip()]
    lines = [
        "# Search-system test results",
        "",
        f"Generated: {datetime.now(timezone.utc).isoformat(timespec='seconds')}",
        "",
        f"Questions: {len(questions)}. Each block shows the exact command and the unmodified output of",
        "`research_kb.py ask`, including its `[R####]` citations and the source URL/date/verification",
        "printed at the end of every answer. These are extractive answers from retrieved records,",
        "not independent fact-checks.",
        "",
    ]
    for i, q in enumerate(questions, 1):
        out = run(["ask", q, "--limit", "4", "--per-record", "2"])
        lines += [
            f"## Q{i}. {q}",
            "",
            "```powershell",
            f'py research_kb.py ask "{q}" --limit 4 --per-record 2',
            "```",
            "",
            "```text",
            out.rstrip(),
            "```",
            "",
        ]
    for suite in ("tests/test_kb.py", "tests/test_retrieval.py", "tests/test_phase8.py",
                  "tests/test_targets.py", "tests/test_archive.py", "tests/test_agent.py",
                  "tests/test_orchestrator.py", "tests/test_media_intake.py", "tests/test_build.py",
                  "tests/test_model_layer.py", "tests/test_agent_loop.py", "tests/test_eval.py"):
        proc = subprocess.run([PY, str(ROOT / suite)], capture_output=True, text=True,
                              encoding="utf-8", errors="replace")
        lines += [
            f"## Test suite: `{suite}`",
            "",
            "```text",
            ((proc.stdout or "") + (proc.stderr or "")).strip(),
            "```",
            "",
        ]
    lines += [
        "## Filter demonstration",
        "",
        "```text",
        run(["search", "Markov", "--type", "rattibha_mirror", "--from-date", "2026-05-01", "--limit", "3"]).rstrip(),
        "```",
        "",
        "## Corpus statistics",
        "",
        "```text",
        run(["stats"]).rstrip(),
        "```",
        "",
    ]
    OUT.write_text("\n".join(lines), encoding="utf-8")
    print(f"Wrote {OUT} with {len(questions)} tested questions")
    return 0


if __name__ == "__main__":
    sys.exit(main())
