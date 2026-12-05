# Search-system test results

Generated: 2026-12-05T18:00:26+00:00

Questions: 22. Each block shows the exact command and the unmodified output of
`research_kb.py ask`, including its `[R####]` citations and the source URL/date/verification
printed at the end of every answer. These are extractive answers from retrieved records,
not independent fact-checks.

## Q1. What does the Polymarket math roadmap say about Bregman projection and why is it used?

```powershell
py research_kb.py ask "What does the Polymarket math roadmap say about Bregman projection and why is it used?" --limit 4 --per-record 2
```

```text
QUESTION: What does the Polymarket math roadmap say about Bregman projection and why is it used?
EVIDENCE-BASED ANSWER (extractive from 4 retrieved records; not an independent fact-check):

- The mismatch:** Polymarket runs a **central limit order book**, not a cost-function market maker. The empirical paper that actually measured Polymarket arbitrage (arXiv 2508.03474) used simple heuristics — *not* Frank-Wolfe/Bregman. So "this is the exact algorithm the profitable bots use" overstates the connection between the cited theory and Polymarket practice. The math is real; the implied causal link to gabagool22's P&L is marketing.  [R0019]
- 2. "Proposition 4.1 guarantees profit = D(μ̂||θ) − g(μ̂); Frank-Wolfe + Bregman projection" — **REAL MATH, MISAPPLIED**  [R0019]
- [post 0] I'm going to break down the essential math you need for trading on Polymarket. I'll also share the exact roadmap and resources that helped me personally.  [R0012]
- [post 2] A recent research paper just exposed the reality. Sophisticated traders extracted $40 million in guaranteed arbitrage profits from Polymarket in one year. The top trader alone made $2,009,631.76. These aren't lucky gamblers. They're running Bregman projections, Frank-Wolfe algorithms, and solving optimization problems that would make most computer science PhDs uncomfortable.  [R0012]
- [1606.02825] Arbitrage-Free Combinatorial Market Making via Integer Programming Arbitrage-Free Combinatorial Market Making via Integer Programming DOI: 2940716.2940767 CHRISTIAN KROER Affiliation: Carnegie Mellon University MIROSLAV DUDÍK Affiliation: Microsoft Research SÉBASTIEN LAHAIE Affiliation: Microsoft Research SIVARAMAN BALAKRISHNAN Affiliation: Carnegie Mellon University Abstract We present a new combinatorial market maker that operates arbitrage-free combinatorial prediction markets specified by integer programs. Although the problem of arbitrage-free pricing, while maintaining a bound on the subsidy provided by the market maker, is #P-hard in the worst case, we posit that the typi  [R0039]
- Architecture ``` rohonchain-strategy/ ├─ README.md ├─ pyproject.toml ├─ src/ │ ├─ data/ │ │ ├─ polygon_events.py │ │ └─ polymarket_clob.py │ ├─ arbitrage/ │ │ ├─ constraints.py │ │ ├─ ip_oracle.py │ │ └─ detect.py │ ├─ projection/ │ │ ├─ bregman.py │ │ ├─ frank_wolfe.py │ │ └─ barrier_fw.py │ ├─ execution/ │ │ ├─ vwap.py │ │ ├─ non_atomic.py │ │ └─ sizing.py │ └─ pipeline/ │ ├─ realtime.py │ └─ backtest.py ├─ notebooks/ │ └─ demo.ipynb └─ tests/ └─ test_constraints.py ```  [R0017]
- This repo implements a **research-grade** framework described in the provided thread: - Arbitrage detection via **linear constraints / integer programming** - Arbitrage removal via **Bregman projection** (LMSR / KL divergence) - **Frank–Wolfe** with an **integer-programming oracle** - Execution modeling with **VWAP**, liquidity constraints, and non‑atomic risk  [R0017]

SOURCES (original URLs and provenance):
  [R0019] Review: @RohOnChain — Is the Material Real and Actionable?
      date=unknown (unknown)  evidence=C/full_text_of_file  verification=public_document
      https://raw.githubusercontent.com/loadxf/quant/main/docs/rohonchain-review.md
  [R0012] The Math Needed for Trading on Polymarket (Complete Roadmap)
      date=2026-02-09 (day_conflict)  evidence=B/full  verification=mirror_verbatim
      https://threadnavigator.com/thread/2017314080395296995
      original post (metadata only, not fetched): https://x.com/RohOnChain/status/2017314080395296995
  [R0039] 1606.02825
      date=unknown (publication_day)  evidence=A/full  verification=primary_source_full
      https://ar5iv.labs.arxiv.org/html/1606.02825
  [R0017] RohOnChain Strategy Implementation (Polymarket Arbitrage Framework)
      date=unknown (unknown)  evidence=C/full_text_of_file  verification=public_document
      https://raw.githubusercontent.com/glady-dqi/rohonchain-strategy/main/README.md
```

## Q2. How does the Markov chains framework label market regimes and compute transition probabilities?

```powershell
py research_kb.py ask "How does the Markov chains framework label market regimes and compute transition probabilities?" --limit 4 --per-record 2
```

```text
QUESTION: How does the Markov chains framework label market regimes and compute transition probabilities?
EVIDENCE-BASED ANSWER (extractive from 4 retrieved records; not an independent fact-check):

- How To Use Markov Chains To Win Every Single Trade (Quant Framework) I am going to break down how hedge funds use Markov Chains to find high probability winning trades consistently & share the exact framework you can start building today. Let's get straight to it. > Bookmark This - I'm Roan, a backend developer working on system design, HFT-style execution, and quantitative trading systems. My work focuses on how prediction markets actually behave under load. For any suggestions, thoughtful collaborations, partnerships DMs are open. Most traders look at a chart and see price. Quants look at the same chart and see something completely different. They see a sequence of states. Bull. Bear. Side  [R0034]
- means = np.array([model.means_[k][0] for k in range(model.n_components)]) order = np.argsort(means) # ascending mean return rank_names = ["Bear", "Sideways", "Bull"] regimes = [] for rank, k in enumerate(order): regimes.append( { "label": rank_names[rank], "latent_state": int(k), "mean_daily_return": float(means[k]), } ) return { "available": True, "regimes": regimes, "caveat": ( "HMM states are labelled by ascending mean return, so a positive " "'Bear' mean just means the worst latent state was still net-" "positive over this window. Baum-Welch finds local maxima; for " "production fit several random_state values." ), }  [R0041]
- See SKILL.md for the full field-by-field JSON contract. """ close = close.dropna() labels = label_regimes(close, window=window, threshold=threshold) if len(labels) < 2: raise RuntimeError( "Not enough data to label regimes — need more rows than the " f"rolling window ({window}). Got {len(close)} price rows." )  [R0041]
- ```markdown --- name: markov-hedge-fund-method description: Observable Markov regime model for any ticker. Builds the transition matrix from a 20-day rolling-return regime label (Bull / Bear / Sideways), forecasts n-step ahead via matrix power, solves the stationary distribution, and runs a walk-forward backtest reporting Sharpe and max drawdown. Optional Hidden Markov Model upgrade via hmmlearn. ---  [R0014]
- def build_transition_matrix(labels: pd.Series) -> np.ndarray: """MLE estimate of the 3x3 transition matrix from a sequence of labels.""" n = 3 counts = np.zeros((n, n), dtype=float) arr = labels.to_numpy() for i in range(len(arr) - 1): counts[arr[i], arr[i + 1]] += 1 row_sums = counts.sum(axis=1, keepdims=True) row_sums[row_sums == 0] = 1.0 # avoid divide-by-zero on empty rows return counts / row_sums  [R0014]
- name: regime description: >- Detect the market regime (Bull / Bear / Sideways) for ANY asset and turn it into a tradeable signal or a risk filter. Use this whenever the user wants regime detection, a regime-aware confirmation on an existing strategy, a regime risk gate, regime-based position sizing, a Markov transition matrix, n-step regime forecasting, a stationary regime mix, or a no-lookahead walk-forward regime backtest — on a ticker (via yfinance) or on the user's own CSV price series. Composes into any existing trading agent or strategy without rewriting it. Framework by Roan (@RohOnChain). ---  [R0015]
- | Field | Type | Meaning | |---|---|---| | `source` | str | the ticker or CSV path analysed | | `rows` | int | number of price rows used | | `date_start`, `date_end` | str | ISO dates of the window | | `params` | obj | `window`, `threshold`, `min_train` actually used | | `states` | list | `["Bear","Sideways","Bull"]` — fixed index order 0,1,2 | | `current_regime` | str | the regime as of the last bar | | `next_state_probabilities` | obj | `bear`/`sideways`/`bull` — P(next \| current) | | `signal` | float | **bull_prob − bear_prob** in [-1, 1]. >0 long bias, <0 short bias, magnitude = conviction | | `transition_matrix` | 3×3 list | row = from-state, col = to-state, rows sum to 1 | | `persiste  [R0015]

SOURCES (original URLs and provenance):
  [R0034] How To Use Markov Chains To Win Every Single Trade (Quant Framework)
      date=2026-05-13 (mirror_day)  evidence=B/full  verification=mirror_verbatim
      https://en.rattibha.com/thread/2054217651015340148
      original post (metadata only, not fetched): https://x.com/RohOnChain/status/2054217651015340148
  [R0041] markov_regime.py
      date=unknown (commit_unknown)  evidence=C/full_file  verification=static_code_review
      https://raw.githubusercontent.com/jackson-video-resources/markov-hedge-fund-method/main/scripts/markov_regime.py
  [R0014] Install the Markov Hedge Fund Method quant skill into Claude Code
      date=unknown (unknown)  evidence=C/full_text_of_file  verification=public_document
      https://raw.githubusercontent.com/jackson-video-resources/markov-hedge-fund-method/main/markov-hedge-fund-method.md
  [R0015] Regime — Markov regime detection for any asset
      date=unknown (unknown)  evidence=C/full_text_of_file  verification=public_document
      https://raw.githubusercontent.com/jackson-video-resources/markov-hedge-fund-method/main/skills/regime/SKILL.md
```

## Q3. What is the 11-step alpha combination procedure and why does it claim 50 weak signals beat one strong signal?

```powershell
py research_kb.py ask "What is the 11-step alpha combination procedure and why does it claim 50 weak signals beat one strong signal?" --limit 4 --per-record 2
```

