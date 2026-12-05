# Analysis of publicly accessible @RohOnChain material

> **Status:** Analyst summary, not a source record. Every statement below links to
> source record IDs in `data/kb.sqlite3` (`py research_kb.py search "<id or keyword>"`)
> and to the original URLs. Machine-readable version: `data/summaries.jsonl`.
> Nothing here should be read as verified account activity or investment advice.

## 1. Topics

| Topic | What the retrieved sources actually contain | Evidence |
|---|---|---|
| Prediction-market arbitrage math | Marginal polytopes, constraint-based detection, Bregman projection, Frank–Wolfe + IP oracle, VWAP/non-atomic execution | R0012, R0020, R0021, R0017 |
| Regime/signal modeling | 3-state Markov chains, transition matrices, Chapman–Kolmogorov, HMM extension; 11-step alpha combination, Kelly sizing | R0034, R0035, R0013–R0015 |
| Agentic quant infrastructure | Self-improving loops, agent swarms, graph-engineered multi-factor alpha, cloud "bot teams" | R0011, R0010, R0006, R0001, R0002, R0004 |
| Distribution / monetization content | Career-success stories, paid community upsell, 0x9.fun promotion, "review my setup" funnels | R0008, R0009, R0001, R0014, R0019 |

## 2. Timeline (dates as reported by the mirrors)

| Date | Item | Evidence |
|---|---|---|
| 2016-06-09 / 2025-08-05 | Underlying public papers (Kroer et al.; Saguillo et al.) | R0021, R0020 |
| 2026-02-09 | Polymarket math roadmap | R0012 |
| 2026-04-08 | 50 weak signals / 11-step combination engine | R0035 |
| 2026-04-10 | "12-step methodology" teaser only — body unavailable | R0036 |
| 2026-05-13 | Markov chains quant framework | R0034 |
| 2026-06-22 | Loop engineering | R0011 |
| 2026-07-11 | Agent swarm; $850k Anthropic-engineer story | R0010, R0009 |
| 2026-07-15 | $750k Anthropic offer story | R0008 |
| 2026-07-19 | Game theory; third-party critical review dated same day | R0007, R0019 |
| 2026-07-24 | Graph-engineered multi-factor alpha model | R0006 |
| 2026-10-11 | REA / TradingView reverse-engineering narrative | R0005 |
| 2026-10-24 | Kronos candlestick model; hedge-fund data/compute terminal | R0003, R0004 |
| 2026-11-14 | Fable 5.2 strategy validation | R0002 |
| 2026-11-30 | Grok Bot 24/7 trading team | R0001 |

## 3. Technical methods

- **Arbitrage detection without enumeration (R0012).** Valid outcomes are represented as `Z = {z ∈ {0,1}^I : Aᵀz ≥ b}`; the example uses three linear constraints in place of 2¹⁴ = 16,384 Duke/Cornell combinations. The article reports 17,218 conditions, 7,051 single-market opportunities, 1,576 dependent pairs, 13 manually verified exploitable pairs, and $39,688,585 extracted April 2024–April 2025 — figures attributed to arXiv 2508.03474.
- **Bregman projection + Frank–Wolfe (R0012, R0021).** Profit is expressed as `D(μ̂‖θ) − g(μ̂)`; the projection is onto the arbitrage-free polytope M; Barrier Frank–Wolfe contracts M to `M′ = (1−ε)M + εu` because the LMSR gradient explodes near zero. Reported production parameters: α = 0.9, ε₀ = 0.1, tolerance 1e-6, 50–150 iterations, Gurobi 5.5 IP oracle.
- **Execution realism (R0012).** Per-block VWAP (`≈2 s` Polygon blocks), `profit = deviation × min(liquidity across legs)`, 950-block (~1 h) grouping window, $0.05 minimum edge, and explicit failure-mode splits (liquidity 48%, price movement 31%, competition 21% for single-condition opportunities).
- **Markov regimes (R0034, R0013–R0015).** 20-day rolling-return labels (default ±5%), maximum-likelihood 3×3 matrix, `Pⁿ` forecasts, stationary distribution π = πP, walk-forward re-estimation, optional HMM via Baum–Welch/Viterbi; caveats about time homogeneity, Markov property, and ≥20–30 observations per cell.
- **Alpha combination (R0035).** `IR = IC × √N`, 11-step demean/normalize/regress/weight procedure, effective breadth after removing shared variance, empirical Kelly `f_empirical = f_kelly × (1 − CV_edge)`, VPIN/effective-spread microstructure signals.
- **Agent loops (R0011, R0010, R0006).** Described at a conceptual level — loops that prompt, verify, and iterate; agent swarms; graph-engineered factor models. No runnable repository for these was located in the accessible corpus.

## 4. Trading strategies described in the sources

