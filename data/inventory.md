# Inventory audit

Generated: 2026-12-05T17:04:40+00:00
Database: `data/kb.sqlite3`. Retrieval dates present: 2026-12-05.

## 1. Source inventory

| Key | Value |
|---|---|
| github_document | 7 |
| official_doc | 2 |
| primary_paper_full | 2 |
| public_paper | 2 |
| rattibha_mirror | 10 |
| search_snippet | 12 |
| source_code | 10 |
| thread_mirror | 12 |

- **Total unique records:** 57 (superseded rows: 0).
- **Unique X status URLs recorded as metadata (not fetched):** 21.
- **All X-family URLs recorded:** 22 (includes profile URLs and case variants).
- **Full texts (>5,000 chars, all source types):** 23.
- **Partial/short texts (<=5,000 chars, non-snippet):** 22.
- **Search snippets:** 12.
- **Papers:** 2 abstract records + 2 full-text records.
- **Repositories represented:** 3 — glady-dqi/rohonchain-strategy, jackson-video-resources/markov-hedge-fund-method, loadxf/quant.
- **Source-code files read statically:** 10.

## 2. Evidence hierarchy

| Tier | Records |
|---|---|
| A | 4 |
| B | 18 |
| C | 19 |
| D | 16 |

Tier A = original/primary technical evidence; B = full third-party mirror of author-attributed content (attribution not authenticated); C = independent technical documentation/analysis/code; D = snippets, incomplete extracts, unclassified.

Recorded separately for every source: `verification_status`, `authenticity`, `completeness`, `date_certainty`, `retrieval_notes`, `collected_at`, `canonical_url`.

| Verification status | Records |
|---|---|
| mirror_verbatim | 18 |
| mirror_verbatim_incomplete | 1 |
| mirror_verbatim_partial | 3 |
| official_documentation | 2 |
| primary_source | 2 |
| primary_source_full | 2 |
| public_document | 7 |
| search_snippet_unverified | 12 |
| static_code_review | 10 |

| Completeness | Records |
|---|---|
| abstract | 2 |
| documented_extract | 2 |
| full | 17 |
| full_file | 10 |
| full_prose_images_missing | 4 |
| full_text_of_file | 7 |
| index_only | 1 |
| profile_header_only | 1 |
| snippet | 12 |
| teaser | 1 |

| Date certainty | Records |
|---|---|
| commit_unknown | 10 |
| day_conflict | 1 |
| mirror_day | 20 |
| publication_day | 4 |
| unknown | 22 |

## 3. Duplicates

- Distinct content hashes: 57 of 57; duplicate-content groups: 0.
- Distinct dedup keys: 57 of 57; duplicate-key groups: 0.
- No content duplication was found in the active corpus.

## 4. Coverage period (reconciled, exact ISO dates)

- All dated technical sources: **2016-06-09 to 2026-11-30** (includes primary papers from 2016 and 2025).
- Account-attributed content with dates: **2026-02-09 to 2026-11-30**.
- Earliest retrieved source date: 2016-06-09 (arXiv 1606.02825). Latest: 2026-11-30 (Grok Bot AI trading team).
- Month-by-month account content is represented only in: 2026-02, 2026-04, 2026-05, 2026-06, 2026-07, 2026-08, 2026-09, 2026-10, 2026-11. No records for 2026-01, 2026-03, 2026-12-01..05, or any date before 2026-02-09.
- Dates covered only by snippets or partial extracts: the X profile 'Joined September 2025' (R0022), the Rattibha profile header 'Joined Nov 2026' (R0036), and undated snippet counters (R0027, R0028). None establishes a publication date.
- 2026-01 is historical and has no records in any examined source. 2026-12 is the current month; the observation window ends **2026-12-05**, so later December dates had not occurred and are not claimed as observed.
- No X-native timestamps exist; every date above is mirror-provided, repository metadata, or publication metadata.

## 5. Conflicting observations (preserved, not resolved)

- **OBS001 — account creation date** (conflicting; resolution: unresolved).
  - `~September 2025` — Review says account created ~September 2025; DDG profile snippet says 'Joined September 2025'. [sources: R0019, R0022]
  - `November 2026` — Rattibha profile header says 'Joined Nov 2026'. [sources: R0036]
  - Analyst note: X was not contacted. Both observations preserved; neither adopted as authoritative.
