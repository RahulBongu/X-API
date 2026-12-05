# Validation: `mutual_exclusion()` in glady-dqi/rohonchain-strategy

**Date:** 2026-12-05. **Method:** static read of preserved raw files only. No repository code was executed, installed, or imported.

## Question

Is `mutual_exclusion()` using `sum >= 1` intended behaviour, a confirmed semantic error, a likely defect needing more evidence, or indeterminate?

## Findings

`src/arbitrage/constraints.py` (KB record R0042) contains:

```python
def mutual_exclusion(prefix_a, wins_a, prefix_b, wins_b):
    coeffs = {f"{prefix_a}_{o}": 1.0 for o in wins_a}
    coeffs.update({f"{prefix_b}_{o}": 1.0 for o in wins_b})
    return Constraint(coeffs=coeffs, rhs=1.0)  # sum <= 1  -> encoded later
```

`src/arbitrage/detect.py` (R0048) interprets **every** constraint as `lhs >= rhs`:

```python
if lhs < c.rhs - 1e-9:
    return True   # violates_constraints
```

There is no later encoding step: the complete GitHub tree is preserved in `data/verify/repo_trees.json`, and no other file transforms a `Constraint` before evaluation. The same helper file correctly encodes an upper bound elsewhere by negating coefficients (`Constraint(coeffs={k: -v ...}, rhs=-1.0)` for `sum <= 1`), showing the author knew the required convention.

## What the constraint permits vs requires

- **As implemented:** `Σ z(win_a) + Σ z(win_b) >= 1` — at least one of the listed high-win outcomes must be TRUE. It permits both teams to reach 5+ wins simultaneously, which the domain forbids, and it rejects valid states where neither does.
- **Intended condition:** `Σ z(win_a) + Σ z(win_b) <= 1`. The helper's own inline comment says `sum <= 1`; the author's article (R0012, post 49) states the Duke/Cornell constraint explicitly as `z(duke,5) + z(duke,6) + z(cornell,5) + z(cornell,6) ≤ 1`.
- `Z = {z ∈ {0,1}^I : Aᵀz ≥ b}` in R0012 and the primary paper R0039 requires upper bounds to be expressed with negated coefficients. The helper omits that negation.

## Classification

**Confirmed semantic error** relative to the helper's documented intent and the attributed article's stated constraint. Three independent in-corpus sources agree on the intent: the inline comment (R0042), the consumer's evaluation convention (R0048), and the article's explicit inequality (R0012). The root cause is a missing sign flip, not an ambiguity in the mathematical formulation.

## Scope and limits

- This is a finding about a **third-party scaffold**, not about any system the author actually operates. The repository is not owned by @RohOnChain; its README credits the framework but the implementation is the repository author's.
- No live trading, P&L, or deployment claim is evaluated here.
- Static review cannot establish runtime behaviour beyond the deterministic arithmetic shown above; no code was executed.
- Related scaffold gaps: README (R0017) lists `ip_oracle.py` and `barrier_fw.py`, but the preserved GitHub tree shows neither file exists. `frank_wolfe.py` (R0044) is a generic conditional-gradient sketch with an injected oracle, not a barrier-FW implementation.

## Sources

R0042 (`constraints.py`), R0048 (`detect.py`), R0012 (article, post 49), R0039 (primary paper), R0017/R0018 (repo README/ROADMAP), `data/verify/repo_trees.json`.
