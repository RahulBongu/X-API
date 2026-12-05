# No-X-API research system: public @RohOnChain material

A local, searchable knowledge base built **only** from permitted public sources:
third-party thread mirrors, public search-result snippets, public GitHub documents,
and public arXiv papers. It uses Python 3 standard library only (sqlite3 + FTS5).

## Guarantees

- No X API key, no paid service, no X scraping, no automated X website interaction,
  no login bypass, no circumvention of platform controls.
- `collect.py` refuses any request to `x.com`, `twitter.com`, `t.co`, `twimg.com`.
  X URLs are recorded as metadata from third-party pages and are never fetched.
- Raw fetched bytes are preserved in `data/raw/` with per-URL `.meta.json` files.
- Source records and analytical summaries are stored separately:
  - Sources: `data/extracted/*.json`, `data/imports/*.md`, `data/kb.sqlite3`
  - Summaries/opinions: `data/summaries.jsonl`, `data/analysis.md`
- Every answer cites record IDs with original URLs and verification status.
- Dedup is by canonical URL and SHA-256 of normalized text; re-import is safe.
- Nothing is invented. Unavailable material is documented in `data/limitations.md`.

## Layout

```
targets.py                 normalize any username/post ID, isolate namespaces (no X access)
build_archive_artifacts.py derives media/resources/search-log/gap JSONL and coverage docs
agent.py                   AI research agent: plan → tools → answer with citations → memory → eval
model_layer.py             provider-independent OpenAI-compatible client (SubQ, OpenRouter, mock)
agent_loop.py              model-powered tool-using agent loop + guarded tool runtime
eval_agent.py              29-task controlled evaluation with held-out cases and metrics
orchestrator.py            persistent research orchestrator: plan, run, retries, coverage
media_intake.py            media register/classify/record; never marks unviewed media inspected
build_orchestrator.py      request → evidence-mapped requirements → verify the built feature
AGENT_INSTRUCTIONS.md      reusable research/build invariants (model-agnostic)
sandbox/                   designated test projects built through the orchestrator
build/                     build plans, decisions and verification records
collect.py                 fetch permitted sources, parse, save raw + normalized records
research_kb.py             KB CLI: init/ingest/import-file/search/ask/stats/limitations/export
verify_sources.py          fetch primary papers/docs and public code for static review
migrate.py                 documented evidence-hierarchy migration (preserves IDs)
audit.py                   exact inventory/coverage audit -> data/inventory.md
make_cards.py / cards.py   generate and query 10 technical knowledge cards
run_tests.py               runs 22 questions + both suites -> searches/test_results.md
tests/test_kb.py           7 self-tests (dedup, filters, FTS, blocklist, citations)
tests/test_retrieval.py    15 retrieval/citation/uncertainty/import tests
data/raw/                  original HTTP responses + retrieval metadata
data/verify/raw/           primary-text and code raw bytes + metadata; commit_dates.json
data/extracted/            normalized records, search snippets, imports, verification records
data/imports/              verbatim text preserved from web-fetch-only mirrors
data/kb.sqlite3            FTS5 index (generated; safe to rebuild)
data/summaries.jsonl       machine-readable analysis, separate from source records
data/analysis.md           organized findings, verification, contradictions
data/limitations.md        coverage gaps and inaccessible sources
data/inventory.md          exact inventory + reconciled coverage
data/observations.jsonl    conflicting observations preserved separately (9)
data/gap_dispositions.jsonl status of all 14 original gaps
data/verification/         mutual-exclusion validation note
data/verify/repo_trees.json preserved GitHub tree listings
data/cards_extra.json      Phase 8 card definitions
data/next_round.md         ranked missing material and import guidance
data/migrations/           migration note
cards/                     14 separate technical knowledge cards + index.json
searches/questions.txt     22 challenging questions
searches/test_results.md   generated answers with verified citations
```

## Usage (Windows PowerShell)