```text
QUESTION: What is the 11-step alpha combination procedure and why does it claim 50 weak signals beat one strong signal?
EVIDENCE-BASED ANSWER (extractive from 4 retrieved records; not an independent fact-check):

- The Math Behind Combining 50 Weak Signals Into One Winning Trade I am going to break down the math that hedge funds use to turn 50 weak signals into a single high-conviction trade. I will also share the complete 11-step procedure and how you can build this system yourself. Let's get straight to it. > Bookmark This - I'm Roan, a backend developer working on system design, HFT-style execution, and quantitative trading systems. My work focuses on how prediction markets actually behave under load. For any suggestions, thoughtful collaborations, partnerships DMs are open. The most valuable thing I ever heard at our fund did not come from a model, a backtest or a research paper. It came from our H  [R0035]
- [post 76] # alpha_research_skill.md ## Goal Generate signals using linear regression on the last 30 days of price and volume data. ## Rules - Sharpe ratio must be above 1.5 in 3 of the last 5 backtests - Position size limited to 2 percent of capital per signal - Skip signals on FOMC announcement days - Skip signals 48 hours before earnings releases ## Lessons learned - 2026-02-14: Lost 4.2 percent during earnings week. New rule: skip any signal 48 hours before earnings. - 2026-03-08: Sector exposure breach caused 6 percent drawdown. New rule: cap sector exposure at 30 percent. - 2026-04-22: Momentum signal blew up on FOMC day. New rule: kill all momentum signals on FOMC days.  [R0011]
- [post 95] Data flows in. Signals get generated. Signals get verified. Verified signals get executed. Risk gets monitored. Lessons get written back to memory.  [R0011]
- [post 104] export default async function alphaSwarm(slate) { while (true) { // Stage 1: read papers, extract hypotheses const hypotheses = await slate.agent('idea-generator', { model: 'sonnet', task: 'Read arXiv q-fin and SSRN from the last 24 hours. Extract 10 alpha hypotheses with claimed direction, required data, and paper reference.', state: slate.state.get('tested-hypotheses') }); // Stage 2: feature engineering, in parallel per hypothesis const features = await Promise.all( hypotheses.map(h => slate.agent('feature-engineer', { model: 'sonnet', task: `Build the feature vector for: ${h.claim}. Standardize cross-section. Handle look-ahead.`, data: slate.tools.priceData() })) ); // Stage 3  [R0010]
- [post 79] Only signals where the residual alpha survives factor decomposition are genuine new alpha. Everything else is repackaged momentum or repackaged value with extra steps.  [R0010]
- [@RohOnChain profile](https://x.com/RohOnChain) · [Polymarket math roadmap thread](https://x.com/RohOnChain/status/2017314080395296995) · [arbitrage algorithm thread](https://x.com/RohOnChain/status/2018041418573623617) · [Prop 4.1 thread](https://x.com/RohOnChain/status/2019493446889927065) · [Kelly thread](https://x.com/RohOnChain/status/2021050990942711849) · [Hermes weather-agent thread](https://x.com/RohOnChain/status/2046219882547777545) - [Saguillo et al., *Unravelling the Probabilistic Forest: Arbitrage in Prediction Markets*, arXiv 2508.03474](https://arxiv.org/abs/2508.03474) - [Kroer et al., *Arbitrage-Free Combinatorial Market Making via Integer Programming*, EC 2016, arXiv 1606.  [R0019]
- 1. **Use it as a reading list, not a strategy.** The two papers worth reading directly: [arXiv 2508.03474](https://arxiv.org/abs/2508.03474) (what actually happened on Polymarket) and [arXiv 1606.02825](https://arxiv.org/abs/1606.02825) (the market-making theory). Skip the threads; read the sources. 2. **Discount all profitability claims to zero** until independently verified. Treat testimonial accounts as marketing. 3. **Do not fund an autonomous trading wallet** based on a viral prompt. If experimenting with the Hermes/weather-bot stack, paper-trade or use throwaway amounts you fully expect to lose. 4. **If pursuing prediction-market quant work seriously**, the durable takeaways are: compl  [R0019]

SOURCES (original URLs and provenance):
  [R0035] The Math Behind Combining 50 Weak Signals Into One Winning Trade
      date=2026-04-08 (mirror_day)  evidence=B/full  verification=mirror_verbatim
      https://en.rattibha.com/thread/2041180375838498950
      original post (metadata only, not fetched): https://x.com/RohOnChain/status/2041180375838498950
  [R0011] How To Use Loop Engineering To Build A Self-Improving Quant Trading System
      date=2026-06-22 (mirror_day)  evidence=B/full  verification=mirror_verbatim
      https://threadnavigator.com/thread/2069056530960490835
      original post (metadata only, not fetched): https://x.com/RohOnChain/status/2069056530960490835
  [R0010] How to Build a Swarm of AI Agents That Hunts Alpha 24/7
      date=2026-07-11 (mirror_day)  evidence=B/full  verification=mirror_verbatim
      https://threadnavigator.com/thread/2074134246784921977
      original post (metadata only, not fetched): https://x.com/RohOnChain/status/2074134246784921977
  [R0019] Review: @RohOnChain — Is the Material Real and Actionable?
      date=unknown (unknown)  evidence=C/full_text_of_file  verification=public_document
      https://raw.githubusercontent.com/loadxf/quant/main/docs/rohonchain-review.md
```

## Q4. What critical assessment does the 2026-07-19 third-party review give of the profit claims?

```powershell
py research_kb.py ask "What critical assessment does the 2026-07-19 third-party review give of the profit claims?" --limit 4 --per-record 2
```

```text
QUESTION: What critical assessment does the 2026-07-19 third-party review give of the profit claims?
EVIDENCE-BASED ANSWER (extractive from 4 retrieved records; not an independent fact-check):

- | Question | Answer | |---|---| | Is the math real? | **Yes.** Nearly all of it is repackaged from genuine academic papers and standard institutional quant theory. | | Is the code safe/legit? | **Yes (what was inspected).** The companion GitHub repo is MIT-licensed, honest, no credential harvesting, no wallet drainers. One soft paid-community upsell. | | Are the profit claims credible? | **No.** "Guaranteed profit," "win every single trade," and the $100→$216 testimonials are unverified hype from a cross-promoting account cluster. No audited track record. | | Is it actionable for profit today? | **Largely no.** The documented edges (Polymarket arbitrage, weather markets) were captured by sop  [R0019]
- Traces to a genuine peer-reviewed study: Saguillo, Ghafouri, Kiffer, Suarez-Tangil, *[Unravelling the Probabilistic Forest: Arbitrage in Prediction Markets](https://arxiv.org/abs/2508.03474)* (AFT 2025). The paper measured ~$40M of realized arbitrage profit on Polymarket (Apr 2024–Apr 2025) across market-rebalancing and combinatorial arbitrage. The frequently-cited trader "gabagool22" is a real, publicly discussed Polymarket arbitrageur.  [R0019]
- Review: @RohOnChain — Is the Material Real and Actionable? Date: 2026-07-19 Subject: Twitter/X account @RohOnChain ("Roan") — threads, articles, PDFs/docs, and companion code on quantitative trading for Polymarket / prediction markets / crypto.  [R0031]
- [COLLECTION NOTE: Preserved from the Rattibha profile page via web fetch on 2026-12-05. Direct scripted HTTP was blocked by Cloudflare. Only the profile header/counters visible in the fetched page are recorded here. The "Joined Nov 2026" and zero counters are the mirror's own claims and conflict with other sources; they are preserved as observations, not resolved.]  [R0036]
- How to Use GPT-6 Astra to Find Profitable Trading Strategies 24/7 I will break down exactly how to build an AI agent like hedge funds that finds profitable trading strategies from the markets 24/7 with GPT-6 Astra. Let's get straight to it. > Bookmark This - I'm Roan, a backend developer working on system design, HFT-style execution and quantitative trading systems. My work focuses on how prediction markets actually behave under load. For any suggestions, partnerships DMs are open. One thing I am starting from today. If you are building your own quantitative trading system, DM me your current setup or reply under this article. Only the first 10 setups. I will personally walk through each one  [R0054]

SOURCES (original URLs and provenance):
  [R0019] Review: @RohOnChain — Is the Material Real and Actionable?
      date=unknown (unknown)  evidence=C/full_text_of_file  verification=public_document
      https://raw.githubusercontent.com/loadxf/quant/main/docs/rohonchain-review.md
  [R0031] quant/docs/rohonchain-review.md at main · loadxf/quant — search result
      date=unknown (unknown)  evidence=D/snippet  verification=search_snippet_unverified
      https://github.com/loadxf/quant/blob/main/docs/rohonchain-review.md
  [R0036] Rattibha profile header for @RohOnChain (partial metadata)
      date=unknown (mirror_day)  evidence=D/profile_header_only  verification=mirror_verbatim_partial
      https://en.rattibha.com/RohOnChain#profile-header-2026-12-05
      original post (metadata only, not fetched): https://x.com/RohOnChain
  [R0054] How to Use GPT-6 Astra to Find Profitable Trading Strategies 24/7
      date=2026-09-08 (mirror_day)  evidence=B/full_prose_images_missing  verification=mirror_verbatim
      https://en.rattibha.com/thread/2097303933081489605
      original post (metadata only, not fetched): https://x.com/RohOnChain/status/2097303933081489605
```

## Q5. Which GitHub repositories implement or discuss this material, and who is credited?

```powershell
py research_kb.py ask "Which GitHub repositories implement or discuss this material, and who is credited?" --limit 4 --per-record 2
```

```text
QUESTION: Which GitHub repositories implement or discuss this material, and who is credited?
EVIDENCE-BASED ANSWER (extractive from 4 retrieved records; not an independent fact-check):

- Handle: `@RohOnChain`, display name "Roan." Account created ~September 2025, ~56K followers as of mid-2026. - Self-described backend developer "building life around quant systems in prediction markets and crypto on-chain." - Output: viral-format threads + long-form X articles on Polymarket math, arbitrage bots, Kelly sizing, Markov regime models, and AI trading agents. - Distribution partners: the "Lewis Jackson" YouTube channel and its GitHub org [`jackson-video-resources`](https://github.com/jackson-video-resources), which packages Roan's frameworks as Claude Code skills / TradingView indicators.  [R0019]
- [@RohOnChain profile](https://x.com/RohOnChain) · [Polymarket math roadmap thread](https://x.com/RohOnChain/status/2017314080395296995) · [arbitrage algorithm thread](https://x.com/RohOnChain/status/2018041418573623617) · [Prop 4.1 thread](https://x.com/RohOnChain/status/2019493446889927065) · [Kelly thread](https://x.com/RohOnChain/status/2021050990942711849) · [Hermes weather-agent thread](https://x.com/RohOnChain/status/2046219882547777545) - [Saguillo et al., *Unravelling the Probabilistic Forest: Arbitrage in Prediction Markets*, arXiv 2508.03474](https://arxiv.org/abs/2508.03474) - [Kroer et al., *Arbitrage-Free Combinatorial Market Making via Integer Programming*, EC 2016, arXiv 1606.  [R0019]
- We present a new combinatorial market maker that operates arbitrage-free combinatorial prediction markets specified by integer programs. Although the problem of arbitrage-free pricing, while maintaining a bound on the subsidy provided by the market maker, is #P-hard in the worst case, we posit that the typical case might be amenable to modern integer programming (IP) solvers. At the crux of our method is the Frank-Wolfe (conditional gradient) algorithm which is used to implement a Bregman projection aligned with the market maker's cost function, using an IP solver as an oracle. We demonstrate the tractability and improved accuracy of our approach on real-world prediction market data from com  [R0021]
- How to Use Neural Networks to Win Every Trade Before It Even Starts I am going to break down how hedge funds use neural networks to extract edge before the trade even happens & share the exact implementation framework you can build today. Let's get straight to it. > Bookmark This - I'm Roan, a backend developer working on system design, HFT-style execution, and quantitative trading systems. My work focuses on how prediction markets actually behave under load. For any suggestions, thoughtful collaborations, partnerships DMs are open. The way most traders lose money has nothing to do with their market thesis. They are right about direction more often than they think. The problem is they are op  [R0051]
- Review: @RohOnChain — Is the Material Real and Actionable? Date: 2026-07-19 Subject: Twitter/X account @RohOnChain ("Roan") — threads, articles, PDFs/docs, and companion code on quantitative trading for Polymarket / prediction markets / crypto.  [R0031]

SOURCES (original URLs and provenance):
  [R0019] Review: @RohOnChain — Is the Material Real and Actionable?
      date=unknown (unknown)  evidence=C/full_text_of_file  verification=public_document
      https://raw.githubusercontent.com/loadxf/quant/main/docs/rohonchain-review.md
  [R0021] Arbitrage-Free Combinatorial Market Making via Integer Programming
      date=2016-06-09 (publication_day)  evidence=A/abstract  verification=primary_source
      https://arxiv.org/abs/1606.02825
  [R0051] How to Use Neural Networks to Win Every Trade Before It Even Starts
      date=2026-05-11 (mirror_day)  evidence=B/full_prose_images_missing  verification=mirror_verbatim
      https://en.rattibha.com/thread/2052043443766194272
      original post (metadata only, not fetched): https://x.com/RohOnChain/status/2052043443766194272
  [R0031] quant/docs/rohonchain-review.md at main · loadxf/quant — search result
      date=unknown (unknown)  evidence=D/snippet  verification=search_snippet_unverified
      https://github.com/loadxf/quant/blob/main/docs/rohonchain-review.md
```

## Q6. What does the corpus say about Kelly criterion and position sizing?

```powershell
py research_kb.py ask "What does the corpus say about Kelly criterion and position sizing?" --limit 4 --per-record 2
```

