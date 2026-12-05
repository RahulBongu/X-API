# Coverage, gaps, and retrieval limitations

**Retrieval dates:** 2026-12-05 (all records; see each record's `collected_at` and `data/raw/**/*.meta.json` / `data/verify/raw/**/*.meta.json`). **Corpus:** 57 unique records in `data/kb.sqlite3` (A=4, B=18, C=19, D=16). All earlier record IDs are preserved; the evidence-hierarchy migration added fields without deleting rows. Phase 8 added 6 records (R0051–R0056); Phase 10 added one official-documentation extract (R0057).

## What was actually accessed

- 12 full thread renderings from ThreadNavigator (`threadnavigator.com/author/rohonchain/`, pages 1–2).
- 10 records preserved from Rattibha via the web fetch tool: 7 full-prose articles (Markov chains, 50 weak signals, neural networks, Trillion Dollar Equation, Grok research desk, GPT-6 Astra, quant roadmap extract), 1 teaser (12-step methodology), and 2 partial profile/index records.
- 7 public GitHub raw files across three repositories (one of which is an independent critical review).
- 2 public arXiv abstract pages plus 2 full arXiv HTML texts with LaTeX equations preserved (R0038/R0039).
- 1 official hmmlearn API documentation page (R0040).
- 10 public source files read **statically** from two repositories (R0041–R0050); nothing was executed or installed.
- GitHub commit metadata for three repositories (`data/verify/commit_dates.json`).
- 1 partial Rattibha profile header (R0036) and 12 DuckDuckGo HTML search-result snippets obtained through the web fetch tool.
- Original X post URLs are recorded as **metadata only**. No X page was fetched.

## Hard access boundaries (by design)

- No X API key, no paid API, no scraping of X, no automation of X website interactions, no login bypass, no circumvention of platform controls.
- `collect.py` enforces a host blocklist for `x.com`, `twitter.com`, `t.co`, and `twimg.com` before any network request. Media URLs from mirrors are recorded, never downloaded.

## Inaccessible or incomplete sources

| Source | Reason | Consequence |
|---|---|---|
| `x.com/RohOnChain` and all `/status/` URLs | Not contacted by design | No native timestamps, no replies, no quote-posts, no deleted-post status, no media verification. |
| `en.rattibha.com/*` via direct scripted HTTP | Cloudflare "Just a moment..." challenge (HTTP 403) | Rattibha could only be read through the web fetch tool; only 3 of its 26 listed threads were preserved. |
| 24vids channel (`24vids.com/channel/rohonchain`) | Discovered via search only; video content not retrieved | Claims about "64,764 subscribers" remain unverified. |
| TwStalker profile | Search snippet only | Follower/tweet counts unverified. |
| Instagram `/popular/rohonchain/` | Search snippet only | Identity match to @RohOnChain not established. |
| "12-step methodology" thread 2042285940572635265 | Mirror exposed only teaser + preview image; linked article body absent | The 12 steps are **not** in the corpus; nothing should be inferred. |
| Kelly thread 2021050990942711849, Hermes weather thread 2046219882547777545, arbitrage thread 2018041418573623617, Proposition 4.1 thread 2019493446889927065 | Rattibha returned HTTP 404 for these IDs on 2026-12-05; X not contacted; DuckDuckGo subsequently served a bot challenge | Only second-hand descriptions in R0019/R0012 survive; dedicated threads remain unavailable. Partial Kelly statement recovered from R0051. |
| Image-only equations, prompts and code in R0051–R0054 | Mirror rendered them as images; images were never downloaded | Marked `[NOT PRESERVED BY MIRROR]`; methods cannot be reproduced from the text alone. |
| Code blocks inside mirrored articles | Mirror often renders code as images or omits it | Implementations in R0012/R0034/R0035 are described in prose but not fully recoverable; use the companion GitHub repo R0013–R0016 for actual code. |
| Images / preview cards / videos | Not downloaded (twimg media URLs recorded only) | Charts, screenshots, and any text embedded in images are unavailable to search. |
| Direct DuckDuckGo HTML fetches from the collector | Returned a 202 anomaly/challenge page with no results | Search-result records came from the web fetch tool instead; the collector logs 0 snippets for its 13 queries. |

## Missing periods and sampling bias

- Reconciled exact ranges: **2016-06-09 → 2026-11-30** for all dated technical sources; **2026-02-09 → 2026-11-30** for account-attributed content. These are different scopes and must not be conflated. Account content is represented only in February, April, May, June, July, August, September, October and November 2026.
- **2026-01 is historical and has no records** in any examined source. **2026-12 is the current month**: the observation window ends **2026-12-05**, so no claim is made about later December dates, and no account content for 2026-12-01..05 was retrieved.
- Dates supported only by snippets/partial metadata: "Joined September 2025" (R0022), "Joined Nov 2026" (R0036), and undated follower/thread counters (R0027, R0028, R0056). None is an X-native publication date.
- The account is reported at ~5,000 posts and 12–26 mirrored threads. **This corpus is a partial sample, not the entire account.** ThreadNavigator appears to index long articles preferentially; short posts, replies, and quote posts are essentially absent.
- Mirror dates disagree for thread 2017314080395296995 (2026-02-09 vs 2026-03-11). Conflicting creation dates, follower counts, post/thread counts and Markov state indices are preserved as separate observations in `data/observations.jsonl`; none was resolved by choosing a value.

## Verification limits

- `mirror_verbatim` means the text was preserved from a third-party mirror; it does **not** mean the claims in the text are true.
- `search_snippet_unverified` records are discovery clues only.
- `public_document` GitHub files are third-party artifacts; attribution to @RohOnChain is the repository authors' claim.
- Profit figures, salary/course stories, model benchmark numbers, accuracy claims, and testimonials in the corpus are **unverified** unless a primary source is also present (e.g. arXiv papers R0020/R0021).
- The independent review R0019 is an opinion source, stored separately in `data/summaries.jsonl` as claim S025, not as evidence of fact.

## Remaining work

1. Import user-supplied material (copied post text, exports, PDFs, URLs) with `import-file` to fill gaps — incremental and deduplicating.
2. Preserve the unmirrored threads listed above if the user can supply their text.
3. Verify or refute specific technical claims against primary papers beyond the two arXiv abstracts already stored.
4. If permitted sources emerge (e.g. an author-provided export), import and re-run `ask` tests.
5. No attempt should be made to log into X, use an X API, or bypass any platform control to close these gaps.
6. The ranked missing-material list is `data/next_round.md`; it identifies which items require user-supplied text/files and which may be obtained from permitted mirrors.

## Additional verification limitations (second round)

- Full primary text was obtained for only two papers. Other cited sources (MIT OCW material, Flashbots analysis, Hermes framework, Kronos repository) remain second-hand and are not primary records.
- Static code review found the `glady-dqi/rohonchain-strategy` repository is a scaffold with a mutual-exclusion sign defect (R0042/R0048) and no working projection or backtest. No code was executed, so runtime behaviour is unverified.
- Specific FW parameters quoted by the article (`α=0.9`, `ε₀=0.1`, `1e-6`) and its latency tables were not located in the primary papers.
- `py research_kb.py ask` now prints `NO EVIDENCE` for absent thread IDs/periods and `INSUFFICIENT EVIDENCE` when only snippets/teasers are retrieved, but it remains extractive: it does not independently validate claims beyond the cards in `cards/`.
- Static validation of the mutual-exclusion helper is documented in `data/verification/mutual_exclusion.md`: a **confirmed semantic error** in a third-party scaffold, with no bearing on the author's live systems (none were found).
- DuckDuckGo HTML search began returning a CAPTCHA challenge in this round. No challenge was bypassed; no new search snippets were created after that point.
