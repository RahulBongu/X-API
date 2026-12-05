#!/usr/bin/env python3
"""Generate separate technical knowledge cards from verified evidence.

Cards are analysis artifacts, NOT source records. They are stored as JSON under
cards/ and rendered by cards.py. Every claim links to a KB record ID. The
'author_stated' field contains only text attributed to a source; 'analyst_derived'
contains independent checks, never presented as the author's words.
"""
from __future__ import annotations

import json
import re
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent
CARDS = ROOT / "cards"

DATA = [
 {
  "id":"TC01","name":"Constraint-based combinatorial arbitrage detection","purpose":"Detect arbitrage across logically dependent prediction markets without enumerating every outcome.",
  "author_stated":[
   {"record":"R0012","date":"2026-02-09","claim":"Valid payoffs are Z = {z ∈ {0,1}^I : Aᵀz ≥ b}; the marginal polytope M = conv(Z) contains all arbitrage-free prices. Three linear constraints replace 2^14 = 16,384 brute-force checks in the Duke/Cornell example."},
   {"record":"R0012","date":"2026-02-09","claim":"Reported study figures: 17.2K conditions, 7,051 with at least one arbitrage opportunity, 1,576 dependent pairs, 13 manually verified exploitable pairs."}],
  "primary_sources":[
   {"record":"R0038","what":"AFT 2025 full text: 17.2K conditions (8.56K NegRisk, 8.66K Single), 7,051 with opportunities; heuristic-driven pair reduction, not exhaustive verification."},
   {"record":"R0039","what":"Kroer et al. full text: IP constraints define valid payoff vectors; FWMM projects onto the marginal polytope."}],
  "math":"A market state θ is arbitrage-free iff θ ∈ M = conv(Z). A validator tests feasibility of Aᵀz ≥ b instead of enumerating all 2^n outcomes. Detection reduces to a linear/integer feasibility question.",
  "assumptions":["Logic between markets can be encoded as linear constraints over binary variables.","The constraint set is complete; missing dependencies create false negatives.","Prices/order books are observable at the decision instant."],
  "implementation":"R0042 (constraints.py) builds one-hot constraints as ≥1 and ≤1 correctly. It also contains `mutual_exclusion` returning positive coefficients with rhs=1.0 while commenting 'sum <= 1 -> encoded later'; R0048 (detect.py) only evaluates lhs >= rhs, so no later encoding exists. R0049 (backtest.py) is a TODO skeleton.",
  "failure_modes":["Incomplete dependency encoding.","Sign error in mutual-exclusion constraint (see analyst finding).","No order-book or latency model in the repository scaffold."],
  "analyst_derived":["Confirmed semantic error (see data/verification/mutual_exclusion.md): R0042's `mutual_exclusion` enforces sum >= 1 rather than sum <= 1; R0048 evaluates every constraint as lhs >= rhs, and no later sign-encoding exists in the preserved GitHub tree. The helper's own comment, R0012 post 49 and R0039 all require the opposite inequality.","This defect is confined to a third-party scaffold and says nothing about any system the author actually operates.","R0038 confirms the article's headline counts but describes the dependent-pair search as heuristic plus expert validation; the article's 'exact algorithm' framing is stronger than the paper supports."],
  "verification":"Mathematics valid in principle (R0039); author's performance framing partly unsupported (R0019); repository implementation incomplete and partly incorrect (R0042/R0048).",
  "confidence":"High for math and counts; low for profitability and for the repository implementation.",
  "missing_evidence":["No complete working arbitrage detector in the corpus.","No author-owned repository or audited P&L."],
  "related":["TC02","TC03","TC04","R0012","R0017","R0019"]
 },
 {
  "id":"TC02","name":"Bregman projection onto an arbitrage-free set","purpose":"Move a market state to the nearest arbitrage-free price vector under a divergence aligned with the market maker cost function.",
  "author_stated":[
   {"record":"R0012","date":"2026-02-09","claim":"For LMSR the convex conjugate is negative entropy, making D(μ‖θ) a KL divergence; the maximum guaranteed profit is D(μ̂‖θ) − g(μ̂), where μ̂ is the Bregman projection of θ onto M."},
   {"record":"R0012","date":"2026-02-09","claim":"The projection supposedly tells position vector, size and expected profit."}],
  "primary_sources":[{"record":"R0039","what":"Proposition 4.1: a purchase moving θ to θ̂ = ∇R̄(μ̂) guarantees profit at least D(μ̂‖θ) − g(μ̂). Defines D(μ‖θ) = R(μ) + C(θ) − θ·μ ≥ 0."}],
  "math":"D(μ‖θ) = R(μ) + C(θ) − θ·μ, with R the convex conjugate of cost function C. Projection: μ* = argmin_{μ∈M} D(μ‖θ). Convex conjugacy gives non-negativity; equality iff μ=θ.",
  "assumptions":["Cost-function (LMSR-style) market maker with convex conjugate R.","Finite, representable polytope M or an IP oracle for linear minimisation.","The theorem's bound applies to purchases against the market maker, not to a CLOB."],
  "implementation":"R0043 (bregman.py) implements only KL divergence with 1e-12 clipping; there is no projection routine, no polytope constraint, and no cost-function interface.",
  "failure_modes":["Applying the LMSR theorem to Polymarket's CLOB.","Gradient explosion at the simplex boundary (addressed in R0039 by barrier FW).","Numerical clipping changes the objective near zero."],
  "analyst_derived":["The identity in R0012 matches Proposition 4.1 of R0039, so the algebra is genuine.","R0039 explicitly studies an arbitrage-free *market maker*; Polymarket is a hybrid-decentralised CLOB per R0038. The review R0019 calls the causal claim about bot P&L a marketing overstatement.","R0043 is a divergence helper, not a projection implementation."],
  "verification":"Mathematical identity confirmed against primary source; transfer to Polymarket contradicted; implementation absent.",
  "confidence":"High (math), low (profit interpretation and code completeness).",
  "missing_evidence":["Full working projection code.","Evidence that Polymarket arbitrageurs used this algorithm."],
  "related":["TC01","TC03","TC04","R0012","R0039","R0043","R0019"]
 },
 {
  "id":"TC03","name":"Frank–Wolfe with IP oracle and barrier contraction","purpose":"Solve the Bregman projection when the polytope has exponentially many vertices, using only a linear-minimisation oracle.",
  "author_stated":[
   {"record":"R0012","date":"2026-02-09","claim":"FW builds an active set one vertex per iteration; IP oracle solves min_{z∈Z} c·z; barrier FW optimises over M′=(1−ε)M+εu because ∇R(μ)=ln μ+1 explodes near zero. Reported parameters: α=0.9, ε₀=0.1, tolerance 1e-6, 50–150 iterations, Gurobi 5.5."},
   {"record":"R0012","date":"2026-02-09","claim":"Paper reported 38% median accuracy improvement for FWMM over LCMM after ~45 settled games."}],
  "primary_sources":[
   {"record":"R0039","what":"FW is conditional gradient with linear-minimisation oracle; convergence O(L diam(M)/t); barrier variant from Krishnan et al. handles unbounded gradients; experiments use Gurobi 5.5, 30-minute projection limit."},
   {"record":"R0039","what":"Verified nuance: 38% median improvement is for security prices at budget level 10 over hourly summaries; bundles improve 9% median. Excluding first 16 games, medians are 12.4% securities / 5.6% bundles."}],
  "math":"μ_t = argmin over conv(Z_{t−1}); z_t = argmin_{z∈Z} ∇F(μ_t)·z; gap g = ∇F(μ_t)·(μ_t−z_t); stop when g ≤ ε. Barrier contraction M′ = (1−ε)M + εu bounds the gradient with Lipschitz constant O(1/ε).",
  "assumptions":["Convex objective; compact convex set; IP oracle available and fast enough.","Time limit must allow projection before the trading decision."],
  "implementation":"R0044 (frank_wolfe.py) implements γ=2/(t+2) and calls an injected oracle. No Bregman objective, no barrier contraction, no active-set solve, no convergence gap, no IP solver. It is a generic conditional-gradient sketch.",
  "failure_modes":["Slow IP oracle makes projections unusable in live markets (R0039 reports first success only after 45 games).","Unbounded LMSR gradient without contraction.","Placeholder oracle means no guarantees."],
  "analyst_derived":["The 38% figure is real but conditional; the article omits the bundle result (9%) and the dependence on budget level and elapsed games.","Specific numeric parameters α=0.9, ε₀=0.1 and tolerance 1e-6 were not located in the primary paper text retrieved; they remain unverified as 'from research'.","R0044 omits every mechanism that makes FW valid for LMSR in R0039."],
  "verification":"Algorithm class confirmed by primary source; article's parameter provenance and implementation completeness fail verification.",
  "confidence":"High for theory; low for reported parameter provenance and repository implementation.",
  "missing_evidence":["Primary evidence for α/ε/tolerance values.","Working barrier-FW code with IP oracle."],
  "related":["TC01","TC02","R0012","R0039","R0044"]
 },
 {
  "id":"TC04","name":"VWAP and non-atomic execution risk","purpose":"Estimate achievable execution prices and cap profit by available liquidity when multiple legs fill sequentially.",
  "author_stated":[
   {"record":"R0012","date":"2026-02-09","claim":"Per-block VWAP on ~2 s Polygon blocks; flag |1 − VWAP sum| > 0.02; profit = price deviation × min(volume across required positions); 950-block (~1 h) grouping window; minimum $0.05 edge."},
   {"record":"R0012","date":"2026-02-09","claim":"Failure split for single-condition opportunities: liquidity 48%, price movement 31%, competition 21%."}],
  "primary_sources":[{"record":"R0038","what":"AFT 2025 confirms |1−VWAP sum|>0.02, 950-block window with 75% of bids falling inside it, 86M bids, $0.05 minimum profit filter, and explicit discussion of non-atomic order-book risk."}],
  "math":"VWAP = Σ(p_i·v_i)/Σv_i. Profit ≈ |1 − ΣVWAP_legs| × min_l liquidity_l. Sequential fills can turn a nominally risk-free basket into a loss if the second leg reprices.",
  "assumptions":["Block-level VWAP approximates obtainable prices.","Sufficient depth on all legs.","Latency and fees are modelled or small relative to edge."],
  "implementation":"R0045 (vwap.py) implements the VWAP ratio and a zero-volume guard. R0046 (non_atomic.py) only returns min(volumes). R0049 (backtest.py) has no event-driven simulator.",
  "failure_modes":["VWAP of historical trades is not a guarantee of future fills.","No queue position, slippage, fee or partial-fill model in the stub.","Copying fast wallets after confirmation is late."],
  "analyst_derived":["The VWAP threshold and window are supported by R0038. The article's very specific latency table (50 ms API, <5 ms WebSocket, 15 ms RPC, 2,650 ms vs 2,040 ms totals) was not located in the retrieved primary paper text and is unverified.","R0045/R0046 are correct but far too small to support the article's execution claims."],
  "verification":"Core method confirmed; latency specifics unverified; implementation is a stub.",
  "confidence":"Medium-high for method, low for numeric latency claims and code completeness.",
  "missing_evidence":["Primary source for latency numbers.","Complete execution simulator."],
  "related":["TC01","TC02","R0012","R0038","R0045","R0046"]
 },
 {
  "id":"TC05","name":"Three-state Markov regime detection","purpose":"Model Bull/Bear/Sideways regimes with a transition matrix and derive directional signals.",
  "author_stated":[
   {"record":"R0034","date":"2026-05-13","claim":"Label Bull when 20-day return > +threshold, Bear when < −threshold, Sideways otherwise; estimate P̂(i,j)=Count(i→j)/Count(i→any); forecast with Pⁿ (Chapman–Kolmogorov); signal = bull probability − bear probability; walk-forward re-estimation avoids lookahead."},
   {"record":"R0034","date":"2026-05-13","claim":"Article states State 0=Bull, 1=Bear, 2=Sideways and requires ≥20–30 observations per transition cell."}],
  "primary_sources":[{"record":"R0041","what":"scripts/markov_regime.py implements label_regimes (pct_change(20), default ±5%), MLE matrix, np.linalg.matrix_power, left-eigenvector stationary distribution, signal P[-,2]−P[-,0], and incremental walk-forward backtest."},
   {"record":"R0040","what":"hmmlearn official docs document GaussianHMM / Baum-Welch / Viterbi for the HMM extension."}],
  "math":"P̂(i,j)=N_ij/Σ_j N_ij, rows sum to 1; P^(n)=P^n; π=πP (left eigenvector of P with eigenvalue 1); signal s_t = P(next=Bull|state_t) − P(next=Bear|state_t) ∈ [−1,1].",
  "assumptions":["Markov property (next state depends only on current state).","Time-homogeneous transition probabilities.","Labels are mutually exclusive and exhaustive."],
  "implementation":"R0041 is a substantial, readable implementation (≈21k chars) with CLI, CSV/ticker input and JSON output. It maps index 0=Bear, 1=Sideways, 2=Bull and its latest commit is titled 'Fix transition-matrix label↔data mismatch' (2026-05-20).",
  "failure_modes":["Overlapping 20-day returns make consecutive labels autocorrelated, weakening the Markov assumption.","Time homogeneity is violated in real markets.","Sparse transition cells give noisy estimates.","Article and code use different state-index conventions."],
  "analyst_derived":["The MLE, Chapman–Kolmogorov and stationary-distribution formulas are standard and correctly implemented in R0041.","Using overlapping rolling returns to create daily labels is a subtle specification issue: the same price observation enters 20 consecutive labels, so the counting estimator is not sampling independent transitions.","The article's index mapping contradicts R0041/R0015 (preserved as OBS007).","Historical Sharpe/maxDD in R0041 are explicitly labelled historical, not forward-looking."],
  "verification":"Mathematics and code verified statically; no evidence of live profitability.",
  "confidence":"High for math and code structure; low for predictive edge.",
  "missing_evidence":["Author-run results on current data.","Resolution of the state-index conflict."],
  "related":["TC06","R0034","R0013","R0014","R0015","R0016","R0041","OBS007"]
 },
 {
  "id":"TC06","name":"Hidden Markov Model regime extension","purpose":"Infer latent market regimes from returns rather than threshold-labeled observable states.",
  "author_stated":[{"record":"R0034","date":"2026-05-13","claim":"Baum–Welch learns transition matrix and emission distributions without labels; Viterbi decodes the most likely hidden path; bull probability minus bear probability gives position; use multiple random starts and richer emission variables (volatility, credit spreads, VIX term structure)."}],
  "primary_sources":[{"record":"R0040","what":"Official hmmlearn API: GaussianHMM, fit (Baum-Welch), predict (Viterbi), covariance_type, random_state, n_iter."}],
  "math":"Hidden state s_t generates returns r_t ~ D_{s_t}; Baum–Welch maximises likelihood of the observed sequence; Viterbi finds argmax_s P(s|r). Signal formed from P(s_t=Bull)−P(s_t=Bear).",
  "assumptions":["Emission distributions are correctly specified (Gaussian in the implementation).","Number of hidden states fixed (3 in the example).","Local maxima handled by multiple restarts."],
  "implementation":"R0041 fit_hmm uses hmmlearn.GaussianHMM(n_components=3, covariance_type='diag', n_iter=200, random_state=42) with a lazy import and graceful degradation; it uses returns only as emissions, not the richer set the article recommends.",
  "failure_modes":["Baum–Welch local optima.","Returns-only emissions omit the article's recommended regime information.","Gaussian assumptions fail during fat tails."],
  "analyst_derived":["R0040 confirms the algorithm names and API, not any trading edge.","The article's own caveats are unusually candid and match the implementation's docstring; this is a teaching implementation, not 'the hedge fund method' (see R0019)."],
  "verification":"Method and API confirmed; performance claim unsupported.",
  "confidence":"High for method, low for profitability.",
  "missing_evidence":["Backtest with richer emissions.","Independent out-of-sample study."],
  "related":["TC05","R0034","R0040","R0041","R0019"]
 },
 {
  "id":"TC07","name":"11-step alpha combination (Fundamental Law)","purpose":"Combine many weak signals into one weighted score using residual independent information.",
  "author_stated":[
   {"record":"R0035","date":"2026-04-08","claim":"IR = IC × √N; 50 signals at IC=0.05 give IR≈0.354 vs one signal at IC=0.10. The 11 steps demean, normalise, cross-sectionally demean, regress expected returns on the stack, weight by residual/volatility, and normalise Σ|w|=1."},
   {"record":"R0035","date":"2026-04-08","claim":"N in the law is effective independent breadth; 50 correlated signals may behave like 10–15."}],
  "primary_sources":[{"record":"R0019","what":"Third-party review identifies Grinold–Kahn Fundamental Law (IR ≈ IC√N) as real but idealised; √N assumes independent signals."}],
  "math":"IR ≈ IC·√N for independent signals with common IC. Steps: X_i=R_i−mean(R_i); Y_i=X_i/σ_i; Λ_i=Y_i−mean_j(Y_j); ε_i = residual of E_i/σ_i regressed on Λ without intercept; w_i ∝ ε_i/σ_i; scale so Σ|w_i|=1.",
  "assumptions":["Signals are approximately independent after cross-sectional demeaning.","Historical return series are representative.","No lookahead in the demeaning/regression steps (Steps 5 and 7 attempt this)."],
  "implementation":"No code for the 11-step procedure was found in the accessible repositories; only the prose in R0035.",
  "failure_modes":["Correlated signals inflate apparent breadth and position size.","Regression on the contemporaneous stack can leak cross-sectional information if implemented carelessly.","Estimation error in ε and σ."],
  "analyst_derived":["The algebra 0.05·√50 ≈ 0.354 is correct. The comparison with a single 0.10-IC signal depends entirely on the independence assumption, which the article itself later acknowledges.","This is a standard factor-combination idea; no repository in the corpus implements it, so reproducibility is low."],
  "verification":"Core law mathematically valid; numerical superiority conditional; implementation missing.",
  "confidence":"High for the identity, medium for the procedure as described, low for profitability.",
  "missing_evidence":["Runnable implementation.","Evidence of independent breadth in practice."],
  "related":["TC08","R0035","R0019"]
 },
 {
  "id":"TC08","name":"Kelly and empirical position sizing","purpose":"Size positions from edge, odds and estimation uncertainty.",
  "author_stated":[
   {"record":"R0035","date":"2026-04-08","claim":"f_empirical = f_kelly × (1 − CV_edge), with f_kelly=(p·b−q)/b and CV_edge from 10,000 Monte Carlo paths."},
   {"record":"R0012","date":"2026-02-09","claim":"Modified Kelly f=(b·p−q)/b × sqrt(p); cap at 50% of order-book depth; $0.05 minimum edge."},
   {"record":"R0019","date":"2026-07-19","claim":"Review: Kelly is standard but full-Kelly framing is reckless; fractional Kelly is the norm; edge-estimation error is the dominant risk."}],
  "primary_sources":[],
  "math":"Standard Kelly: f*=(bp−q)/b where b is net odds, p win probability, q=1−p. The article's sqrt(p) multiplier and CV_edge discount are heuristic dampeners, not Kelly identities.",
  "assumptions":["p and b are known or estimable.","Repeated independent bets.","No leverage constraints or execution risk beyond the stated caps."],
  "implementation":"R0047 (sizing.py) implements max(0,(b·p−q)/b·√p), matching the article's heuristic rather than standard Kelly. It contains no CV_edge, no Monte Carlo, no depth cap and no fractional-Kelly parameter.",
  "failure_modes":["Overbetting when p is estimated with error.","Full Kelly's volatility.","Ignoring correlated simultaneous bets."],
  "analyst_derived":["Multiplying Kelly by √p is a damping heuristic; it is not derived from Kelly criterion and does not price estimation risk in the way fractional Kelly or CV-based shrinkage would.","R0047 omits the CV_edge adjustment described in R0035, so the two sources disagree on the implemented rule."],
  "verification":"Standard Kelly is mathematically valid; the variants are author-defined heuristics with no primary-source backing in the corpus.",
  "confidence":"High for standard Kelly; low for the modified rules' justification.",
  "missing_evidence":["Derivation of √p damping.","Working Monte-Carlo CV_edge code.","Dedicated Kelly thread 2021050990942711849 is not preserved."],
  "related":["TC04","TC07","R0012","R0035","R0019","R0047"]
 },
 {
  "id":"TC09","name":"Graph-engineered multi-factor alpha model","purpose":"Represent relationships among assets/signals as a graph to build multi-factor alpha models.",
  "author_stated":[{"record":"R0006","date":"2026-07-24","claim":"Build a hedge-fund-grade multi-factor alpha model using graph engineering; includes agent skill files with rules such as Sharpe >1.5 in 3 of last 5 backtests, 2% position cap per signal, FOMC/earnings exclusions, and lessons-learned memory."}],
  "primary_sources":[],
  "math":"No formal specification is present in the accessible text; the record contains narrative and configuration-like rules rather than equations or a graph construction algorithm.",
  "assumptions":["Graph edges encode economically meaningful relations.","Backtest rules prevent overfitting."],
  "implementation":"No repository implementing the graph-engineered alpha model was found. R0006 contains illustrative agent-rule text, not runnable code.",
  "failure_modes":["Unspecified graph construction makes the method irreproducible.","Rule sets can overfit historical episodes."],
  "analyst_derived":["This card deliberately records absence of detail. No equations, node/edge definitions, estimation procedure, or results were recovered; the method cannot be independently verified from available sources."],
  "verification":"Not verifiable; source is a single attributed mirror (tier B).",
  "confidence":"Low.",
  "missing_evidence":["Full article code blocks (often rendered as images).","Any implementation or backtest output."],
  "related":["TC10","R0006"]
 },
 {
  "id":"TC10","name":"Agentic quant research loops and swarms","purpose":"Automate signal research, verification, execution and memory updates with loops of AI agents.",
  "author_stated":[
   {"record":"R0011","date":"2026-06-22","claim":"Loops prompt the model, verify output and iterate; data→signals→verification→execution→risk→lessons written back to memory."},
   {"record":"R0010","date":"2026-07-11","claim":"A swarm of AI agents replaces an entire quant research team."},
   {"record":"R0001","date":"2026-11-30","claim":"A 24/7 Grok Bot trading team researches, backtests and trades autonomously."}],
  "primary_sources":[],
  "math":"Not specified; architectural description only (feedback loop with memory write-back).",
  "assumptions":["Agent verification is reliable.","Automated execution is authorised and risk-limited."],
  "implementation":"No runnable loop/swarm repository was found. R0011 contains illustrative skill-file rules; R0014/R0041 are unrelated to loops.",
  "failure_modes":["Error amplification across unsupervised loops.","Prompt-injection or tool misuse.","Unbounded live trading without human risk controls."],
  "analyst_derived":["No independent evidence of autonomous profitability exists in the corpus. R0019 flags monetisation and unsupervised live-wallet risk elsewhere in the same material."],
  "verification":"Concept recorded; no technical verification possible.",
  "confidence":"Low.",
  "missing_evidence":["Runnable agent code, logs, risk controls and audited results."],
  "related":["TC09","R0011","R0010","R0001","R0019"]
 },
]


def main() -> int:
    CARDS.mkdir(exist_ok=True)
    extra_file = ROOT / "data" / "cards_extra.json"
    extra = json.loads(extra_file.read_text(encoding="utf-8")) if extra_file.exists() else []
    index = []
    for c in DATA + extra:
        c["generated_at"] = datetime.now(timezone.utc).isoformat(timespec="seconds")
        p = CARDS / f"{c['id']}.json"
        p.write_text(json.dumps(c, ensure_ascii=False, indent=2), encoding="utf-8")
        ids = {x["record"] for k in ("author_stated", "primary_sources") for x in c.get(k, [])}
        for field in ("implementation", "analyst_derived", "verification", "failure_modes", "related", "missing_evidence"):
            ids |= set(re.findall(r"R\d{4}", str(c.get(field, ""))))
        index.append({"id": c["id"], "name": c["name"], "file": p.name, "records": sorted(ids)})
    (CARDS / "index.json").write_text(json.dumps(index, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Wrote {len(DATA) + len(extra)} cards and {CARDS.joinpath('index.json').relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
