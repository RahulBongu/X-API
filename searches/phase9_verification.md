# Phase 9 verification record (A–H)

Run 2026-12-05, workspace `C:\xapi`. No X host was contacted. No API key is set in this
environment, so every live-model item is marked BLOCKED rather than claimed.

## A. Mutual-exclusion finding

```powershell
py agent.py loop "What is the mutual exclusion constraint defect?" --model offline
py agent.py ask "violates constraints detect" --limit 2
```

- Loop result: `tool_calls: 1`, `citation_check.valid: true`, cited `R0042`, answer
  labelled `MIXED EVIDENCE (see source labels)` with the source URL
  `https://raw.githubusercontent.com/glady-dqi/rohonchain-strategy/main/src/arbitrage/constraints.py`,
  `date=unknown`, `C/full_file`, `static_code_review`.
- `R0048` (detect.py) is retrieved by the second query with its own URL, `C/full_file`.
- The complete limitation analysis is in `data/verification/mutual_exclusion.md` and card
  `TC01` (`py cards.py show TC01`).
- Limitation observed: a single "mutual exclusion" query does not retrieve R0048 because
  the precision filter requires two query terms in that record's text.

## B. Absent answers

```powershell
py agent.py loop "What did the author post in December 2026?" --model offline
py agent.py loop "exact 12 steps" --target 2042285940572635265 --model offline
```

- December 2026: `NO EVIDENCE: no records dated December 2026 exist in this archive.`
  (`stopped: no_evidence`, `tool_calls: 0`). This was a real regression found during
  verification: the first loop implementation returned an incidental R0004 match; the
  guard is now applied inside the loop for every model.
- 12-step: `INSUFFICIENT EVIDENCE` (teaser R0037 only), asserted in eval case E14 with
  `Step 1.` forbidden.

## C. Live model request

**BLOCKED.** `SUBQ_API_KEY` and `OPENROUTER_API_KEY` are not set in this environment.
No live request was made, and no result is claimed. Implemented and mock-tested instead:
`model_layer.ChatClient` with the SubQ config (`https://api.subq.ai/v1`,
`subq-savant-1.4`) and OpenRouter (`stealth/tinsel-alpha`). Exact setup:

```powershell
$env:SUBQ_API_KEY = "<your key>"      # never committed or printed
py agent.py providers
py agent.py loop "your question" --model subq
```

## D. Real tool call feeding the next step

- `kb_search` executed against the FTS5 database and returned real records.
- `tests/test_agent_loop.py::test_tool_result_enters_next_step` asserts the second model
  call contains the tool output (including `R0039`).
- Offline loop: 1 tool call, then an answer citing the returned record.

## E. Media

Real local files were generated in `sandbox/media_demo/` and registered:

| Media | What was actually done | Recorded state |
|---|---|---|
| `chart.png` (900x360) | PIL validation, then the actual image was viewed with the session's image-reading tool; visible text extracted: `IR = IC x sqrt(N)`, `Bregman projection: D(mu||theta) - g(mu)`, `[R0039] primary paper`, outlined box with four bars | `kind=full`, `inspected=True` |
| `demo.mp4` (2 s) | ffprobe metadata; 2 frames extracted with ffmpeg at equal fractions; **only frame 1 (~0.67 s) was viewed** | `kind=partial`, `inspected=True`, no full playback |
| `tone.wav` (1 s) | ffprobe metadata only; `whisper` is not installed | `inspected=False`, transcription unavailable |

The *agent runtime's* provider path for images is blocked (`supports_vision=False` for both
configured providers; `generate_with_image` raises a clear error). Image understanding was
demonstrated only through the session's own image-reading capability, not through a
configured vision API. The 64 media references from the X archive remain uninspected.

## F. Build request

```powershell
py build_orchestrator.py plan citation-validator --request "Build a citation validator ..." --project C:\xapi\sandbox\citation_checker
py build_orchestrator.py check citation-validator
py build_orchestrator.py record citation-validator --decision "..." --files sandbox/citation_checker/citation_checker.py sandbox/citation_checker/test_citation_checker.py
py build_orchestrator.py verify citation-validator
```

- Requirements: 4 (A=3, B=1, C=0); check OK; **verify PASS, 7 tests, rc=0**.
- Held-out eval task E29 wrote `dedupe.py` + `test_dedupe.py` into a temp copy and ran
  unittest: passed.

## G. Idempotent imports

```powershell
py research_kb.py ingest
```

Result: `Ingested 56 normalized records: unchanged=56`. No duplicates.

## H. Simulated failures

| Failure | Behaviour | Test |
|---|---|---|
| HTTP 429 | retried once, then succeeded | `test_retry_on_429_then_success` |
| HTTP 401 | no retry, `ProviderError` | `test_no_retry_on_401` |
| HTTP 500 | retries exhausted after 3 attempts | `test_retries_exhausted_on_500` |
| Transport timeout | retried, recovered | `test_transport_exception_is_retryable` |
| Missing key | raises before any request | `test_missing_key_raises_without_request` |
| Cancellation | stops before the next step | `test_cancellation`, `test_cancellation_stops_loop` |
| Tool failure | recorded, loop continues | `test_tool_failure_reported`, eval E23–E25 |
| Write outside project | refused, no file created | `test_write_file_restricted_to_project` |
| Fetch X host | blocked | `test_fetch_x_host_blocked_even_with_network` |

## Controlled evaluation (29 tasks)

`py eval_agent.py` → **27/29 passed (3/3 held-out)**. Citation validity 22/22 checked,
uncertainty 22/22 checked, tool errors measured. The 2 failures are genuine retrieval
misses, kept rather than hidden:

- **E17** "What does IR = IC sqrt N assume about signals?" did not retrieve R0035: the
  query token `sqrt` does not occur in the text (it writes `√N`), so the precision filter
  dropped the record.
- **E18** "Baum-Welch Viterbi hidden Markov" retrieved R0034 but not R0040 within the
  default 4-record budget.

Provider comparison (SubQ vs Tinsel Alpha) is **blocked**: neither key is set. Usage and
cost data are unavailable because no live request was made.
