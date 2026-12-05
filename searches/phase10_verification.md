# Phase 10 verification record

Run 2026-12-05 in `C:\xapi`. No X host was contacted. No live model request was made
because no API key is set in this environment.

## 1. Audit of the actual state

- Provider adapters: `model_layer.py` (SubQ + OpenRouter + mock). `SUBQ_API_KEY` and
  `OPENROUTER_API_KEY` are **not set**; the `openai` SDK is not installed (stdlib HTTP).
- Tool registry: `kb_search`, `kb_get_record`, `kb_coverage`, `kb_conflicts`, `kb_card`,
  `kb_media`, `file_read`, `fetch_page`, `write_file`, `run_tests`.
- Evaluation before this phase: 27/29 (E17, E18 failing).
- Archive: 56 records before this phase; all prior tests passing.

## 2. E17 and E18: root cause and fix

**E17** ("What does IR = IC sqrt N assume about signals?"). R0035 was dropped before
ranking: the OR fallback filter counted terms only when `len(term) > 2` (so `IR`/`IC`
did not count) and `sqrt` never matches the article's `√N` notation. Only `signals`
counted, so the record failed the two-term threshold.
Fix: math-notation normalization for relevance scoring only (`√→sqrt`, `×→x`, `−→-`),
two-character terms now count, and candidates are ranked by distinct-term coverage over
a wider pool before the requested limit is applied. Stored records are unchanged.

**E18** ("Baum-Welch Viterbi hidden Markov"). The strict AND query matched 3 records, so
the OR pool containing R0040 was never fetched.
Fix: when strict matches do not fill the requested context, OR candidates are added
(deduplicated) and ranked by coverage. The requested limit is unchanged.

**Results:** `py eval_agent.py` → **29/29 passed (3/3 held-out)**. Regression tests added
in `tests/test_agent.py`: `test_math_notation_normalization`,
`test_strict_matches_fill_with_ranked_or_candidates`,
`test_incidental_single_term_match_is_rejected`. No assertion was weakened or removed;
the two failing cases remain in the task set.

## 3. Provider smoke test (SubQ)

Official documentation was read on 2026-12-05 (see R0057 for the documented extract):
subq.ai homepage, docs.subq.ai index, the Chat Completions reference and the function
calling page. Verified: base URL `https://api.subq.ai/v1`, `POST /v1/chat/completions`,
model `subq-savant-1.4`, `Authorization: Bearer`, tool-call shapes, image parts as
base64 data URIs, usage fields and error codes.

Adapter corrections made from the documentation:
- `temperature` is fixed at 1 on SubQ and other values return 400 → now omitted unless
  explicitly requested.
- `max_tokens` should be omitted or >16,000 → now optional (per-call override supported).
- Chat Completions accepts base64 image parts → SubQ is declared vision-capable (the
  OpenRouter/Tinsel config stays conservative until documented).
- Usage now records cached and reasoning tokens; cost is computed from the documented
  rates ($0.10/M input, $0.50/M output, $0.01/M cached).

**Live request: BLOCKED.** `SUBQ_API_KEY` is not set. No request was attempted and no
result is claimed. Local setup:

```powershell
$env:SUBQ_API_KEY = "<your key>"
py agent.py providers
py agent.py loop "How is Proposition 4.1 stated?" --model subq --max-steps 4
```

## 4. Complete tool-calling loop

- Offline planner (same loop, deterministic client): question → `kb_search` → real DB
  records → answer with `[R####]` IDs, URLs, dates and evidence labels → independent
  citation check (`citation_check.valid: true`).
- Absent question: `NO EVIDENCE` guard fires with zero tool calls ("December 2026").
- 12-step teaser question: `INSUFFICIENT EVIDENCE`.
- Mock-model tool loop tests: tool output enters the next model step; unknown citations
  are flagged; tool failures are recorded and the loop continues.
- **A live model's own tool-call decision is unverified** until a key is configured.

## 5. Provider separation

`OPENROUTER_API_KEY` is not set. No material was sent to either provider. The
SubQ-vs-Tinsel comparison is **blocked**, not performed. Nothing was automatically sent
to both.

## 6. Media

| Asset | Actual work | Result |
|---|---|---|
| `sandbox/media_demo/chart.png` | Image bytes viewed with the session image tool; text extracted (`IR = IC x sqrt(N)`, Bregman formula, `[R0039]`, four-bar chart) | Full inspection recorded (M0001) |
| `sandbox/media_demo/demo.mp4` (2 s) | ffprobe metadata; 2 frames extracted with ffmpeg; **both frames viewed** | Partial inspection (M0002), no full playback |
| `sandbox/media_demo/tone.wav` | ffprobe metadata only; no transcription tool | Not inspected (M0003) |

Provider-based image analysis was **not exercised** (no API key). The 64 media references
from the X archive remain uninspected.

## 7. End-to-end acceptance

| Item | Actual result |
|---|---|
| Live model request | Blocked (missing key), reported with exit code 2 |
| Real database retrieval + answer | Passed (offline loop, R0042/R0039 citations) |
| Citation validation | Passed (independent validator, all cited IDs exist with URLs) |
| Absent-evidence question | Passed (`NO EVIDENCE`, `INSUFFICIENT EVIDENCE`) |
| Small build in sandbox | `citation-validator`: 4 requirements (A=3, B=1, C=0), check OK |
| Test execution for build | `VERIFY citation-validator: PASS (7 tests, rc=0)` |
| Duplicate-safe repeat research | `Ingested 57 normalized records: unchanged=57` |
| Missing credentials / provider failure / tool error handling | Tested: `PROVIDER UNAVAILABLE` exit 2; retry/401/500/timeout/cancel tests; tool-error tests |

## 8. Final results

- **Offline tests:** 12 suites, 104 tests passing (7+15+8+6+5+12+5+6+5+17+16+2). One
  intentional failing fixture inside `test_build` verifies failure handling.
- **Evaluation:** 29/29 (3/3 held-out), 22/22 citation checks, 22/22 uncertainty checks.
- **Live provider:** none validated. No token usage or cost data exists.
- **Tool calls:** executed offline and in mocks; no model-generated tool call observed live.
- **Image/video:** image fully inspected via the session tool; video partially (2 frames);
  audio not inspected; provider vision path unexercised.
- **Remaining failures:** none in the offline evaluation; live integration remains unproven.
- **Missing credentials/capabilities:** `SUBQ_API_KEY`, `OPENROUTER_API_KEY`, audio
  transcription, provider vision confirmation, X-native history.