1. Combinatorial/relational arbitrage across logically dependent markets (R0012).
2. Market rebalancing and simple YES+NO sum violations (R0012).
3. Regime-conditioned directional positioning from Markov/HMM state probabilities (R0034).
4. Multi-signal probability aggregation for prediction markets, then edge-vs-price comparison (R0035).
5. Fractional/empirical Kelly sizing with execution-risk adjustment and liquidity caps (R0035, R0012).
6. Cross-venue probability comparison (Polymarket vs Betfair/offshore books) (R0035).
7. Candle-sequence forecasting with Kronos on Binance public OHLCV data (R0003) — **unverified accuracy claims**.

## 5. Tools and repositories

- `jackson-video-resources/markov-hedge-fund-method` — MIT, Claude Code plugin + one-shot prompt + Pine v5 indicator; uses `yfinance`/CSV, `uv`, optional `hmmlearn`; credited to Roan, plugin by Lewis Jackson; 508★/233 forks at retrieval (R0013–R0016).
- `glady-dqi/rohonchain-strategy` — third-party research implementation of R0012; PuLP/CBC, Bregman/FW, VWAP, no live trading by default (R0017, R0018).
- `loadxf/quant/docs/rohonchain-review.md` — independent critical review (R0019).
- QuantGPT (quantgpt.co), QuantPilot (quantpilot.com), 0x9.fun, "Zero One Systems", Kronos/Hugging Face, REA MCP — promotional or third-party tools mentioned in posts; **unverified** (R0004, R0002, R0001, R0014, R0003, R0005).

## 6. Important claims and their status

| Claim | Status in retrieved evidence |
|---|---|
| "$40M extracted; top trader $2,009,631.76" | Sourced to arXiv 2508.03474; historical measurement, not author's P&L (R0020, R0019). |
| "Frank–Wolfe/Bregman is the exact algorithm profitable bots use" | Math is real (R0021) but the review calls the Polymarket link a marketing overstatement; Polymarket is a CLOB (R0019). |
| "50 weak signals → 3.5× better risk-adjusted" | Grinold–Kahn law is real; √N assumes independent signals, which is idealized (R0035, R0019). |
| "Win every single trade / guaranteed profit" | Unsupported; contradicted by execution-risk caveats in R0012 and repo disclaimers in R0013 (see S031). |
| "$100 → $216 in 48h with Hermes weather agent" | Unverified testimonials from a cluster of accounts; live-wallet risk flagged (R0019). |
| "Rewired MIT financial mathematics course for Polymarket" | Real source repackaged as a study guide, not proprietary insight (R0019). |

## 7. Contradictions and cautions

- Account creation: ~September 2025 (R0022, R0019) vs "Joined Nov 2026" (R0026).
- Followers: ~56K (R0019) vs 88K (R0027); posts: ~5K (R0022, R0027) vs 12 threads (R0024) vs 26 threads (R0026).
- One thread dated 2026-02-09 by ThreadNavigator and 2026-03-11 by Rattibha (R0012).
- Marketing superlatives vs the source's own stated limitations (S031).
- The "12-step methodology" has no accessible article body (R0036).
- Identity of Instagram/24vids/TwStalker mirrors is not established; treat as discovery leads only (R0033, R0028, R0027).

## 8. Reproducing any statement

```powershell
py research_kb.py search "Frank-Wolfe" --limit 5
py research_kb.py ask "what does the third-party review say about profit claims?" --limit 5
py research_kb.py search "Kelly" --verification mirror_verbatim --from-date 2026-04-01
```

`ask` prints `[R####]` citations followed by the record's original URL, date, evidence tier, completeness, and verification status. Source records live in `data/extracted/records.json`, `data/extracted/imports.json`, `data/extracted/search_snippets.json`, and `data/extracted/verify_records.json`; this analysis file, `data/summaries.jsonl`, and `cards/` are deliberately separate.

## 9. Second-round technical verification (2026-12-05)

Newly retrieved primary evidence: full arXiv texts R0038/R0039 (LaTeX equations preserved), official hmmlearn docs R0040, and ten public source files R0041–R0050 read **statically** (never executed). Commit metadata is in `data/verify/commit_dates.json`.

| Claim | Verification result |
|---|---|
| Bregman profit identity `D(μ̂‖θ) − g(μ̂)` | Confirmed as Proposition 4.1 in R0039; applies to cost-function market makers, not Polymarket's CLOB (R0038, R0019). |
| `$40M`, `7,051`, `17.2K`, `950 blocks`, `VWAP > 0.02`, `$0.05`, top trader `$2,009,631.76` | Confirmed in R0038 full text. Historical measurement only. |
| FWMM `38%` improvement | Conditional (security prices, budget 10, hourly summaries, ~45 settled games); bundles only 9% median (R0039). |
| FW parameters `α=0.9`, `ε₀=0.1`, `1e-6` | Not located in the retrieved primary paper; unverified. |
| Markov/HMM implementation | Structure matches theory in R0041; article/code state-index conflict preserved as OBS007. Overlapping 20-day labels introduce serial correlation (analyst finding). |
| 11-step alpha combination | `0.05·√50 ≈ 0.354` correct; independence assumption limits the comparison (R0035, R0019). No implementation found. |
| Kelly variants | Standard Kelly valid; `√p` damping and `CV_edge` adjustment are author-defined heuristics; repo R0047 implements only the former. |
| `glady-dqi/rohonchain-strategy` | Scaffold: Bregman helper only, generic FW loop, TODO backtest (R0043, R0044, R0049). |
| Mutual-exclusion helper | Sign defect: `mutual_exclusion` enforces `sum >= 1`, not `sum <= 1` (R0042, R0048). Analyst finding, card TC01. |
| Graph-engineered alpha / agent loops | No equations or runnable code in the accessible corpus; not verifiable (R0006, R0011, R0010, R0001). |
| Audited live results | None found; R0019 explicitly notes the account shows no audited own P&L. |