```powershell
cd C:\xapi

# Rebuild the corpus from preserved raw sources and manifests
py collect.py                       # optional: re-fetch permitted URLs into data/raw/
py verify_sources.py --reuse         # re-extract verification sources from preserved raw bytes
py research_kb.py init --reset
py research_kb.py ingest
py migrate.py                       # assigns evidence tiers; preserves record IDs
py audit.py                         # refresh data/inventory.md

# Search
py research_kb.py search "Bregman projection" --limit 5
py research_kb.py search "Markov" --type rattibha_mirror --from-date 2026-05-01
py research_kb.py search "Kelly" --verification mirror_verbatim --topic "prediction markets"
py research_kb.py search "Bregman" --tier A --id R0039
py research_kb.py ask "exact 12 steps" --id R0037   # prints INSUFFICIENT EVIDENCE

# Source-linked answers (extractive; citations printed at the end)
py research_kb.py ask "What does the 2026-07-19 review say about profit claims?" --limit 5

# Import additional material incrementally (no duplicates)
py research_kb.py import-file my_export.md --url <source-url> --date 2026-08-01 `
  --type user_import --author "Roan" --note "user-provided copy" --topics "trading,AI"
py research_kb.py import-file dumps\ --note "exported research files"

# Inspect
py research_kb.py stats
py research_kb.py limitations
py research_kb.py export --output data/records_export.jsonl
py cards.py list
py cards.py show TC03