```text
QUESTION: What does the corpus say about Kelly criterion and position sizing?
EVIDENCE-BASED ANSWER (extractive from 4 retrieved records; not an independent fact-check):

- Kelly is standard. Full-Kelly sizing as presented is far more aggressive than any practitioner would run (fractional Kelly is the norm), and the threads gloss over edge-estimation error — the dominant risk in practice.  [R0019]
- Handle: `@RohOnChain`, display name "Roan." Account created ~September 2025, ~56K followers as of mid-2026. - Self-described backend developer "building life around quant systems in prediction markets and crypto on-chain." - Output: viral-format threads + long-form X articles on Polymarket math, arbitrage bots, Kelly sizing, Markov regime models, and AI trading agents. - Distribution partners: the "Lewis Jackson" YouTube channel and its GitHub org [`jackson-video-resources`](https://github.com/jackson-video-resources), which packages Roan's frameworks as Claude Code skills / TradingView indicators.  [R0019]
- The Math Behind Combining 50 Weak Signals Into One Winning Trade I am going to break down the math that hedge funds use to turn 50 weak signals into a single high-conviction trade. I will also share the complete 11-step procedure and how you can build this system yourself. Let's get straight to it. > Bookmark This - I'm Roan, a backend developer working on system design, HFT-style execution, and quantitative trading systems. My work focuses on how prediction markets actually behave under load. For any suggestions, thoughtful collaborations, partnerships DMs are open. The most valuable thing I ever heard at our fund did not come from a model, a backtest or a research paper. It came from our H  [R0035]
- """Sizing rule (modified Kelly placeholder).""" import math  [R0047]
- def modified_kelly(b, p): q = 1 - p if b <= 0: return 0 return max(0.0, (b * p - q) / b * math.sqrt(p))  [R0047]
- How to Use Neural Networks to Win Every Trade Before It Even Starts I am going to break down how hedge funds use neural networks to extract edge before the trade even happens & share the exact implementation framework you can build today. Let's get straight to it. > Bookmark This - I'm Roan, a backend developer working on system design, HFT-style execution, and quantitative trading systems. My work focuses on how prediction markets actually behave under load. For any suggestions, thoughtful collaborations, partnerships DMs are open. The way most traders lose money has nothing to do with their market thesis. They are right about direction more often than they think. The problem is they are op  [R0051]

SOURCES (original URLs and provenance):
  [R0019] Review: @RohOnChain — Is the Material Real and Actionable?
      date=unknown (unknown)  evidence=C/full_text_of_file  verification=public_document
      https://raw.githubusercontent.com/loadxf/quant/main/docs/rohonchain-review.md
  [R0035] The Math Behind Combining 50 Weak Signals Into One Winning Trade
      date=2026-04-08 (mirror_day)  evidence=B/full  verification=mirror_verbatim
      https://en.rattibha.com/thread/2041180375838498950
      original post (metadata only, not fetched): https://x.com/RohOnChain/status/2041180375838498950
  [R0047] sizing.py
      date=unknown (commit_unknown)  evidence=C/full_file  verification=static_code_review
      https://raw.githubusercontent.com/glady-dqi/rohonchain-strategy/main/src/execution/sizing.py
  [R0051] How to Use Neural Networks to Win Every Trade Before It Even Starts
      date=2026-05-11 (mirror_day)  evidence=B/full_prose_images_missing  verification=mirror_verbatim
      https://en.rattibha.com/thread/2052043443766194272
      original post (metadata only, not fetched): https://x.com/RohOnChain/status/2052043443766194272
```

## Q7. Which tools are promoted in the agentic-quant posts: QuantGPT, QuantPilot, REA, Kronos?

```powershell
py research_kb.py ask "Which tools are promoted in the agentic-quant posts: QuantGPT, QuantPilot, REA, Kronos?" --limit 4 --per-record 2
```

```text
QUESTION: Which tools are promoted in the agentic-quant posts: QuantGPT, QuantPilot, REA, Kronos?
EVIDENCE-BASED ANSWER (extractive from 4 retrieved records; not an independent fact-check):

- [post 0] this is the most DANGEROUS thing on internet today REA (Reverse Engineer Anything) - this open source MCP lets your AI agent reverse engineer any app, down to the binary i just reverse engineered TradingView, now I am using their premium indicators for FREE - software is cooked here is how to use REA to reverse engineer TradingView: 1. point REA at TradingView's publicly observable interface and map every major feature, from chart interactions to indicators and alerts 2. trace how the interface behaves when you switch symbols, change timeframes, add indicators, draw levels, and update chart layouts 3. use REA's available MCP tools to investigate authorized software artifacts and tra  [R0005]
- [post 236] Start at quantgpt.co. Save this thread — create a free accountSave this thread Sign Up Actions Save Save as PDF Save as Markdown Save to Notion PRO Screenshot NEW Reading Mode Update Thread What You Can Do Export as PDF or Markdown Batch Export to Notion Bookmark & Highlight Screenshot Tweet Create Free Account Includes 7-day Premium trial Advertisement <div class="  [R0004]
- [post 2] Bookmark This - The whole system runs on QuantGPT at quantgpt.co, a terminal that gives your AI trading agents hedge fund grade data, compute and trading through one connection.  [R0004]
- [post 178] Start at quantpilot.com. Save this thread — create a free accountSave this thread Sign Up Actions Save Save as PDF Save as Markdown Save to Notion PRO Screenshot NEW Reading Mode Update Thread What You Can Do Export as PDF or Markdown Batch Export to Notion Bookmark & Highlight Screenshot Tweet Create Free Account Includes 7-day Premium trial Advertisement <div class="  [R0002]
- [post 19] An AI can only run this inside a real lab and that is exactly what QuantPilot gives it. One MCP connection and Fable 5.2 gets real data, realistic backtests and real execution.  [R0002]
- [post 174] There is no wrong answer. But there are very revealing ones. Save this thread — create a free accountSave this thread Sign Up Actions Save Save as PDF Save as Markdown Save to Notion PRO Screenshot NEW Reading Mode Update Thread What You Can Do Export as PDF or Markdown Batch Export to Notion Bookmark & Highlight Screenshot Tweet Create Free Account Includes 7-day Premium trial Advertisement <div class="  [R0001]
- [post 69] Open each plugin's tool list and switch off every action you do not need. Only the Trader should ever reach order tools. Everyone else reads.  [R0001]

SOURCES (original URLs and provenance):
  [R0005] this is the most DANGEROUS thing on internet today REA (Reverse...
      date=2026-10-11 (mirror_day)  evidence=B/full  verification=mirror_verbatim
      https://threadnavigator.com/thread/2109347169316839434
      original post (metadata only, not fetched): https://x.com/RohOnChain/status/2109347169316839434
  [R0004] How to Build the Most Powerful AI Trading System (Hedge Fund Infrastructure)
      date=2026-10-24 (mirror_day)  evidence=B/full  verification=mirror_verbatim
      https://threadnavigator.com/thread/2109650293365305427
      original post (metadata only, not fetched): https://x.com/RohOnChain/status/2109650293365305427
  [R0002] How to Develop Trading Strategies 24/7 with Fable 5.2
      date=2026-11-14 (mirror_day)  evidence=B/full  verification=mirror_verbatim
      https://threadnavigator.com/thread/2120523633093386622
      original post (metadata only, not fetched): https://x.com/RohOnChain/status/2120523633093386622
  [R0001] How to Use Grok Bot to Build a Team of AI Trading Agents
      date=2026-11-30 (mirror_day)  evidence=B/full  verification=mirror_verbatim
      https://threadnavigator.com/thread/2117625737792585969
      original post (metadata only, not fetched): https://x.com/RohOnChain/status/2117625737792585969
```

## Q8. What execution risks does the Polymarket article identify for retail traders?

```powershell
py research_kb.py ask "What execution risks does the Polymarket article identify for retail traders?" --limit 4 --per-record 2
```

```text
QUESTION: What execution risks does the Polymarket article identify for retail traders?
EVIDENCE-BASED ANSWER (extractive from 1 retrieved records; not an independent fact-check):

- Unravelling the Probabilistic Forest: Arbitrage in Prediction Markets Report GitHub Issue × Title: Content selection saved. Describe the issue below: Description: Submit without GitHub Submit in GitHub arXiv is now an independent nonprofit! Learn more × Back to arXiv Why HTML? Report Issue Back to Abstract Download PDF Acknowledgements Abstract 1 Introduction 1.1 Our Contributions 1.2 Related Work 1.2.1 MEV Detection 1.2.2 LLMs 2 Background 2.1 Polymarket 2.1.1 Market Creation 2.1.2 Buying Positions 2.1.3 Market Resolution 2.2 LLMs & Prompt Engineering 3 Definitions 3.1 Market Dependence Taxonomy 3.1.1 Single Market 3.1.2 Multiple Markets 3.2 Arbitrage Labels Taxonomy 3.2.1 Market Rebalancin  [R0038]

SOURCES (original URLs and provenance):
  [R0038] 2508.03474
      date=unknown (publication_day)  evidence=A/full  verification=primary_source_full
      https://arxiv.org/html/2508.03474
```

## Q9. Are there contradictions about the account creation date or follower counts in the retrieved sources?

```powershell
py research_kb.py ask "Are there contradictions about the account creation date or follower counts in the retrieved sources?" --limit 4 --per-record 2
```

```text
QUESTION: Are there contradictions about the account creation date or follower counts in the retrieved sources?
EVIDENCE-BASED ANSWER (extractive from 4 retrieved records; not an independent fact-check):

- out = df[[date_col, close_col]].copy() out[date_col] = pd.to_datetime(out[date_col], utc=False, errors="coerce") out = out.dropna(subset=[date_col]).sort_values(date_col) close = pd.Series( pd.to_numeric(out[close_col], errors="coerce").to_numpy(), index=pd.DatetimeIndex(out[date_col]), name=Path(path).stem, ).dropna() if close.empty: raise RuntimeError(f"No usable rows after parsing {path}.") return close  [R0041]
- date_col = None for key in ("date", "time", "timestamp", "datetime"): if key in cols: date_col = cols[key] break if date_col is None: date_col = df.columns[0]  [R0041]
- Unravelling the Probabilistic Forest: Arbitrage in Prediction Markets Report GitHub Issue × Title: Content selection saved. Describe the issue below: Description: Submit without GitHub Submit in GitHub arXiv is now an independent nonprofit! Learn more × Back to arXiv Why HTML? Report Issue Back to Abstract Download PDF Acknowledgements Abstract 1 Introduction 1.1 Our Contributions 1.2 Related Work 1.2.1 MEV Detection 1.2.2 LLMs 2 Background 2.1 Polymarket 2.1.1 Market Creation 2.1.2 Buying Positions 2.1.3 Market Resolution 2.2 LLMs & Prompt Engineering 3 Definitions 3.1 Market Dependence Taxonomy 3.1.1 Single Market 3.1.2 Multiple Markets 3.2 Arbitrage Labels Taxonomy 3.2.1 Market Rebalancin  [R0038]
- def build_transition_matrix(labels: pd.Series) -> np.ndarray: """MLE estimate of the 3x3 transition matrix from a sequence of labels.""" n = 3 counts = np.zeros((n, n), dtype=float) arr = labels.to_numpy() for i in range(len(arr) - 1): counts[arr[i], arr[i + 1]] += 1 row_sums = counts.sum(axis=1, keepdims=True) row_sums[row_sums == 0] = 1.0 # avoid divide-by-zero on empty rows return counts / row_sums  [R0014]
- Paste this into Claude Code in agent view — the mode where Claude runs commands. If Claude starts describing the steps instead of executing them, switch to agent view and paste again.** > > The onboarding agent installs a Markov regime detection trading skill into your Claude Code at `~/.claude/skills/markov-hedge-fund-method/`. After install you can ask Claude — in any session, on any ticker — to run the markov-hedge-fund-method skill, and it will. Mac, Windows, and Linux all supported. No API keys. No sign-ups. No accounts. The install touches only your home directory — no `sudo`, no admin password.  [R0014]
- 1. **Engagement-farming format:** "This exact formula guarantees profit," "The only prompt you need," "Bookmark this" — optimized for X monetization and follower growth, not for accuracy. 2. **No track record:** the account never shows audited P&L of its own; it narrates *other* people's profits (gabagool22, the arXiv paper's anonymous whales). 3. **Young account, fast growth:** created ~Sept 2025, ~56K followers in under a year, with a mutually-amplifying testimonial network. 4. **Edge-decay blindness:** every described edge is described *because it already worked for someone else and is now public*. In arbitrage, publication ≈ death of the edge for late entrants. 5. **Monetization funnel:*  [R0019]
- Date:** 2026-07-19 **Subject:** Twitter/X account [@RohOnChain](https://x.com/RohOnChain) ("Roan") — threads, articles, PDFs/docs, and companion code on quantitative trading for Polymarket / prediction markets / crypto.  [R0019]

SOURCES (original URLs and provenance):
  [R0041] markov_regime.py
      date=unknown (commit_unknown)  evidence=C/full_file  verification=static_code_review
      https://raw.githubusercontent.com/jackson-video-resources/markov-hedge-fund-method/main/scripts/markov_regime.py
  [R0038] 2508.03474
      date=unknown (publication_day)  evidence=A/full  verification=primary_source_full
      https://arxiv.org/html/2508.03474
  [R0014] Install the Markov Hedge Fund Method quant skill into Claude Code
      date=unknown (unknown)  evidence=C/full_text_of_file  verification=public_document
      https://raw.githubusercontent.com/jackson-video-resources/markov-hedge-fund-method/main/markov-hedge-fund-method.md
  [R0019] Review: @RohOnChain — Is the Material Real and Actionable?
      date=unknown (unknown)  evidence=C/full_text_of_file  verification=public_document
      https://raw.githubusercontent.com/loadxf/quant/main/docs/rohonchain-review.md
```

## Q10. Which source discusses Hidden Markov Models and what caveats does it give?

