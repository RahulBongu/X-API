# Finalization report

- Generated: 2026-12-05 23:30:04 +05:30
- Duration: 71s
- Exit code: 3
- Live provider status: unavailable (no key) (nvidia)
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
## Provider availability (nvidia)
- NVIDIA_API_KEY: not set
- OPENROUTER_API_KEY: not set
- NVIDIA model: meta/llama-3.3-70b-instruct
## Live validation
- PROVIDER UNAVAILABLE: NVIDIA_API_KEY is not set. Offline checks are complete.
- Set it in your environment and re-run, or run interactively to enter it securely.
- Use -SkipLive for an offline-only run (exit 0).
## Final regression
- Final regression: PASS
- EVAL: 15/15 passed

## Remaining external action

- If live validation was not performed: provide the NVIDIA_API_KEY credential and re-run .\scripts\finalize.ps1 -Provider nvidia (it will ask for cost approval).
- If media or X-native content is needed: supply the actual files or authorized export; mirrors cannot provide them.