# Test
py tests\test_kb.py
py tests\test_retrieval.py
py run_tests.py
```

### Research agent

```powershell
py agent.py ask "What is the mutual exclusion constraint defect?"
py agent.py ask "exact 12 steps" --target 2042285940572635265   # scoped to one post
py agent.py providers   # shows availability without printing keys
py agent.py loop "How is Proposition 4.1 stated?" --model offline
py agent.py eval        # 15 golden cases
py agent.py memory      # past questions (deduplicated)
py agent.py tools       # available tools
```

The agent routes each question to tools (`search_kb`, `get_record`, `show_card`,
`conflicts`, `coverage`, `media`), answers extractively with `[R####]` citations and an
evidence label (`VERIFIED PRIMARY EVIDENCE`, `MIRROR-ATTRIBUTED`, `MIXED EVIDENCE`,
`INSUFFICIENT EVIDENCE`, `NO EVIDENCE`), and records interactions in
`agent/memory.jsonl`. It never fetches X, executes repository code, or invents sources.

### Model layer (`loop`)

`py agent.py loop "..."` runs the same tool loop against a model:

| Provider | Model | Endpoint | Key env |
|---|---|---|---|
| SubQ | `subq-savant-1.4` | `https://api.subq.ai/v1` | `SUBQ_API_KEY` |
| NVIDIA NIM | select from the [API Catalog](https://build.nvidia.com/models) via `NVIDIA_MODEL` | `https://integrate.api.nvidia.com/v1` | `NVIDIA_API_KEY` |
| OpenRouter (optional worker) | `stealth/tinsel-alpha` | `https://openrouter.ai/api/v1` | `OPENROUTER_API_KEY` |
| offline | deterministic planner | local | none |

`--model auto` uses SubQ only if its key is present, otherwise the offline planner.
Without a key, `loop` reports `PROVIDER UNAVAILABLE` and never silently pretends a model ran.
The runtime is stdlib-only (urllib); no SDK is required. Tools are restricted: file reads
inside the workspace, writes/tests only in a designated project, X hosts always blocked.

### NVIDIA NIM

NVIDIA NIM is a first-class provider using its documented OpenAI-compatible endpoint
(`POST https://integrate.api.nvidia.com/v1/chat/completions`). Model IDs come from the
NVIDIA API Catalog and must be chosen explicitly:

```powershell
$env:NVIDIA_MODEL = "meta/llama-3.3-70b-instruct"   # any catalog model ID
py agent.py providers                              # shows availability without the key
```

The full secure workflow (hidden key input, request plan, cost approval, bounded smoke
test, real tool-call loop, citation validation, cleanup):

```powershell
.\scripts\finalize.ps1 -Provider nvidia -Model "meta/llama-3.3-70b-instruct"
```

Tool calling is sent in the standard chat-completions format; it only works if the
selected catalog model supports it. Per-model pricing is not assumed: the request plan
reports cost as unknown and still requires approval. For a session-only manual run:

```powershell
$env:NVIDIA_API_KEY = "<key>"
py agent.py loop "How is Proposition 4.1 stated?" --model nvidia
```

### Controlled evaluation

```powershell
py eval_agent.py     # 29 tasks, held-out cases, metrics -> searches/eval_results.json
```

Current result: **29/29 passed (3/3 held-out)**; 22/22 citation checks and 22/22
uncertainty checks. Provider comparison is blocked while no API keys are configured.
Phase 10 record: `searches/phase10_verification.md`.

### Final setup and verification (one command)

```powershell
.\scripts\finalize.ps1
```

It verifies Python/workspace/config, runs all 12 suites and the golden eval,
checks provider keys without printing them, optionally accepts a hidden key
input (process-scoped only), shows the bounded request plan and asks before any
billable call, runs the live smoke + real tool-call test when approved, then runs
the final regression and writes `searches/finalize_report.md`.

Exit codes: `0` success (or live explicitly skipped), `1` test/eval failure,
`2` configuration failure, `3` live validation requested but provider unavailable.

```powershell
.\scripts\finalize.ps1 -NonInteractive -SkipLive   # CI / offline-only, never prompts
```

## Backup and recovery

```powershell
Copy-Item data\kb.sqlite3 data\backups\kb_manual.sqlite3
py -c "import sqlite3; print(sqlite3.connect(r'data/backups/kb_manual.sqlite3').execute('PRAGMA integrity_check').fetchone()[0])"
Copy-Item data\backups\kb_manual.sqlite3 data\kb.sqlite3 -Force   # restore
py research_kb.py stats
```

`data/backups/` is gitignored. The KB is fully rebuildable from
`data/extracted/*.json` with `py research_kb.py init --reset; py research_kb.py ingest;
py migrate.py`.

## Troubleshooting

| Symptom | Cause / fix |
|---|---|
| `PROVIDER UNAVAILABLE` | `SUBQ_API_KEY` not set. Set it and retry; nothing was sent. |
| HTTP 400 `unsupported_value` | `temperature` sent to SubQ. Omit it (the adapter does by default). |
| `content: null`, `finish_reason: length` | Reasoning consumed `max_tokens`. Omit `max_tokens` or set it above 16,000. |
| `NO EVIDENCE` / `INSUFFICIENT EVIDENCE` | The archive genuinely lacks the answer; import material or accept the limit. |
| DuckDuckGo/Mojeek challenge | Search providers are blocked. Do not bypass; use permitted mirrors or user-supplied material. |
| Cloudflare 403 on Rattibha | Direct scripted access is blocked by design; use the web fetch tool or supplied text. |

## Cost and execution limits

- Billable calls never happen without an explicit approval (`-ApproveLiveCosts`
  or an interactive `y`). Noninteractive mode never auto-approves.
- The live check is bounded: at most 4 requests, `--max-tokens 512` by default,
  3 loop steps and 3 tool calls. Documented pricing is $0.10/M input and $0.50/M
  output, so a bounded run costs well under one cent.
- `AgentLoop` enforces `max_steps`, `max_tool_calls`, a request limit, context
  trimming and cooperative cancellation.

## New targets


```powershell
py targets.py normalize '@some_user'      # or a post URL / numeric post ID
py targets.py init '@some_user'            # isolated research/<id>/ namespace
py research_kb.py --db research\<id>\data\kb.sqlite3 ingest
py targets.py check '@some_user'           # record count + identity guard
```

`@RohOnChain` normalizes to the existing archive at `C:\xapi`; every other
target gets an isolated namespace. The `--db` option must appear before the
subcommand. No X host is contacted by any of these commands.

### Import formats

- `.txt` / `.md` / `.html`: one record per file.
- `.jsonl`: one JSON object per line with `text` plus optional metadata keys.
- `.json`: a list of such objects, or a single object.
- Metadata flags on `import-file` override per-item values.
- Re-running the same import reports `unchanged` / `merged-duplicate`; it never
  creates a duplicate record. Changed text at the same URL becomes a new version
  and the old record is marked superseded.

### Metadata filters

`--type`, `--verification`, `--from-date`, `--to-date`, `--topic`, `--author`,
`--tier`, `--completeness`, `--id` work on both `search` and `ask`.

### Evidence hierarchy

| Tier | Meaning |
|---|---|
| A | Original content or primary technical evidence (papers, primary full text) |
| B | Full third-party mirror of content attributed to the author — attribution not authenticated |
| C | Independent technical documentation, analysis, or public source code |
| D | Search snippets, incomplete extracts, partial profile metadata |

Stored separately per record: `evidence_tier`, `authenticity`, `completeness`,
`date_certainty`, `verification_status`. See `data/inventory.md`. `ask` prints
`NO EVIDENCE` for absent thread IDs/periods and `INSUFFICIENT EVIDENCE` when
only D-tier snippets/teasers are retrieved.

## Verification labels

| Label | Meaning |
|---|---|
| `mirror_verbatim` | Text preserved from a third-party mirror; claims not independently verified |
| `mirror_verbatim_incomplete` | Only a teaser/partial text was accessible |
| `public_document` | Public GitHub file; authorship claimed by the repository |
| `primary_source` | Public arXiv document used to check cited claims |
| `search_snippet_unverified` | Search-engine indexed snippet; discovery clue only |
| `user_provided_unverified` | Material imported by the user; not independently verified |

## Current corpus (2026-12-05)

57 unique records: 12 full ThreadNavigator threads, 11 Rattibha records, 7 GitHub documents,
2 arXiv abstracts, 2 full arXiv texts, 2 official documentation records, 10 statically
reviewed source files, 12 search snippets. 21 distinct X status URLs are recorded as
metadata only. Evidence tiers: A=4, B=18, C=19, D=16.
This is a **partial sample**, not the entire account — see `data/limitations.md` and
the ranked intake manifest in `data/next_round.md`.

## Test results (2026-12-05)

- `tests/test_kb.py`: 8 tests, OK.
- `tests/test_retrieval.py`: 15 tests, OK.
- `tests/test_phase8.py`: 8 tests, OK.
- `tests/test_targets.py`: 6 tests, OK.
- `tests/test_archive.py`: 5 tests, OK (media references are never marked inspected; coverage honesty).
- `tests/test_agent.py`: 12 tests, OK.
- `tests/test_orchestrator.py`: 5 tests, OK (persistent state, retries, coverage).
- `tests/test_media_intake.py`: 6 tests, OK (idempotent registration; inspection refused for missing files).
- `tests/test_build.py`: 5 tests, OK (evidence mapping, check, verify pass/fail).
- `tests/test_model_layer.py`: 17 tests, OK (config/redaction, retries, tool calls, vision gating, limits).
- `tests/test_agent_loop.py`: 20 tests, OK (target DB isolation, context trimming, sandbox guards, cancellation).
- `tests/test_eval.py`: 2 tests, OK (task coverage and honest metrics).
- Overall: 12 suites, 109 tests passing. Phase 9 details: `searches/phase9_verification.md`;
  Phase 10 details: `searches/phase10_verification.md`.
- 22 questions run; every citation resolved to a real record with matching URL/date;
  no tracebacks. Full output: `searches/test_results.md`.