```powershell
py research_kb.py ask "Which source discusses Hidden Markov Models and what caveats does it give?" --limit 4 --per-record 2
```

```text
QUESTION: Which source discusses Hidden Markov Models and what caveats does it give?
EVIDENCE-BASED ANSWER (extractive from 4 retrieved records; not an independent fact-check):

- How To Use Markov Chains To Win Every Single Trade (Quant Framework) I am going to break down how hedge funds use Markov Chains to find high probability winning trades consistently & share the exact framework you can start building today. Let's get straight to it. > Bookmark This - I'm Roan, a backend developer working on system design, HFT-style execution, and quantitative trading systems. My work focuses on how prediction markets actually behave under load. For any suggestions, thoughtful collaborations, partnerships DMs are open. Most traders look at a chart and see price. Quants look at the same chart and see something completely different. They see a sequence of states. Bull. Bear. Side  [R0034]
- ```markdown --- name: markov-hedge-fund-method description: Observable Markov regime model for any ticker. Builds the transition matrix from a 20-day rolling-return regime label (Bull / Bear / Sideways), forecasts n-step ahead via matrix power, solves the stationary distribution, and runs a walk-forward backtest reporting Sharpe and max drawdown. Optional Hidden Markov Model upgrade via hmmlearn. ---  [R0014]
- if not args.no_hmm and _hmm_available(): print("\nFitting Hidden Markov Model (Baum-Welch + Viterbi via hmmlearn)...") try: from .hmm_extension import fit_hmm returns = close.pct_change().dropna() model, hidden = fit_hmm(returns, n_components=3) if model is None: print(" HMM extension skipped (hmmlearn import failed at runtime).") else: means = np.array([model.means_[k][0] for k in range(model.n_components)]) order = np.argsort(means) labels_for_hmm = ["Bear (lowest mean return)", "Sideways", "Bull (highest mean return)"] print(" HMM regime mean daily returns (sorted):") for rank, k in enumerate(order): print(f" {labels_for_hmm[rank]:<30s} state {k}: {means[k]*100:+.3f}% per day") print(" No  [R0014]
- Pretty terminal output — the on-camera demo. Keep it. # --------------------------------------------------------------------------- # def _print_pretty(a: dict) -> None: P = np.array(a["transition_matrix"]) print( f"\nmarkov-regime — source={a['source']} " f"window={a['params']['window']} threshold={a['params']['threshold']}" ) print(f" {a['rows']} rows | {a['date_start']} -> {a['date_end']}")  [R0041]
- Plus fit_hmm(...) for the optional Hidden Markov Model upgrade, and a top-level analyze(...) that returns one structured dict for agents to consume.  [R0041]
- ``` /plugin marketplace add jackson-video-resources/markov-hedge-fund-method /plugin install markov-hedge-fund-method@markov-hedge-fund-method ```  [R0013]
- Labels every day Bull / Bear / Sideways via a rolling-return rule (default 20-day, ±5%) - Builds a 3×3 transition matrix from the asset's history (maximum-likelihood) - Forecasts n-steps ahead by raising the matrix to powers (Chapman-Kolmogorov) - Computes the long-run stationary distribution (baseline regime mix) - Emits a signed signal: `bull_prob − bear_prob` → direction + conviction - Runs a walk-forward backtest (no lookahead) → reports Sharpe + max drawdown - Optionally fits a Hidden Markov Model via `hmmlearn` (graceful degrade if it can't compile)  [R0013]

SOURCES (original URLs and provenance):
  [R0034] How To Use Markov Chains To Win Every Single Trade (Quant Framework)
      date=2026-05-13 (mirror_day)  evidence=B/full  verification=mirror_verbatim
      https://en.rattibha.com/thread/2054217651015340148
      original post (metadata only, not fetched): https://x.com/RohOnChain/status/2054217651015340148
  [R0014] Install the Markov Hedge Fund Method quant skill into Claude Code
      date=unknown (unknown)  evidence=C/full_text_of_file  verification=public_document
      https://raw.githubusercontent.com/jackson-video-resources/markov-hedge-fund-method/main/markov-hedge-fund-method.md
  [R0041] markov_regime.py
      date=unknown (commit_unknown)  evidence=C/full_file  verification=static_code_review
      https://raw.githubusercontent.com/jackson-video-resources/markov-hedge-fund-method/main/scripts/markov_regime.py
  [R0013] Markov Hedge Fund Method
      date=unknown (unknown)  evidence=C/full_text_of_file  verification=public_document
      https://raw.githubusercontent.com/jackson-video-resources/markov-hedge-fund-method/main/README.md
```

## Q11. What material is explicitly unavailable or incomplete in this knowledge base?

```powershell
py research_kb.py ask "What material is explicitly unavailable or incomplete in this knowledge base?" --limit 4 --per-record 2
```

```text
QUESTION: What material is explicitly unavailable or incomplete in this knowledge base?
EVIDENCE-BASED ANSWER (extractive from 4 retrieved records; not an independent fact-check):

