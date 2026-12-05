# Next round — gap dispositions and user intake manifest

**Updated:** 2026-12-05. This supersedes the Phase 7 list. Machine-readable
dispositions: `data/gap_dispositions.jsonl`. Evidence tiers: A/B/C/D as defined
in `data/inventory.md`. "Located and examined" means a permitted source was
actually fetched/read, not merely inferred.

## 1. Disposition of all 14 original gaps

| # | Question / missing source | Existing evidence | Permitted source examined | User supply | Disposition | New records |
|---:|---|---|---|---|---|---|
| 1 | Exact 12 steps, `2042285940572635265` | R0037 (D teaser) | Rattibha thread + /recent index, 2026-12-05 | **Yes** | **unresolved / inaccessible** | — |
| 2 | Dedicated Kelly thread `2021050990942711849` | R0019, R0035, R0047 | Rattibha 404; K text in R0051 | **Yes** for the dedicated thread | **partially resolved** | R0051 |
| 3 | Hermes weather agent `2046219882547777545` | R0019 only | Rattibha 404; review examined | **Yes** | **unresolved / inaccessible** | — |
| 4 | Arbitrage algorithm thread `2018041418573623617` | R0012, R0019, R0038, R0039 | Rattibha 404; primary papers read | **Yes** | **partially resolved** | — |
| 5 | Proposition 4.1 thread `2019493446889927065` | R0012, R0019, R0039 | Rattibha 404; theorem verified in R0039 | **Yes** | **partially resolved** | — |
| 6 | Neural-network framework `2052043443766194272` | R0034 | Rattibha full text fetched | No | **resolved** | **R0051** |
| 7 | Trillion Dollar Equation `2043705219566162052` | index title only | Rattibha full text fetched | No | **resolved** | **R0052** |
| 8 | Grok research desk `2090443377556996209` | index title only | Rattibha full text fetched | No | **resolved** | **R0053** |
| 9 | GPT-6 Astra `2097303933081489605` | index title only | Rattibha full text fetched | No | **resolved** | **R0054** |
| 10 | Loop/swarm executable code | R0011, R0010 | ThreadNavigator pages read | **Yes** for images/code | **partially resolved** | R0053, R0054 (architecture only) |
| 11 | Graph alpha node/edge definitions | R0006 | ThreadNavigator page read | **Yes** | **unresolved** | — |
| 12 | Sixteen unindexed threads implied by counter 26 | R0036 | Rattibha /recent index fetched | **Yes** | **partially resolved** | R0056 |
| 13 | Jan 2026 / 1–5 Dec 2026 content | none | Both mirror indexes examined | **Yes** if mirrors lack it | **partially resolved** (scope clarified) | R0056 |
| 14 | Author-owned repo / audited track record | R0019, R0013, R0017 | GitHub API + review examined | **Yes** | **unresolved** | — |

Additional recovered source: **R0055** (quant roadmap, documented extract).
DuckDuckGo HTML searches in this round returned a bot challenge (CAPTCHA); no
challenge was bypassed. X was never contacted.

## 2. Ranked user intake manifest

Items are ranked by expected verification value. Import with the idempotent
`research_kb.py import-file` workflow; re-importing identical text/URL reports
`unchanged` or `merged-duplicate`.

| Rank | Need exactly | Known URL / ID | Improves | Import command hint |
|---:|---|---|---|---|
| 1 | Full article body of the "12-step methodology" (steps 1–12, with any equations/examples), not the teaser | `https://en.rattibha.com/thread/2042285940572635265`; X id `2042285940572635265` | TC01–TC08; claim about a canonical quant checklist | `py research_kb.py import-file steps12.md --url <permitted-url> --date 2026-04-10 --type user_import --tier C --completeness full --note "user-supplied full text"` |
| 2 | Dedicated Kelly criterion thread text (formula, examples, caveats) | X id `2021050990942711849` (reference in R0019) | TC08; resolves conflict between `√p` damping and half-Kelly in R0051 | `py research_kb.py import-file kelly.md --url <permitted-url> --date <iso> --type user_import --tier C --completeness full` |
| 3 | Hermes weather-agent thread text, including setup and any wallet-risk warnings | X id `2046219882547777545` | R0019 testimonial claim; live-wallet risk assessment | `py research_kb.py import-file hermes.md --url <permitted-url> --date <iso> --type user_import --tier C` |
| 4 | Arbitrage algorithm thread text and Proposition 4.1 thread text | X ids `2018041418573623617`, `2019493446889927065` | TC01–TC03; attribution of "exact bot algorithm" claim | `py research_kb.py import-file arb_threads/ --type user_import --tier C` |
| 5 | Graph-engineered alpha node/edge definitions, estimation and backtest output; screenshots acceptable if text is transcribed | `https://threadnavigator.com/thread/2080296261576687751/` | TC09 | `py research_kb.py import-file graph_alpha.md --url <permitted-url> --date 2026-07-24 --type user_import --tier C` |
| 6 | Screenshots/OCR of code blocks in loop-engineering and swarm threads | `2069056530960490835`, `2074134246784921977` | TC10, TC14 | `py research_kb.py import-file loop_code/ --type user_import --tier C` |
| 7 | Any 2026-01 or 2026-12-01..05 account text/export | unknown | Coverage timeline; OBS009 | `py research_kb.py import-file jan_dec.md --url <permitted-url> --date <iso> --type user_import --tier C` |
| 8 | Author-owned repository or audited P&L document | none found | Authenticity tier A/B upgrade for code claims | `py research_kb.py import-file repo_export/ --url <permitted-url> --type user_import --tier A` |

## 3. Post-import workflow

```powershell
py research_kb.py ingest
py migrate.py
py audit.py
py make_cards.py
py tests\test_kb.py
py tests\test_retrieval.py
py run_tests.py
```

Never fabricate dates or text for missing items. Do not use X API, X scraping,
login, or CAPTCHA bypass to close these gaps.