Ten source-linked technical cards are in `cards/` (`py cards.py list|show|search`). Each card separates "Author-stated claims" from "Analyst-derived verification". Cards: TC01 constraints, TC02 Bregman, TC03 Frank–Wolfe, TC04 VWAP/non-atomic, TC05 Markov, TC06 HMM, TC07 alpha combination, TC08 Kelly, TC09 graph alpha, TC10 agent loops.

## 10. Evidence hierarchy and inventory

All 50 records now carry `evidence_tier`, `authenticity`, `completeness`, `date_certainty` and `evidence_notes` (migration documented in `data/migrations/2026-12-05_evidence_hierarchy.md`): A=4, B=18, C=18, D=16 after Phase 8. Tier B means a full third-party mirror attributed to the author — **not** authenticated original X content. A=primary technical evidence (papers), C=independent documentation/analysis/code, D=snippets/teasers/partial metadata.

`data/inventory.md` reports exact counts (56 unique records, 21 unique X status URLs recorded as metadata, 23 full texts, 12 snippets, 2 papers in abstract + 2 in full form, 3 repositories, 10 code files) and reconciles coverage as 2016-06-09..2026-11-30 for all dated records versus 2026-02-09..2026-11-30 for account-attributed content. Jan 2026 is historical with no records; Dec 2026 is only observed through 2026-12-05. Conflicting creation dates, follower/post/thread counts, thread date, Markov indexing, Rattibha thread count and December scope are preserved as nine observations in `data/observations.jsonl`; none was resolved by choosing an unsupported value.

## 11. Phase 8 — recovered sources and revised conclusions

Six new records were recovered from permitted mirrors on 2026-12-05:

| ID | Source | Date (mirror) | What changed |
|---|---|---|---|
| R0051 | Neural-network signal framework | 2026-05-11 | Gap 6 resolved. Conditional-expectation identity, non-stationarity argument, stationary feature list, LSTM gates, sequential validation, and **half-Kelly + 2% cap** in the author's own words. |
| R0052 | Trillion Dollar Equation | 2026-07-22 | Gap 7 resolved. Identified as Black-Scholes-Merton; full formula, Greeks, IV-vs-RV rule, LTCM warning and explicit model limits. |
| R0053 | Grok Bot research desk | 2026-08-21 | Gap 8 resolved. Six-bot architecture, maker/checker split, checkable stop conditions, explicit "research layer, not a trading system" scope. |
| R0054 | GPT-6 Astra strategy discovery | 2026-09-08 | Gap 9 resolved. Four mispricing families, two-layer scanner/reasoner stack, 8-bot architecture, honest scope exclusions. |
| R0055 | Quant roadmap (documented extract) | 2026-05-26 | Additional source: five-layer mathematical curriculum and tool stack. |
| R0056 | Rattibha /recent index | undated | Counter says 26 threads but only 10 IDs exposed; gap 12 partially resolved. |

Failed permitted retrievals: Rattibha HTTP 404 for the Kelly, Hermes, arbitrage-algorithm and Proposition 4.1 threads; DuckDuckGo CAPTCHA challenge (not bypassed).

**Revised technical conclusions:**

- Kelly: the corpus now contains three incompatible variants — `√p` damping (R0012/R0047), `CV_edge` adjustment (R0035), and half-Kelly with a 2% cap (R0051). No single "author's Kelly rule" can be asserted; the dedicated thread remains unavailable.
- Agentic systems: R0053/R0054 add architecture detail but also explicit scope limits (research layer only; no HFT colocation, licensed feeds or execution). This weakens broader autonomous-trading readings and supplies no performance evidence.
- Mutual exclusion: **confirmed semantic error** in R0042/R0048, validated against R0012 post 49 and R0039, documented at `data/verification/mutual_exclusion.md`. Scope is strictly the third-party scaffold.
- Repository completeness: the GitHub tree in `data/verify/repo_trees.json` lacks `ip_oracle.py` and `barrier_fw.py` that R0017's README describes.

Per-gap dispositions are in `data/gap_dispositions.jsonl`; the ranked intake manifest is `data/next_round.md`. Four new cards (TC11–TC14) cover neural networks, Black-Scholes, continuous strategy discovery and the six-bot desk; TC01 was updated with the validated finding.
