# Finalization report

- Generated: 2026-12-05 23:09:03 +05:30
- Duration: 70s
- Exit code: 0
- Live provider status: skipped (not approved)
- Records: 57 preserved (database not modified by this script)
- Keys: never written to disk; process-scoped only

## Configuration
- Python: Python 3.13.14
- Workspace: C:\xapi (required files present)
- Knowledge base records: 57
## Offline test suites
- run_tests.py: PASS (12 suites)
## Golden evaluation
- EVAL: 29/29 passed (3/3 held-out)
## Provider availability
- SUBQ_API_KEY: present in environment
- OPENROUTER_API_KEY: not set
## Live validation
## Request plan (bounded)
```json
{
  "provider": "subq",
  "endpoint": "https://api.subq.ai/v1/chat/completions",
  "model": "subq-savant-1.4",
  "requests": {
    "smoke": 1,
    "tool_loop_max": 4
  },
  "max_tokens_per_request": 512,
  "max_tool_calls": 3,
  "worst_case_output_cost_usd": 0.00128,
  "input_cost_per_mtok": 0.1,
  "output_cost_per_mtok": 0.5,
  "note": "Estimate only; actual reasoning tokens are billed as output."
}
```
- Noninteractive mode: billable requests are never auto-approved; live validation skipped.
- Billable request not approved; no live call was made.
## Final regression
- Final regression: PASS
- EVAL: 15/15 passed

## Remaining external action

- If live validation was not performed: set SUBQ_API_KEY and re-run .\scripts\finalize.ps1 (it will ask for cost approval).
- If media or X-native content is needed: supply the actual files or authorized export; mirrors cannot provide them.