- **OBS002 — follower count** (conflicting; resolution: unresolved).
  - `~56K (mid-2026)` — Third-party review dated 2026-07-19. [sources: R0019]
  - `88K (undated snapshot)` — TwStalker search snippet. [sources: R0027]
  - `0 Followers (Rattibha header)` — Rattibha profile counter, likely a mirror-default. [sources: R0036]
  - Analyst note: Different sources and unknown snapshot times; no single value supported.
- **OBS003 — thread count** (conflicting; resolution: unresolved).
  - `12 unrolled threads` — ThreadNavigator author page; collector fetched exactly 12 full threads. [sources: R0024, R0024]
  - `26 threads` — Rattibha profile counter. [sources: R0036]
  - Analyst note: Mirrors index different sets; neither is an X-native count.
- **OBS004 — post count** (conflicting; resolution: unresolved).
  - `5,745 posts` — DDG snippet of X profile. [sources: R0022]
  - `5K Tweets` — TwStalker search snippet. [sources: R0027]
  - `0 tweets` — Rattibha profile counter. [sources: R0036]
  - Analyst note: Approximate values and mirror defaults; preserved separately.
- **OBS005 — publication date of thread 2017314080395296995** (conflicting; resolution: unresolved).
  - `2026-02-09` — ThreadNavigator JSON-LD datePublished used as index date. [sources: R0012]
  - `2026-03-11` — Rattibha mirror metadata for the same original post ID. [sources: R0012]
  - Analyst note: Date filters use the ThreadNavigator value; the Rattibha value is preserved in this observation.
- **OBS006 — coverage period of preserved archive** (reconciled; resolution: scope_clarified).
  - `2016-06-09 to 2026-11-30 (all dated records)` — DB MIN/MAX over non-null date_published; includes two primary papers from 2016 and 2025. [sources: derived from DB metadata]
  - `2026-02-09 to 2026-11-30 (content attributed to the account)` — All dated mirror records attributed to @RohOnChain fall in this interval. [sources: R0012, R0001]
  - `December 2026 and January 2026: no records; unknown whether posts exist` — No mirrored items with dates in those months were obtained. [sources: derived from DB metadata]
  - Analyst note: The earlier 'gap' statement conflated primary-paper dates with account-content dates. Both ranges are now reported separately.
- **OBS007 — Markov state indexing** (conflicting; resolution: unresolved).
  - `State 0=Bull, 1=Bear, 2=Sideways` — Markov article prose labels state 0 Bull, state 1 Bear, state 2 Sideways. [sources: R0034]
  - `index 0=Bear, 1=Sideways, 2=Bull` — Companion SKILL.md and scripts/markov_regime.py use 0=Bear, 1=Sideways, 2=Bull. [sources: R0015, R0041]
  - Analyst note: A repo commit is titled 'Fix transition-matrix label↔data mismatch'. Do not assume article and code use the same mapping.
- **OBS008 — Rattibha thread inventory count** (conflicting; resolution: partially_resolved).
  - `26 threads (header counter)` — Rattibha profile and /recent page headers both display 26. [sources: R0036, R0056]
  - `10 thread IDs exposed in accessible index` — The /recent page and its JSON-LD ItemList contained exactly 10 URLs and titles on 2026-12-05. [sources: R0056]
  - Analyst note: The index was fetched and examined; 16 threads implied by the counter were not exposed. No content was inferred from the counter.
- **OBS009 — December 2026 coverage scope** (reconciled; resolution: scope_clarified).
  - `Observation window ends 2026-12-05; December dates after that had not occurred` — System date 2026-12-05; no claim about future December dates is possible. [sources: derived from DB metadata]
  - `No account-attributed records dated 2026-12-01..2026-12-05 were retrieved` — All mirror-provided dates in the corpus end 2026-11-30. [sources: derived from DB metadata]
  - `January 2026 is historical and has no records in any examined source` — No mirror index or thread in the corpus has a 2026-01 date. [sources: derived from DB metadata]
  - Analyst note: January is a historical gap; December is only partially observed (through 2026-12-05), not a fully observed or fully missing month.

## 6. What remains unknown

- Whether the conflicts reflect mirror errors, different snapshot times, or different metrics.
- Exact X-native publication times, replies, quote posts, deleted posts, and media content.
- The full 26-thread Rattibha index, short posts, and anything in Dec 2026 / Jan 2026.
- See `data/limitations.md` for inaccessible sources and `data/next_round.md` for the ranked missing-material list.