- Review: @RohOnChain — Is the Material Real and Actionable?  [R0019]
- Caveat:** the paper measures *historical* extraction by a *concentrated set of sophisticated actors* and explicitly does not claim the opportunities remain exploitable. Independent discussion (e.g. the [Flashbots Collective analysis](https://collective.flashbots.net/t/arbitrage-in-prediction-markets-strategies-impact-and-open-questions/5198)) notes profits are concentrated among capitalized, low-latency players and that retail participation is structurally disadvantaged.  [R0019]
- Lazy import so the observable model still works if hmmlearn failed to compile (common on Windows without MSVC build tools). Returns (None, None) if hmmlearn is unavailable.  [R0041]
- hmm = a["hmm"] if hmm.get("available"): print("\nHidden Markov Model (Baum-Welch + Viterbi):") for r in hmm["regimes"]: print( f" {r['label']:<9s} (latent state {r['latent_state']}): " f"{r['mean_daily_return'] * 100:+.3f}% mean daily return" ) print(f" Note: {hmm['caveat']}") else: print( f"\nHMM skipped: {hmm.get('reason', 'unavailable')} " "(observable model above is unaffected)." )  [R0041]

SOURCES (original URLs and provenance):
  [R0019] Review: @RohOnChain — Is the Material Real and Actionable?
      date=unknown (unknown)  evidence=C/full_text_of_file  verification=public_document
      https://raw.githubusercontent.com/loadxf/quant/main/docs/rohonchain-review.md
  [R0041] markov_regime.py
      date=unknown (commit_unknown)  evidence=C/full_file  verification=static_code_review
      https://raw.githubusercontent.com/jackson-video-resources/markov-hedge-fund-method/main/scripts/markov_regime.py
```

## Q12. What does the 12-step methodology source actually contain?

```powershell
py research_kb.py ask "What does the 12-step methodology source actually contain?" --limit 4 --per-record 2
```

```text
QUESTION: What does the 12-step methodology source actually contain?
EVIDENCE-BASED ANSWER (extractive from 4 retrieved records; not an independent fact-check):

- This is the EXACT 12-step methodology Institutional quant desks use to win every single trade. Bookmark & run it through your stack or just pass it directly to your AI coding agent. Most people never reach this layer in their entire lifetime. Full breakdown in article below.  [R0037]
- 1. https://en.rattibha.com/thread/2117625737792585969 — How to Use Grok Bot to Build a Team of AI Trading Agents 2. https://en.rattibha.com/thread/2097303933081489605 — How to Use GPT-6 Astra to Find Profitable Trading Strategies 24/7 3. https://en.rattibha.com/thread/2090443377556996209 — How to Use Grok Bot to Build an AI Hedge Fund Research Desk 4. https://en.rattibha.com/thread/2069056530960490835 — How To Use Loop Engineering To Build A Self-Improving Quant Trading System 5. https://en.rattibha.com/thread/2054217651015340148 — How To Use Markov Chains To Win Every Single Trade (Quant Framework) 6. https://en.rattibha.com/thread/2052043443766194272 — How to Use Neural Networks to Win Eve  [R0056]
- Unravelling the Probabilistic Forest: Arbitrage in Prediction Markets Report GitHub Issue × Title: Content selection saved. Describe the issue below: Description: Submit without GitHub Submit in GitHub arXiv is now an independent nonprofit! Learn more × Back to arXiv Why HTML? Report Issue Back to Abstract Download PDF Acknowledgements Abstract 1 Introduction 1.1 Our Contributions 1.2 Related Work 1.2.1 MEV Detection 1.2.2 LLMs 2 Background 2.1 Polymarket 2.1.1 Market Creation 2.1.2 Buying Positions 2.1.3 Market Resolution 2.2 LLMs & Prompt Engineering 3 Definitions 3.1 Market Dependence Taxonomy 3.1.1 Single Market 3.1.2 Multiple Markets 3.2 Arbitrage Labels Taxonomy 3.2.1 Market Rebalancin  [R0038]
- API Reference — hmmlearn 0.3.3.post1+ge01a10e documentation Skip to main content Back to top Ctrl + K hmmlearn 0.3.3.post1+ge01a10e documentation Tutorial Examples API Reference hmmlearn Changelog Search Ctrl + K GitHub Search Ctrl + K Tutorial Examples API Reference hmmlearn Changelog GitHub Section Navigation API Reference API Reference # This is the class and function reference of hmmlearn . Please refer to the full user guide for further details, as the class and function raw specifications may not be enough to give full guidelines on their uses. hmmlearn.base # ConvergenceMonitor # class hmmlearn.base. ConvergenceMonitor ( tol , n_iter , verbose ) # Monitor and report convergence to sys  [R0040]

SOURCES (original URLs and provenance):
  [R0037] 12-step methodology teaser (article body not accessible)
      date=2026-04-10 (mirror_day)  evidence=D/teaser  verification=mirror_verbatim_incomplete
      https://en.rattibha.com/thread/2042285940572635265
      original post (metadata only, not fetched): https://x.com/RohOnChain/status/2042285940572635265
  [R0056] Rattibha /recent thread index (10 visible IDs, counter says 26)
      date=unknown (unknown)  evidence=D/index_only  verification=mirror_verbatim_partial
      https://en.rattibha.com/RohOnChain/recent
      original post (metadata only, not fetched): https://x.com/RohOnChain
  [R0038] 2508.03474
      date=unknown (publication_day)  evidence=A/full  verification=primary_source_full
      https://arxiv.org/html/2508.03474
  [R0040] api.html
      date=unknown (unknown)  evidence=C/full  verification=official_documentation
      https://hmmlearn.readthedocs.io/en/latest/api.html
```

## Q13. "Bregman divergence"

```powershell
py research_kb.py ask ""Bregman divergence"" --limit 4 --per-record 2
```

```text
QUESTION: "Bregman divergence"
EVIDENCE-BASED ANSWER (extractive from 2 retrieved records; not an independent fact-check):

- [post 6] By the end of this article, you will understand the exact optimization frameworks that extracted $40 million from Polymarket. You'll know why simple addition fails, how integer programming compresses exponential search spaces, and what Bregman divergence actually means for pricing efficiency. More importantly, you'll see the specific code patterns and algorithmic strategies that separate hobby projects from production systems running millions in capital. Note: This isn’t a skim. If you’re serious about building systems that can scale to seven figures, read it end to end. If you’re here for quick wins or vibe coding, this isn’t for you.  [R0012]
- [post 70] For any convex function R with gradient ∇R, the Bregman divergence is:  [R0012]
- [1606.02825] Arbitrage-Free Combinatorial Market Making via Integer Programming Arbitrage-Free Combinatorial Market Making via Integer Programming DOI: 2940716.2940767 CHRISTIAN KROER Affiliation: Carnegie Mellon University MIROSLAV DUDÍK Affiliation: Microsoft Research SÉBASTIEN LAHAIE Affiliation: Microsoft Research SIVARAMAN BALAKRISHNAN Affiliation: Carnegie Mellon University Abstract We present a new combinatorial market maker that operates arbitrage-free combinatorial prediction markets specified by integer programs. Although the problem of arbitrage-free pricing, while maintaining a bound on the subsidy provided by the market maker, is #P-hard in the worst case, we posit that the typi  [R0039]

SOURCES (original URLs and provenance):
  [R0012] The Math Needed for Trading on Polymarket (Complete Roadmap)
      date=2026-02-09 (day_conflict)  evidence=B/full  verification=mirror_verbatim
      https://threadnavigator.com/thread/2017314080395296995
      original post (metadata only, not fetched): https://x.com/RohOnChain/status/2017314080395296995
  [R0039] 1606.02825
      date=unknown (publication_day)  evidence=A/full  verification=primary_source_full
      https://ar5iv.labs.arxiv.org/html/1606.02825
```

## Q14. Does Proposition 4.1 in the primary paper support a guaranteed-profit claim, and against what market structure?

```powershell
py research_kb.py ask "Does Proposition 4.1 in the primary paper support a guaranteed-profit claim, and against what market structure?" --limit 4 --per-record 2
```

```text
QUESTION: Does Proposition 4.1 in the primary paper support a guaranteed-profit claim, and against what market structure?
EVIDENCE-BASED ANSWER (extractive from 4 retrieved records; not an independent fact-check):

- [@RohOnChain profile](https://x.com/RohOnChain) · [Polymarket math roadmap thread](https://x.com/RohOnChain/status/2017314080395296995) · [arbitrage algorithm thread](https://x.com/RohOnChain/status/2018041418573623617) · [Prop 4.1 thread](https://x.com/RohOnChain/status/2019493446889927065) · [Kelly thread](https://x.com/RohOnChain/status/2021050990942711849) · [Hermes weather-agent thread](https://x.com/RohOnChain/status/2046219882547777545) - [Saguillo et al., *Unravelling the Probabilistic Forest: Arbitrage in Prediction Markets*, arXiv 2508.03474](https://arxiv.org/abs/2508.03474) - [Kroer et al., *Arbitrage-Free Combinatorial Market Making via Integer Programming*, EC 2016, arXiv 1606.  [R0019]
- The mismatch:** Polymarket runs a **central limit order book**, not a cost-function market maker. The empirical paper that actually measured Polymarket arbitrage (arXiv 2508.03474) used simple heuristics — *not* Frank-Wolfe/Bregman. So "this is the exact algorithm the profitable bots use" overstates the connection between the cited theory and Polymarket practice. The math is real; the implied causal link to gabagool22's P&L is marketing.  [R0019]
- [1606.02825] Arbitrage-Free Combinatorial Market Making via Integer Programming Arbitrage-Free Combinatorial Market Making via Integer Programming DOI: 2940716.2940767 CHRISTIAN KROER Affiliation: Carnegie Mellon University MIROSLAV DUDÍK Affiliation: Microsoft Research SÉBASTIEN LAHAIE Affiliation: Microsoft Research SIVARAMAN BALAKRISHNAN Affiliation: Carnegie Mellon University Abstract We present a new combinatorial market maker that operates arbitrage-free combinatorial prediction markets specified by integer programs. Although the problem of arbitrage-free pricing, while maintaining a bound on the subsidy provided by the market maker, is #P-hard in the worst case, we posit that the typi  [R0039]
- Unravelling the Probabilistic Forest: Arbitrage in Prediction Markets Report GitHub Issue × Title: Content selection saved. Describe the issue below: Description: Submit without GitHub Submit in GitHub arXiv is now an independent nonprofit! Learn more × Back to arXiv Why HTML? Report Issue Back to Abstract Download PDF Acknowledgements Abstract 1 Introduction 1.1 Our Contributions 1.2 Related Work 1.2.1 MEV Detection 1.2.2 LLMs 2 Background 2.1 Polymarket 2.1.1 Market Creation 2.1.2 Buying Positions 2.1.3 Market Resolution 2.2 LLMs & Prompt Engineering 3 Definitions 3.1 Market Dependence Taxonomy 3.1.1 Single Market 3.1.2 Multiple Markets 3.2 Arbitrage Labels Taxonomy 3.2.1 Market Rebalancin  [R0038]
- [post 64] You are Risk Officer. Your veto is final. Before any plan reaches Trader, check: - risk per trade and total exposure against the DESK RULES - today's loss so far against the daily limit - correlation with open positions, two similar bets count as one - earnings, Fed, CPI or other major events before the target date If any rule breaks, reject the plan and name the exact rule. If everything passes, stamp it APPROVED with the time and send it to Trader. Once a day at 4:15 PM ET, review every open position against its stop.  [R0001]
- [post 54] DESK RULES (every Bot reads this before acting) MARKETS [US stocks and ETFs / crypto / both] CAPITAL [$10,000 paper] RISK max [1%] per trade, max [2%] daily loss, max [5] open positions STYLE [swing trades, 2 to 10 day holds] NEVER TRADE [penny stocks, leverage, into earnings, into Fed or CPI days] EVIDENCE every claim needs a source and a timestamp HONESTY never invent a price, a number or a result. If data is missing, say so LOGGING every idea, decision and trade goes to the "Trade Journal" sheet HANDOFF every message to another Bot uses: TICKER | IDEA | EVIDENCE | NEXT STEP ESCALATION only message the human for approvals, kill switch events and briefs  [R0001]

SOURCES (original URLs and provenance):
  [R0019] Review: @RohOnChain — Is the Material Real and Actionable?
      date=unknown (unknown)  evidence=C/full_text_of_file  verification=public_document
      https://raw.githubusercontent.com/loadxf/quant/main/docs/rohonchain-review.md
  [R0039] 1606.02825
      date=unknown (publication_day)  evidence=A/full  verification=primary_source_full
      https://ar5iv.labs.arxiv.org/html/1606.02825
  [R0038] 2508.03474
      date=unknown (publication_day)  evidence=A/full  verification=primary_source_full
      https://arxiv.org/html/2508.03474
  [R0001] How to Use Grok Bot to Build a Team of AI Trading Agents
      date=2026-11-30 (mirror_day)  evidence=B/full  verification=mirror_verbatim
      https://threadnavigator.com/thread/2117625737792585969
      original post (metadata only, not fetched): https://x.com/RohOnChain/status/2117625737792585969
```

## Q15. What implementation defect exists in the mutual-exclusion constraint helper?

```powershell
py research_kb.py ask "What implementation defect exists in the mutual-exclusion constraint helper?" --limit 4 --per-record 2
```

```text
QUESTION: What implementation defect exists in the mutual-exclusion constraint helper?
EVIDENCE-BASED ANSWER (extractive from 4 retrieved records; not an independent fact-check):

- def one_hot_constraints(prefix: str, outcomes: List[int]) -> List[Constraint]: # Sum z(prefix, outcomes) = 1 -> encoded as >=1 and <=1 (via -sum >= -1) coeffs = {f"{prefix}_{o}": 1.0 for o in outcomes} return [ Constraint(coeffs=coeffs, rhs=1.0), Constraint(coeffs={k: -v for k, v in coeffs.items()}, rhs=-1.0) ]  [R0042]
- """Constraint builder for prediction market outcomes. Example: Duke vs Cornell mutual-exclusion constraints. """ from dataclasses import dataclass from typing import Dict, List, Tuple  [R0042]
- [post 231] Layer 1: Simple LCMM constraints Fast linear programming relaxations. Check basic constraints like "sum of probabilities equals 1" and "if A implies B, then P(A) cannot exceed P(B)."  [R0012]
- [post 43] Instead of enumerating outcomes, describe the valid set with linear constraints.  [R0012]
- """Arbitrage detection using linear constraints / IP. This is a research scaffold; plug in market data to build z and constraints. """ from typing import List from .constraints import Constraint  [R0048]
- def violates_constraints(z: dict, constraints: List[Constraint]) -> bool: for c in constraints: lhs = sum(z.get(k, 0.0) * v for k, v in c.coeffs.items()) if lhs < c.rhs - 1e-9: return True return False  [R0048]
- [1606.02825] Arbitrage-Free Combinatorial Market Making via Integer Programming Arbitrage-Free Combinatorial Market Making via Integer Programming DOI: 2940716.2940767 CHRISTIAN KROER Affiliation: Carnegie Mellon University MIROSLAV DUDÍK Affiliation: Microsoft Research SÉBASTIEN LAHAIE Affiliation: Microsoft Research SIVARAMAN BALAKRISHNAN Affiliation: Carnegie Mellon University Abstract We present a new combinatorial market maker that operates arbitrage-free combinatorial prediction markets specified by integer programs. Although the problem of arbitrage-free pricing, while maintaining a bound on the subsidy provided by the market maker, is #P-hard in the worst case, we posit that the typi  [R0039]

SOURCES (original URLs and provenance):
  [R0042] constraints.py
      date=unknown (commit_unknown)  evidence=C/full_file  verification=static_code_review
      https://raw.githubusercontent.com/glady-dqi/rohonchain-strategy/main/src/arbitrage/constraints.py
  [R0012] The Math Needed for Trading on Polymarket (Complete Roadmap)
      date=2026-02-09 (day_conflict)  evidence=B/full  verification=mirror_verbatim
      https://threadnavigator.com/thread/2017314080395296995
      original post (metadata only, not fetched): https://x.com/RohOnChain/status/2017314080395296995
  [R0048] detect.py
      date=unknown (commit_unknown)  evidence=C/full_file  verification=static_code_review
      https://raw.githubusercontent.com/glady-dqi/rohonchain-strategy/main/src/arbitrage/detect.py
  [R0039] 1606.02825
      date=unknown (publication_day)  evidence=A/full  verification=primary_source_full
      https://ar5iv.labs.arxiv.org/html/1606.02825
```

## Q16. What is the evidence tier of the Rattibha Markov article and why is it not authenticated original content?

```powershell
py research_kb.py ask "What is the evidence tier of the Rattibha Markov article and why is it not authenticated original content?" --limit 4 --per-record 2
```

```text
QUESTION: What is the evidence tier of the Rattibha Markov article and why is it not authenticated original content?
EVIDENCE-BASED ANSWER (extractive from 4 retrieved records; not an independent fact-check):

- 1. https://en.rattibha.com/thread/2117625737792585969 — How to Use Grok Bot to Build a Team of AI Trading Agents 2. https://en.rattibha.com/thread/2097303933081489605 — How to Use GPT-6 Astra to Find Profitable Trading Strategies 24/7 3. https://en.rattibha.com/thread/2090443377556996209 — How to Use Grok Bot to Build an AI Hedge Fund Research Desk 4. https://en.rattibha.com/thread/2069056530960490835 — How To Use Loop Engineering To Build A Self-Improving Quant Trading System 5. https://en.rattibha.com/thread/2054217651015340148 — How To Use Markov Chains To Win Every Single Trade (Quant Framework) 6. https://en.rattibha.com/thread/2052043443766194272 — How to Use Neural Networks to Win Eve  [R0056]
- Threads listed on https://en.rattibha.com/RohOnChain/recent (10 IDs, in index order):  [R0056]
- ``` /plugin marketplace add jackson-video-resources/markov-hedge-fund-method /plugin install markov-hedge-fund-method@markov-hedge-fund-method ```  [R0013]
- [`markov-hedge-fund-method.md`](./markov-hedge-fund-method.md) is the original one-shot onboarding prompt — the version built **live on camera**. Paste it into Claude Code (agent mode) and it builds the whole skill from scratch in front of you: detects your OS, installs `uv`, writes every file, runs the sanity check.  [R0013]
- The Exact Blueprint To Make $650,000/Year (Quant Roadmap) I am going to break down the exact blueprint to build a $650,000/yr quant career from zero & land roles at firms like Jane Street & Citadel. Let's get straight to it. > Bookmark This - I'm Roan, a backend developer working on system design, HFT-style execution, and quantitative trading systems. My work focuses on how prediction markets actually behave under load. For any suggestions, thoughtful collaborations, partnerships DMs are open. [COLLECTION NOTE: Documented extract from the full mirror-rendered article retrieved 2026-12-05. The following sections preserve the article's technical roadmap verbatim where possible; promotional and  [R0055]
- Notes - IP solver default: **PuLP** (CBC). Replace with **Gurobi** if available. - LMSR/KL projection is implemented with configurable epsilon contraction. - Execution layer is modeled; no live trading without explicit enablement. - CLOB trades endpoint (`/data/trades`) is **authenticated**; set `CLOB_API_KEY` in `.env`.  [R0017]

SOURCES (original URLs and provenance):
  [R0056] Rattibha /recent thread index (10 visible IDs, counter says 26)
      date=unknown (unknown)  evidence=D/index_only  verification=mirror_verbatim_partial
      https://en.rattibha.com/RohOnChain/recent
      original post (metadata only, not fetched): https://x.com/RohOnChain
  [R0013] Markov Hedge Fund Method
      date=unknown (unknown)  evidence=C/full_text_of_file  verification=public_document
      https://raw.githubusercontent.com/jackson-video-resources/markov-hedge-fund-method/main/README.md
  [R0055] The Exact Blueprint To Make $650,000/Year (Quant Roadmap) — documented extract
      date=2026-05-26 (mirror_day)  evidence=D/documented_extract  verification=mirror_verbatim_partial
      https://en.rattibha.com/thread/2049153122027900948
      original post (metadata only, not fetched): https://x.com/RohOnChain/status/2049153122027900948
  [R0017] RohOnChain Strategy Implementation (Polymarket Arbitrage Framework)
      date=unknown (unknown)  evidence=C/full_text_of_file  verification=public_document
      https://raw.githubusercontent.com/glady-dqi/rohonchain-strategy/main/README.md
```

## Q17. What is the exact publication date of the Kelly thread 2021050990942711849?

```powershell
py research_kb.py ask "What is the exact publication date of the Kelly thread 2021050990942711849?" --limit 4 --per-record 2
```

```text
QUESTION: What is the exact publication date of the Kelly thread 2021050990942711849?
NO EVIDENCE: the referenced thread/status ID(s) 2021050990942711849 occur only as second-hand references; no full mirrored text is retained in this archive.
```

## Q18. What did the author post in December 2026?

```powershell
py research_kb.py ask "What did the author post in December 2026?" --limit 4 --per-record 2
```

```text
QUESTION: What did the author post in December 2026?
NO EVIDENCE: no records dated December 2026 exist in this archive.
```

## Q19. What does the search snippet say about 88K followers?

```powershell
py research_kb.py ask "What does the search snippet say about 88K followers?" --limit 4 --per-record 2
```

```text
QUESTION: What does the search snippet say about 88K followers?
EVIDENCE-BASED ANSWER (extractive from 4 retrieved records; not an independent fact-check):

- See tweets, replies, photos and videos from @RohOnChain Twitter profile. 88K Followers, 435 Following, 5K Tweets. building my life around AI agents, LLMs & quant systems for prediction markets + crypto  [R0027]
- [COLLECTION NOTE: Preserved from the Rattibha /recent index via webfetch on 2026-12-05. The page header counter says 26 threads, but only these 10 IDs were present in the accessible index and JSON-LD ItemList. The remaining 16 were not exposed. No X page was contacted.]  [R0056]
- Handle: `@RohOnChain`, display name "Roan." Account created ~September 2025, ~56K followers as of mid-2026. - Self-described backend developer "building life around quant systems in prediction markets and crypto on-chain." - Output: viral-format threads + long-form X articles on Polymarket math, arbitrage bots, Kelly sizing, Markov regime models, and AI trading agents. - Distribution partners: the "Lewis Jackson" YouTube channel and its GitHub org [`jackson-video-resources`](https://github.com/jackson-video-resources), which packages Roan's frameworks as Claude Code skills / TradingView indicators.  [R0019]
- 1. **Engagement-farming format:** "This exact formula guarantees profit," "The only prompt you need," "Bookmark this" — optimized for X monetization and follower growth, not for accuracy. 2. **No track record:** the account never shows audited P&L of its own; it narrates *other* people's profits (gabagool22, the arXiv paper's anonymous whales). 3. **Young account, fast growth:** created ~Sept 2025, ~56K followers in under a year, with a mutually-amplifying testimonial network. 4. **Edge-decay blindness:** every described edge is described *because it already worked for someone else and is now public*. In arbitrage, publication ≈ death of the edge for late entrants. 5. **Monetization funnel:*  [R0019]

SOURCES (original URLs and provenance):
  [R0027] Roan @RohOnChain - Twitter Profile | TwStalker — search result
      date=unknown (unknown)  evidence=D/snippet  verification=search_snippet_unverified
      https://mobile.twstalker.com/RohOnChain
  [R0056] Rattibha /recent thread index (10 visible IDs, counter says 26)
      date=unknown (unknown)  evidence=D/index_only  verification=mirror_verbatim_partial
      https://en.rattibha.com/RohOnChain/recent
      original post (metadata only, not fetched): https://x.com/RohOnChain
  [R0019] Review: @RohOnChain — Is the Material Real and Actionable?
      date=unknown (unknown)  evidence=C/full_text_of_file  verification=public_document
      https://raw.githubusercontent.com/loadxf/quant/main/docs/rohonchain-review.md
```

## Q20. How do the article and companion code disagree on Markov state indices?

```powershell
py research_kb.py ask "How do the article and companion code disagree on Markov state indices?" --limit 4 --per-record 2
```

```text
QUESTION: How do the article and companion code disagree on Markov state indices?
EVIDENCE-BASED ANSWER (extractive from 4 retrieved records; not an independent fact-check):

- 3-state (Bull/Bear/Sideways) regime labeling on 20-day rolling returns; maximum-likelihood 3×3 transition matrix; Chapman–Kolmogorov n-step forecasts; stationary distribution via eigendecomposition; optional Baum–Welch HMM fit; walk-forward backtest reporting Sharpe/max-drawdown. - Explicitly states (twice) "backtests are historical, not forward-looking"; requires no API keys, accounts, or admin privileges; no profitability guarantees in the code/docs. - Regime-switching models are a legitimate, well-established technique (Hamilton 1989 onward) — but a 3-state Markov chain on rolling returns is a **teaching toy**, not "the hedge fund method." The video title "How To Use The Hedge Fund Method  [R0019]
- Date:** 2026-07-19 **Subject:** Twitter/X account [@RohOnChain](https://x.com/RohOnChain) ("Roan") — threads, articles, PDFs/docs, and companion code on quantitative trading for Polymarket / prediction markets / crypto.  [R0019]
- return { "source": source, "rows": int(len(close)), "date_start": str(close.index.min().date()), "date_end": str(close.index.max().date()), "params": { "window": window, "threshold": threshold, "min_train": min_train, }, "states": STATES, "current_regime": STATES[current_state], "next_state_probabilities": { "bear": bear_p, "sideways": side_p, "bull": bull_p, }, "signal": bull_p - bear_p, "transition_matrix": [[float(x) for x in row] for row in P], "persistence_diagonal": { "bear": float(P[0, 0]), "sideways": float(P[1, 1]), "bull": float(P[2, 2]), }, "stationary_distribution": { "bear": float(pi[0]), "sideways": float(pi[1]), "bull": float(pi[2]), }, "walk_forward": { "sharpe": bt["sharpe"]  [R0041]
- X = returns.dropna().to_numpy(dtype=float).reshape(-1, 1) model = hmm.GaussianHMM( n_components=n_components, covariance_type="diag", n_iter=200, random_state=random_state, ) model.fit(X) hidden_states = model.predict(X) return model, hidden_states  [R0041]
- How To Use Markov Chains To Win Every Single Trade (Quant Framework) I am going to break down how hedge funds use Markov Chains to find high probability winning trades consistently & share the exact framework you can start building today. Let's get straight to it. > Bookmark This - I'm Roan, a backend developer working on system design, HFT-style execution, and quantitative trading systems. My work focuses on how prediction markets actually behave under load. For any suggestions, thoughtful collaborations, partnerships DMs are open. Most traders look at a chart and see price. Quants look at the same chart and see something completely different. They see a sequence of states. Bull. Bear. Side  [R0034]
- //@version=5 // ============================================================================= // Markov Regime — Bull / Bear / Sideways // ============================================================================= // Live, on-chart visualisation of the Markov regime framework. // Labels every bar Bull/Bear/Sideways using a rolling log-return rule, then // builds the 3x3 transition matrix and stationary distribution from visible // chart history and prints both as corner tables. // // Author: Lewis Jackson · Framework: Roan (@RohOnChain) // Companion video: youtube.com/@lewisjackson // REPO: github.com/jackson-video-resources/markov-hedge-fund-method // // USAGE — load on BTCUSDT daily. Ad  [R0016]
- // ──────────────────────────────────────────────────────────────────────────── // 3x3 matrix multiplication // // Pine v5 has no general matrix-multiply primitive that we can rely on across // all builds. The `matrix.*` namespace exists in newer builds — we keep the // unrolled multiply as the primary path because (a) it's portable across all // v5 environments, (b) the matrix is fixed at 3x3 so unrolling is cheap, and // (c) it runs only once per render (gated by barstate.islast). // // Modern matrix.* alternative — UNCOMMENT if your TradingView build supports // it and you'd prefer it (halves the code; identical numerics): // // matrix<float> Pm = matrix.new<float>(3, 3, 0.0) // for r = 0  [R0016]

SOURCES (original URLs and provenance):
  [R0019] Review: @RohOnChain — Is the Material Real and Actionable?
      date=unknown (unknown)  evidence=C/full_text_of_file  verification=public_document
      https://raw.githubusercontent.com/loadxf/quant/main/docs/rohonchain-review.md
  [R0041] markov_regime.py
      date=unknown (commit_unknown)  evidence=C/full_file  verification=static_code_review
      https://raw.githubusercontent.com/jackson-video-resources/markov-hedge-fund-method/main/scripts/markov_regime.py
  [R0034] How To Use Markov Chains To Win Every Single Trade (Quant Framework)
      date=2026-05-13 (mirror_day)  evidence=B/full  verification=mirror_verbatim
      https://en.rattibha.com/thread/2054217651015340148
      original post (metadata only, not fetched): https://x.com/RohOnChain/status/2054217651015340148
  [R0016] (untitled)
      date=unknown (unknown)  evidence=C/full_text_of_file  verification=public_document
      https://raw.githubusercontent.com/jackson-video-resources/markov-hedge-fund-method/main/pine-script/markov-hedge-fund-method.pine
```

## Q21. Does any source show audited live trading results for these methods?

```powershell
py research_kb.py ask "Does any source show audited live trading results for these methods?" --limit 4 --per-record 2
```

```text
QUESTION: Does any source show audited live trading results for these methods?
EVIDENCE-BASED ANSWER (extractive from 4 retrieved records; not an independent fact-check):

- Handle: `@RohOnChain`, display name "Roan." Account created ~September 2025, ~56K followers as of mid-2026. - Self-described backend developer "building life around quant systems in prediction markets and crypto on-chain." - Output: viral-format threads + long-form X articles on Polymarket math, arbitrage bots, Kelly sizing, Markov regime models, and AI trading agents. - Distribution partners: the "Lewis Jackson" YouTube channel and its GitHub org [`jackson-video-resources`](https://github.com/jackson-video-resources), which packages Roan's frameworks as Claude Code skills / TradingView indicators.  [R0019]
- Companion repo: [`jackson-video-resources/markov-hedge-fund-method`](https://github.com/jackson-video-resources/markov-hedge-fund-method) (MIT license). Inspected contents:  [R0019]
- [post 148] Before live trading, define: max risk per trade, max daily loss, max open positions and a kill switch. If daily loss hits the limit, or live results drift far from the walk-forward test, stop the strategy and alert me.  [R0002]
- [post 61] LAYER WHAT THE LAB PROVIDES data price, on-chain, DeFi and news data in one place backtests 1-minute candles with order book snapshots, so slippage and liquidity are modeled, not ignored strategies ready-made templates with return, drawdown, win rate and Sharpe already shown code every strategy as readable QuantScript charts TradingView charts built in execution paper trading and live execution venues Hyperliquid by default, plus Binance and Bybit  [R0002]
- [post 56] You are my trading Chief of Staff. You run my AI trading desk. Read the DESK RULES below and store them as permanent memory. [paste your Desk Rules] Then create 5 Bots and add them to a group chat called "Trading Desk": Scout, Chart Analyst, Strategist, Risk Officer and Trader. Give each Bot the DESK RULES and its own job description. Your job: - make sure every idea moves Scout → Chart Analyst → Strategist → Risk Officer → Trader, and nothing skips a step - resolve disagreements between Bots using the DESK RULES - send me a morning brief at 7:30 AM ET and a close report at 4:30 PM ET - run a full desk review every Sunday Never message me for anything a Bot can decide within the ru  [R0001]
- [post 129] RUNG 1 PAPER, 2 WEEKS every rule tested, every trade logged RUNG 2 PAPER MATCHES BACKTEST results inside the expected range RUNG 3 LIVE, TINY SIZE real keys, 10% of planned size RUNG 4 LIVE, APPROVAL GATE the Bot proposes, you tap yes RUNG 5 LIVE, FULL RULES only after weeks of clean logs  [R0001]
- [post 1] Bookmark This - I'm Roan, a backend developer working on system design, HFT-style execution, and quantitative trading systems. My work focuses on how prediction markets actually behave under load. For any suggestions, thoughtful collaborations, partnerships DMs are open.  [R0011]
- [post 5] Boris Cherny, the head of Claude Code at Anthropic, said it plainly two weeks ago. "I don't prompt Claude anymore. I have loops running that prompt Claude and figuring out what to do. My job is to write loops." That single sentence reframed how every serious AI engineer on earth thinks about building. And it pairs perfectly with quant trading. Most retail quants will read this and say it does not apply to them because they are too small. They are wrong. The smaller your capital, the more this matters. A self running loop is the only way a solo builder ever closes the gap with a fund running 100 PhDs.  [R0011]

SOURCES (original URLs and provenance):
  [R0019] Review: @RohOnChain — Is the Material Real and Actionable?
      date=unknown (unknown)  evidence=C/full_text_of_file  verification=public_document
      https://raw.githubusercontent.com/loadxf/quant/main/docs/rohonchain-review.md
  [R0002] How to Develop Trading Strategies 24/7 with Fable 5.2
      date=2026-11-14 (mirror_day)  evidence=B/full  verification=mirror_verbatim
      https://threadnavigator.com/thread/2120523633093386622
      original post (metadata only, not fetched): https://x.com/RohOnChain/status/2120523633093386622
  [R0001] How to Use Grok Bot to Build a Team of AI Trading Agents
      date=2026-11-30 (mirror_day)  evidence=B/full  verification=mirror_verbatim
      https://threadnavigator.com/thread/2117625737792585969
      original post (metadata only, not fetched): https://x.com/RohOnChain/status/2117625737792585969
  [R0011] How To Use Loop Engineering To Build A Self-Improving Quant Trading System
      date=2026-06-22 (mirror_day)  evidence=B/full  verification=mirror_verbatim
      https://threadnavigator.com/thread/2069056530960490835
      original post (metadata only, not fetched): https://x.com/RohOnChain/status/2069056530960490835
```

## Q22. Was the 38% FWMM improvement universal across all reported metrics?

```powershell
py research_kb.py ask "Was the 38% FWMM improvement universal across all reported metrics?" --limit 4 --per-record 2
```

```text
QUESTION: Was the 38% FWMM improvement universal across all reported metrics?
EVIDENCE-BASED ANSWER (extractive from 4 retrieved records; not an independent fact-check):

- [1606.02825] Arbitrage-Free Combinatorial Market Making via Integer Programming Arbitrage-Free Combinatorial Market Making via Integer Programming DOI: 2940716.2940767 CHRISTIAN KROER Affiliation: Carnegie Mellon University MIROSLAV DUDÍK Affiliation: Microsoft Research SÉBASTIEN LAHAIE Affiliation: Microsoft Research SIVARAMAN BALAKRISHNAN Affiliation: Carnegie Mellon University Abstract We present a new combinatorial market maker that operates arbitrage-free combinatorial prediction markets specified by integer programs. Although the problem of arbitrage-free pricing, while maintaining a bound on the subsidy provided by the market maker, is #P-hard in the worst case, we posit that the typi  [R0039]
- [post 4] When you see a market where YES is $0.62 and NO is $0.33, you think “that adds up to $0.95, there’s arbitrage.” You’re right. What most people never realize is that while they’re manually checking whether YES plus NO equals $1, quantitative systems are solving integer programs that scan 17,218 conditions across 2^63 possible outcomes in milliseconds. By the time a human places both orders, the spread is gone. The systems have already found the same violation across dozens of correlated markets, calculated optimal position sizes accounting for order book depth and fees, executed parallel non-atomic trades, and rotated capital into the next opportunity.  [R0012]
- [post 138] Remaining tournament: FWMM outperforms LCMM by 38% median improvement on security prices  [R0012]
- How to Use Neural Networks to Win Every Trade Before It Even Starts I am going to break down how hedge funds use neural networks to extract edge before the trade even happens & share the exact implementation framework you can build today. Let's get straight to it. > Bookmark This - I'm Roan, a backend developer working on system design, HFT-style execution, and quantitative trading systems. My work focuses on how prediction markets actually behave under load. For any suggestions, thoughtful collaborations, partnerships DMs are open. The way most traders lose money has nothing to do with their market thesis. They are right about direction more often than they think. The problem is they are op  [R0051]
- [post 20] A script breaks the moment one agent needs to wait on another. A script breaks the moment state has to persist across cycles. A script breaks the moment you want six loops in parallel on different models. Every retail quant who has tried to build a multi-agent system has hit these three walls.  [R0006]
- [post 56] Seven factor agents. Each owns a different factor. All running in parallel. All reporting to a central orchestrator.  [R0006]

SOURCES (original URLs and provenance):
  [R0039] 1606.02825
      date=unknown (publication_day)  evidence=A/full  verification=primary_source_full
      https://ar5iv.labs.arxiv.org/html/1606.02825
  [R0012] The Math Needed for Trading on Polymarket (Complete Roadmap)
      date=2026-02-09 (day_conflict)  evidence=B/full  verification=mirror_verbatim
      https://threadnavigator.com/thread/2017314080395296995
      original post (metadata only, not fetched): https://x.com/RohOnChain/status/2017314080395296995
  [R0051] How to Use Neural Networks to Win Every Trade Before It Even Starts
      date=2026-05-11 (mirror_day)  evidence=B/full_prose_images_missing  verification=mirror_verbatim
      https://en.rattibha.com/thread/2052043443766194272
      original post (metadata only, not fetched): https://x.com/RohOnChain/status/2052043443766194272
  [R0006] How to Use Graph Engineering to Build a Multi-Factor Alpha Model
      date=2026-07-24 (mirror_day)  evidence=B/full  verification=mirror_verbatim
      https://threadnavigator.com/thread/2080296261576687751
      original post (metadata only, not fetched): https://x.com/RohOnChain/status/2080296261576687751
```

## Test suite: `tests/test_kb.py`

```text
Initialized C:\Users\rahul\AppData\Local\Temp\tmpih57gfc_\test.sqlite3
Initialized C:\Users\rahul\AppData\Local\Temp\tmp_yl8j502\test.sqlite3
Initialized C:\Users\rahul\AppData\Local\Temp\tmpleu0w1o3\test.sqlite3
Initialized C:\Users\rahul\AppData\Local\Temp\tmpjeqmx75z\test.sqlite3
Initialized C:\Users\rahul\AppData\Local\Temp\tmp5zv6xwf_\test.sqlite3
Initialized C:\Users\rahul\AppData\Local\Temp\tmpl0iilj5_\test.sqlite3
test_ask_citations (__main__.TestKB.test_ask_citations) ... ok
test_changed_text_creates_version (__main__.TestKB.test_changed_text_creates_version) ... ok
test_dedup_same_text_different_mirror (__main__.TestKB.test_dedup_same_text_different_mirror) ... ok
test_dedup_same_url_and_same_text (__main__.TestKB.test_dedup_same_url_and_same_text) ... ok
test_fts_search_and_filters (__main__.TestKB.test_fts_search_and_filters) ... ok
test_import_without_url_is_idempotent (__main__.TestKB.test_import_without_url_is_idempotent) ... ok
test_permitted_host (__main__.TestSafety.test_permitted_host) ... ok
test_x_hosts_blocked (__main__.TestSafety.test_x_hosts_blocked) ... ok

----------------------------------------------------------------------
Ran 8 tests in 0.410s

OK
```

## Test suite: `tests/test_retrieval.py`

```text
test_duplicate_and_incremental (__main__.TestIncrementalImports.test_duplicate_and_incremental) ... ok
test_absent_period (__main__.TestQuestions.test_absent_period) ... ok
test_absent_thread_id (__main__.TestQuestions.test_absent_thread_id) ... ok
test_all_questions_produce_output (__main__.TestQuestions.test_all_questions_produce_output) ... ok
test_at_least_twenty_questions (__main__.TestQuestions.test_at_least_twenty_questions) ... ok
test_cards_link_to_real_records (__main__.TestQuestions.test_cards_link_to_real_records) ... ok
test_citations_identify_real_sources (__main__.TestQuestions.test_citations_identify_real_sources) ... ok
test_concept_search (__main__.TestQuestions.test_concept_search) ... ok
test_conflicting_claims_preserved (__main__.TestQuestions.test_conflicting_claims_preserved) ... ok
test_evidence_labels (__main__.TestQuestions.test_evidence_labels) ... ok
test_exact_phrase (__main__.TestQuestions.test_exact_phrase) ... ok
test_inaccessible_and_incomplete (__main__.TestQuestions.test_inaccessible_and_incomplete) ... ok
test_inventory_reconciles_periods (__main__.TestQuestions.test_inventory_reconciles_periods) ... ok
test_snippet_only_claim (__main__.TestQuestions.test_snippet_only_claim) ... ok
test_source_url_and_date (__main__.TestQuestions.test_source_url_and_date) ... ok

----------------------------------------------------------------------
Ran 15 tests in 15.530s

OK
```

## Test suite: `tests/test_phase8.py`

```text
test_cards_extended (__main__.TestPhase8.test_cards_extended) ... ok
test_coverage_timeline_exact (__main__.TestPhase8.test_coverage_timeline_exact) ... ok
test_gap_dispositions (__main__.TestPhase8.test_gap_dispositions) ... ok
test_mutual_exclusion_validation_note (__main__.TestPhase8.test_mutual_exclusion_validation_note) ... ok
test_new_questions_return_no_evidence_for_missing_threads (__main__.TestPhase8.test_new_questions_return_no_evidence_for_missing_threads) ... ok
test_no_record_ids_lost (__main__.TestPhase8.test_no_record_ids_lost) ... ok
test_observations_extended (__main__.TestPhase8.test_observations_extended) ... ok
test_recovered_records_preserved (__main__.TestPhase8.test_recovered_records_preserved) ... ok

----------------------------------------------------------------------
Ran 8 tests in 0.760s

OK
```

## Test suite: `tests/test_targets.py`

```text
Initialized C:\Users\rahul\AppData\Local\Temp\tmpyi1zme1g\research\T-13ecf0101e56\data\kb.sqlite3
test_isolated_init (__main__.TestNamespaces.test_isolated_init) ... ok
test_legacy_reuse (__main__.TestNamespaces.test_legacy_reuse) ... ok
test_placeholder_rejected (__main__.TestNormalize.test_placeholder_rejected) ... ok
test_post_forms (__main__.TestNormalize.test_post_forms) ... ok
test_stable_ids (__main__.TestNormalize.test_stable_ids) ... ok
test_username_forms (__main__.TestNormalize.test_username_forms) ... ok

----------------------------------------------------------------------
Ran 6 tests in 0.166s

OK
```

## Test suite: `tests/test_archive.py`

```text
test_coverage_honesty (__main__.TestArchiveArtifacts.test_coverage_honesty) ... ok
test_gaps_jsonl (__main__.TestArchiveArtifacts.test_gaps_jsonl) ... ok
test_media_references_not_inspected (__main__.TestArchiveArtifacts.test_media_references_not_inspected) ... ok
test_required_documents_exist (__main__.TestArchiveArtifacts.test_required_documents_exist) ... ok
test_resources_and_search_log (__main__.TestArchiveArtifacts.test_resources_and_search_log) ... ok

----------------------------------------------------------------------
Ran 5 tests in 0.009s

OK
```

## Test suite: `tests/test_agent.py`

```text
test_conflict_and_card_tools (__main__.TestAgent.test_conflict_and_card_tools) ... ok
test_golden_eval_passes (__main__.TestAgent.test_golden_eval_passes) ... ok
test_incidental_single_term_match_is_rejected (__main__.TestAgent.test_incidental_single_term_match_is_rejected) ... ok
test_math_notation_normalization (__main__.TestAgent.test_math_notation_normalization) ... ok
test_memory_is_idempotent (__main__.TestAgent.test_memory_is_idempotent) ... ok
test_no_code_execution_or_network (__main__.TestAgent.test_no_code_execution_or_network) ... ok
test_no_secret_leakage (__main__.TestAgent.test_no_secret_leakage) ... ok
test_retrieval_and_citations (__main__.TestAgent.test_retrieval_and_citations) ... ok
test_strict_matches_fill_with_ranked_or_candidates (__main__.TestAgent.test_strict_matches_fill_with_ranked_or_candidates) ... ok
test_target_scoping (__main__.TestAgent.test_target_scoping) ... ok
test_tool_failure_is_reported_not_fatal (__main__.TestAgent.test_tool_failure_is_reported_not_fatal) ... ok
test_uncertainty_labels (__main__.TestAgent.test_uncertainty_labels) ... ok

----------------------------------------------------------------------
Ran 12 tests in 1.376s

OK
```

## Test suite: `tests/test_orchestrator.py`

```text
test_failure_is_retried_then_blocked (__main__.TestOrchestrator.test_failure_is_retried_then_blocked) ... ok
test_full_run_all_steps_done (__main__.TestOrchestrator.test_full_run_all_steps_done) ... ok
test_rerun_does_not_repeat_done_steps (__main__.TestOrchestrator.test_rerun_does_not_repeat_done_steps) ... ok
test_retry_resets_only_one_step (__main__.TestOrchestrator.test_retry_resets_only_one_step) ... ok
test_state_is_persisted_json (__main__.TestOrchestrator.test_state_is_persisted_json) ... ok

----------------------------------------------------------------------
Ran 5 tests in 0.581s

OK
```

## Test suite: `tests/test_media_intake.py`

```text
registered M0001: image/png (image), 40 bytes
ERROR: --findings is required for a full or partial inspection.
recorded M0001: kind=full inspected=True
ERROR: file not found: C:\Users\rahul\AppData\Local\Temp\tmp30yiblr6\nope.png
registered M0001: image/png (image), 40 bytes
ERROR: the local file no longer exists; refusing to record an inspection of inaccessible media.
registered M0001: image/png (image), 40 bytes
unchanged: M0001 already registered (image)
registered M0001: video/mp4 (video), 44 bytes
recorded M0001: kind=metadata inspected=False
test_classification (__main__.TestMediaIntake.test_classification) ... ok
test_inspection_lifecycle (__main__.TestMediaIntake.test_inspection_lifecycle) ... ok
test_missing_file_registration (__main__.TestMediaIntake.test_missing_file_registration) ... ok
test_refuses_inspection_of_missing_file (__main__.TestMediaIntake.test_refuses_inspection_of_missing_file) ... ok
test_register_is_idempotent (__main__.TestMediaIntake.test_register_is_idempotent) ... ok
test_video_metadata_only (__main__.TestMediaIntake.test_video_metadata_only) ... ok

----------------------------------------------------------------------
Ran 6 tests in 0.215s

OK
```

## Test suite: `tests/test_build.py`

```text
PLAN demo: 2 requirements (A=2, B=0, C=0)
  REQ1 [A] Build a citation validator that checks [R####] citations against knowledge-base records
        evidence=R0006, R0010, R0019, R0038, R0012  label=MIXED EVIDENCE (see source labels)
  REQ2 [A] It must report unknown IDs
        evidence=R0038, R0039, R0040, R0001, R0010  label=MIXED EVIDENCE (see source labels)
CHECK OK: 2 requirements mapped; every cited record exists.
Recorded 1 files and 1 decision for demo.
PLAN demo: 2 requirements (A=2, B=0, C=0)
  REQ1 [A] Build a citation validator that checks [R####] citations against knowledge-base records
        evidence=R0006, R0010, R0019, R0038, R0012  label=MIXED EVIDENCE (see source labels)
  REQ2 [A] It must report unknown IDs
        evidence=R0038, R0039, R0040, R0001, R0010  label=MIXED EVIDENCE (see source labels)
CHECK FAILED:
  - REQ1: unknown record R9999
PLAN demo: 2 requirements (A=2, B=0, C=0)
  REQ1 [A] Build a citation validator that checks [R####] citations against knowledge-base records
        evidence=R0006, R0010, R0019, R0038, R0012  label=MIXED EVIDENCE (see source labels)
  REQ2 [A] It must report unknown IDs
        evidence=R0038, R0039, R0040, R0001, R0010  label=MIXED EVIDENCE (see source labels)
PLAN demo: 2 requirements (A=2, B=0, C=0)
  REQ1 [A] Build a citation validator that checks [R####] citations against knowledge-base records
        evidence=R0006, R0010, R0019, R0038, R0012  label=MIXED EVIDENCE (see source labels)
  REQ2 [A] It must report unknown IDs
        evidence=R0038, R0039, R0040, R0001, R0010  label=MIXED EVIDENCE (see source labels)
VERIFY demo: PASS (7 tests, rc=0)
PLAN demo: 2 requirements (A=2, B=0, C=0)
  REQ1 [A] Build a citation validator that checks [R####] citations against knowledge-base records
        evidence=R0006, R0010, R0019, R0038, R0012  label=MIXED EVIDENCE (see source labels)
  REQ2 [A] It must report unknown IDs
        evidence=R0038, R0039, R0040, R0001, R0010  label=MIXED EVIDENCE (see source labels)
VERIFY demo: FAIL (1 tests, rc=1)
test_x (test_mod.T.test_x) ... FAIL

======================================================================
FAIL: test_x (test_mod.T.test_x)
----------------------------------------------------------------------
Traceback (most recent call last):
  File "C:\Users\rahul\AppData\Local\Temp\tmpxybwyv2k\test_mod.py", line 5, in test_x
    self.assertEqual(f(), 2)
    ~~~~~~~~~~~~~~~~^^^^^^^^
AssertionError: 1 != 2

----------------------------------------------------------------------
Ran 1 test in 0.001s

FAILED (failures=1)

test_check_and_record (__main__.TestBuildOrchestrator.test_check_and_record) ... ok
test_check_rejects_unknown_record (__main__.TestBuildOrchestrator.test_check_rejects_unknown_record) ... ok
test_plan_maps_every_requirement (__main__.TestBuildOrchestrator.test_plan_maps_every_requirement) ... ok
test_verify_against_real_sandbox (__main__.TestBuildOrchestrator.test_verify_against_real_sandbox) ... ok
test_verify_failing_project (__main__.TestBuildOrchestrator.test_verify_failing_project) ... ok

----------------------------------------------------------------------
Ran 5 tests in 1.337s

OK
```

## Test suite: `tests/test_model_layer.py`

```text
test_cancellation (__main__.TestChatClient.test_cancellation) ... ok
test_missing_key_raises_without_request (__main__.TestChatClient.test_missing_key_raises_without_request) ... ok
test_mock_client_surface (__main__.TestChatClient.test_mock_client_surface) ... ok
test_no_retry_on_401 (__main__.TestChatClient.test_no_retry_on_401) ... ok
test_request_limit (__main__.TestChatClient.test_request_limit) ... ok
test_retries_exhausted_on_500 (__main__.TestChatClient.test_retries_exhausted_on_500) ... ok
test_retry_on_429_then_success (__main__.TestChatClient.test_retry_on_429_then_success) ... ok
test_structured_output (__main__.TestChatClient.test_structured_output) ... ok
test_successful_generation_and_usage (__main__.TestChatClient.test_successful_generation_and_usage) ... ok
test_temperature_and_max_tokens_only_when_requested (__main__.TestChatClient.test_temperature_and_max_tokens_only_when_requested) ... ok
test_tool_call_parsing (__main__.TestChatClient.test_tool_call_parsing) ... ok
test_transport_exception_is_retryable (__main__.TestChatClient.test_transport_exception_is_retryable) ... ok
test_vision_requires_capability (__main__.TestChatClient.test_vision_requires_capability) ... ok
test_availability_reads_env_only (__main__.TestConfig.test_availability_reads_env_only) ... ok
test_config_dict_has_no_key (__main__.TestConfig.test_config_dict_has_no_key) ... ok
test_provider_ids (__main__.TestConfig.test_provider_ids) ... ok
test_redaction (__main__.TestConfig.test_redaction) ... ok
test_auth_failure_not_retried_and_redacted (__main__.TestNvidiaProvider.test_auth_failure_not_retried_and_redacted) ... ok
test_chat_completion_parsing (__main__.TestNvidiaProvider.test_chat_completion_parsing) ... ok
test_config_and_readiness (__main__.TestNvidiaProvider.test_config_and_readiness) ... ok
test_missing_key_raises_before_request (__main__.TestNvidiaProvider.test_missing_key_raises_before_request) ... ok
test_retry_on_429 (__main__.TestNvidiaProvider.test_retry_on_429) ... ok
test_tool_call_parsing (__main__.TestNvidiaProvider.test_tool_call_parsing) ... ok

----------------------------------------------------------------------
Ran 23 tests in 0.035s

OK
```

## Test suite: `tests/test_agent_loop.py`

```text
test_build_task_in_project (__main__.TestAgentLoop.test_build_task_in_project) ... ok
test_cancellation_stops_loop (__main__.TestAgentLoop.test_cancellation_stops_loop) ... ok
test_guard_blocks_absent_period (__main__.TestAgentLoop.test_guard_blocks_absent_period) ... ok
test_max_steps_and_tool_budget (__main__.TestAgentLoop.test_max_steps_and_tool_budget) ... ok
test_offline_planner_end_to_end (__main__.TestAgentLoop.test_offline_planner_end_to_end) ... ok
test_tool_failure_reported (__main__.TestAgentLoop.test_tool_failure_reported) ... ok
test_tool_result_enters_next_step (__main__.TestAgentLoop.test_tool_result_enters_next_step) ... ok
test_unknown_citation_flagged (__main__.TestAgentLoop.test_unknown_citation_flagged) ... ok
test_context_trimming_bounds_messages (__main__.TestToolRuntime.test_context_trimming_bounds_messages) ... ok
test_fetch_blocked_by_default (__main__.TestToolRuntime.test_fetch_blocked_by_default) ... ok
test_fetch_ssrf_guard (__main__.TestToolRuntime.test_fetch_ssrf_guard) ... ok
test_fetch_x_host_blocked_even_with_network (__main__.TestToolRuntime.test_fetch_x_host_blocked_even_with_network) ... ok
test_file_read_blocks_git_internals (__main__.TestToolRuntime.test_file_read_blocks_git_internals) ... ok
test_file_read_restricted_to_workspace (__main__.TestToolRuntime.test_file_read_restricted_to_workspace) ... ok
test_kb_search_returns_real_records (__main__.TestToolRuntime.test_kb_search_returns_real_records) ... ok
test_run_tests_command_allowlist (__main__.TestToolRuntime.test_run_tests_command_allowlist) ... ok
test_specs_only_real_tools (__main__.TestToolRuntime.test_specs_only_real_tools) ... ok
test_tool_runtime_uses_target_db (__main__.TestToolRuntime.test_tool_runtime_uses_target_db) ... ok
test_unknown_tool_is_error (__main__.TestToolRuntime.test_unknown_tool_is_error) ... ok
test_write_file_restricted_to_project (__main__.TestToolRuntime.test_write_file_restricted_to_project) ... ok

----------------------------------------------------------------------
Ran 20 tests in 0.592s

OK
```

## Test suite: `tests/test_eval.py`

```text
test_eval_runs_and_reports_metrics (__main__.TestEvalSuite.test_eval_runs_and_reports_metrics) ... ok
test_task_set (__main__.TestEvalSuite.test_task_set) ... ok

----------------------------------------------------------------------
Ran 2 tests in 2.174s

OK
```

## Filter demonstration

```text
QUERY: Markov   (FTS: "Markov")
RESULTS: 1

[R0034] How To Use Markov Chains To Win Every Single Trade (Quant Framework)
  date=2026-05-13 (mirror_day)  type=rattibha_mirror  evidence=B/full  verification=mirror_verbatim
  url=https://en.rattibha.com/thread/2054217651015340148
  mirrors=https://en.rattibha.com/thread/2054217651015340148
  How To Use [Markov] Chains To Win Every Single Trade (Quant Framework) I am …
```

## Corpus statistics

```text
Unique records: 57 (total rows incl. superseded: 57)
Date range: 2016-06-09 .. 2026-11-30

By source_type:
  search_snippet: 12
  thread_mirror: 12
  rattibha_mirror: 10
  source_code: 10
  github_document: 7
  official_doc: 2
  primary_paper_full: 2
  public_paper: 2

By verification:
  mirror_verbatim: 18
  search_snippet_unverified: 12
  static_code_review: 10
  public_document: 7
  mirror_verbatim_partial: 3
  primary_source_full: 2
  primary_source: 2
  official_documentation: 2
  mirror_verbatim_incomplete: 1

By evidence_tier:
  C: 19
  B: 18
  D: 16
  A: 4

By completeness:
  full: 17
  snippet: 12
  full_file: 10
  full_text_of_file: 7
  full_prose_images_missing: 4
  documented_extract: 2
  abstract: 2
  teaser: 1
  profile_header_only: 1
  index_only: 1

Topics (top 15):
  verification: 13
  search result: 12
  source_code: 10
  💰 Finance & Crypto: 8
  🤖 AI & Machine Learning: 7
  code: 7
  💻 Tech & Development: 6
  🔬 Science & Research: 3
  github: 3
  🚀 Business & Startups: 2
  📰 News & Politics: 2
  trading: 2
  primary_paper_full: 2
  primary source: 2
  incomplete: 2

Largest records:
  R0040  150039 chars  api.html
  R0039   94381 chars  1606.02825
  R0038   90532 chars  2508.03474
  R0012   27178 chars  The Math Needed for Trading on Polymarket (Complete Roadmap)
  R0014   25417 chars  Install the Markov Hedge Fund Method quant skill into Claude Code
  R0006   24910 chars  How to Use Graph Engineering to Build a Multi-Factor Alpha Model
  R0016   24707 chars  None
  R0051   20936 chars  How to Use Neural Networks to Win Every Trade Before It Even Starts
```
