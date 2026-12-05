#!/usr/bin/env python3
"""Derive structured archive artifacts from the preserved KB without new scraping.

Generates: data/media.jsonl, data/resources.jsonl, data/search_log.jsonl,
data/gaps.jsonl, and coverage_report.md / timeline.md / topic_map.md /
important_posts.md / important_threads.md / technical_methods.md /
claims_and_verification.md / repositories_and_resources.md / contradictions.md /
profile.md / executive_summary.md / images_and_charts.md / videos_and_audio.md.
All outputs are derivations of existing records; no media is downloaded or viewed.
"""
from __future__ import annotations

import json
import re
import sqlite3
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DB = ROOT / "data" / "kb.sqlite3"
DATA = ROOT / "data"


def recs() -> list[dict]:
    con = sqlite3.connect(DB)
    con.row_factory = sqlite3.Row
    out = [dict(r) for r in con.execute("SELECT * FROM records WHERE superseded=0 ORDER BY id")]
    con.close()
    return out


def write_jsonl(name: str, rows: list[dict]) -> None:
    (DATA / name).write_text("\n".join(json.dumps(r, ensure_ascii=False) for r in rows) + "\n", encoding="utf-8")


def build_media(rows: list[dict]) -> list[dict]:
    out = []
    for r in rows:
        for url in json.loads(r["media_urls"] or "[]"):
            ext = ".png" if url.lower().endswith(".png") else ".jpg"
            out.append({
                "id": f"M{len(out)+1:04d}", "record_id": r["id"],
                "associated_url": r["canonical_url"],
                "post_url": r["original_post_url"],
                "media_url": url,
                "media_type": "image" if ext in (".png", ".jpg") else "unknown",
                "evidence_tier": r["evidence_tier"],
                "access": "reference_only_not_fetched",
                "inspected": False,
                "extraction": "none",
                "note": "twimg.com is on the hard blocklist; no image was downloaded, opened, or transcribed.",
            })
    return out


RESOURCE_RE = re.compile(r"https?://(?:github\.com|raw\.githubusercontent\.com|arxiv\.org|docs\.polymarket\.com|hmmlearn\.readthedocs\.io|huggingface\.co|polygondotio|quantpilot\.com|quantgpt\.co|kimi\.com|grok\.com)[^\s)\]\"']*", re.I)


def build_resources(rows: list[dict]) -> list[dict]:
    found: dict[str, dict] = {}
    for r in rows:
        for url in set(RESOURCE_RE.findall(r["text"] or "")):
            url = url.rstrip(".,;")
            if url not in found:
                if "arxiv.org" in url:
                    kind = "paper"
                elif "github" in url:
                    kind = "repository_or_file"
                elif "docs." in url or "readthedocs" in url:
                    kind = "documentation"
                else:
                    kind = "tool_or_site"
                found[url] = {"id": f"X{len(found)+1:04d}", "url": url, "kind": kind,
                              "first_record": r["id"], "records": [r["id"]], "examined": url in {x["canonical_url"] for x in rows}}
            elif r["id"] not in found[url]["records"]:
                found[url]["records"].append(r["id"])
    return list(found.values())


SEARCH_LOG = [
    {"id": "Q001", "date": "2026-12-05", "tool": "DuckDuckGo HTML via webfetch", "query": '"RohOnChain"', "result": "profile, mirrors, repos, 24vids, twstalker snippets", "status": "ok"},
    {"id": "Q002", "date": "2026-12-05", "tool": "DuckDuckGo HTML via webfetch", "query": 'site:github.com "RohOnChain"', "result": "3 repos / docs", "status": "ok"},
    {"id": "Q003", "date": "2026-12-05", "tool": "collect.py direct DDG", "query": "13 configured queries", "result": "0 snippets (202 challenge page)", "status": "blocked_challenge"},
    {"id": "Q004", "date": "2026-12-05", "tool": "webfetch", "query": "threadnavigator author pages 1-2 + page 3", "result": "12 thread IDs; page 3 HTTP 404", "status": "partial"},
    {"id": "Q005", "date": "2026-12-05", "tool": "webfetch", "query": "rattibha /recent, /reads, /likes", "result": "same 10 IDs on all three; counter 26", "status": "ok"},
    {"id": "Q006", "date": "2026-12-05", "tool": "webfetch", "query": "rattibha thread IDs 2052043443766194272, 2043705219566162052, 2090443377556996209, 2097303933081489605, 2049153122027900948", "result": "5 full articles recovered", "status": "ok"},
    {"id": "Q007", "date": "2026-12-05", "tool": "webfetch", "query": "rattibha IDs 2021050990942711849, 2046219882547777545, 2018041418573623617, 2019493446889927065", "result": "HTTP 404 for all four", "status": "not_found"},
    {"id": "Q008", "date": "2026-12-05", "tool": "DuckDuckGo HTML via webfetch", "query": "Kelly / Hermes / 12-step follow-up searches", "result": "CAPTCHA challenge; not bypassed", "status": "blocked_captcha"},
    {"id": "Q009", "date": "2026-12-05", "tool": "Mojeek via webfetch", "query": '"RohOnChain" "12-step" and post ID', "result": "JS challenge / HTTP 403; not bypassed", "status": "blocked"},
    {"id": "Q010", "date": "2026-12-05", "tool": "GitHub API + raw.githubusercontent", "query": "repo trees, commit dates, 10 source files, arXiv HTML full texts, hmmlearn docs", "result": "13 verification records", "status": "ok"},
]


def main() -> int:
    rows = recs()
    media = build_media(rows)
    resources = build_resources(rows)
    gaps = [json.loads(l) for l in (DATA / "gap_dispositions.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
    write_jsonl("media.jsonl", media)
    write_jsonl("resources.jsonl", resources)
    write_jsonl("search_log.jsonl", SEARCH_LOG)
    write_jsonl("gaps.jsonl", gaps)

    by_type = Counter(r["source_type"] for r in rows)
    by_tier = Counter(r["evidence_tier"] for r in rows)
    dated = sorted(r["date_published"] for r in rows if r["date_published"])
    posts = sorted({u.lower() for r in rows if (u := r["original_post_url"]) and "/status/" in u})
    coverage = f"""# Coverage matrix and honesty statement — @RohOnChain

Generated 2026-12-05 from `data/kb.sqlite3`. Target: `account:rohonchain`,
stable ID `T-2a3de4b6e152`, namespace `C:\\xapi`.
{len(rows)} unique active records; no superseded rows; {len(posts)} distinct X status URLs recorded as metadata only.

| Category | Investigated | Records found | Examined | Complete text | Inaccessible/incomplete |
|---|---|---:|---:|---:|---:|
| Account/profile metadata | Yes (mirrors + snippets) | 4 | 4 | 0 full profile | All X-native fields absent; conflicts preserved (OBS001-OBS004) |
| Posts / threads | Yes | {by_type['thread_mirror']+by_type['rattibha_mirror']} | {by_type['thread_mirror']+by_type['rattibha_mirror']} | 15 full prose, 2 partial/index, 1 teaser | 12-step body; 6 named threads (HTTP 404); replies/quotes never mirrored |
| Conversations / replies / parent posts | Checked via mirror markup | 0 | 0 | 0 | Not exposed by permitted mirrors; no X access |
| External resources | Yes | {len(resources)} URLs | see resources.jsonl | — | Some tool/docs sites unverified |
| Images / charts / screenshots | Referenced, not downloaded | {len(media)} media refs | **0 inspected** | 0 | All on twimg.com blocklist; see images_and_charts.md |
| Video / audio | Detected via search snippets (24vids, videos) | 0 accessible | **0 examined** | 0 | No authorized playback; see videos_and_audio.md |
| Search snippets | Yes | {by_type['search_snippet']} | {by_type['search_snippet']} | snippets only | DDG/Mojeek now challenge/403 |

Evidence tiers: A={by_tier['A']}, B={by_tier['B']}, C={by_tier['C']}, D={by_tier['D']}.
Date range of all technical sources: {dated[0]} to {dated[-1]}. Account-attributed content:
2026-02-09 to 2026-11-30. January 2026 historical with no records. December 2026 observed
only through 2026-12-05; no claim about later dates.

**No completeness score is reported.** A profile with ~5,000 reported posts cannot be
covered by 21 metadata URLs and 15 full mirrored articles. See `data/gaps.jsonl`.
"""
    (ROOT / "coverage_report.md").write_text(coverage, encoding="utf-8")

    threads = [r for r in rows if r["source_type"] in ("thread_mirror", "rattibha_mirror")]
    timeline = "# Timeline (mirror-provided dates, ISO)\n\n" + "\n".join(
        f"- {r['date_published'] or 'undated'} — [{r['id']}] {r['title'] or '(untitled)'} — {r['canonical_url']}"
        for r in sorted(threads, key=lambda x: x["date_published"] or "")) + "\n"
    (ROOT / "timeline.md").write_text(timeline, encoding="utf-8")

    topics = Counter(t for r in rows for t in json.loads(r["topics"] or "[]"))
    topic_map = "# Topic map\n\n" + "\n".join(f"- {t}: {n} records" for t, n in topics.most_common()) + "\n\nSee `data/analysis.md`, `cards/`, and `data/summaries.jsonl` for source-linked interpretation.\n"
    (ROOT / "topic_map.md").write_text(topic_map, encoding="utf-8")

    posts_md = "# Important posts and threads\n\n" + "\n".join(
        f"- [{r['id']}] {r['title'] or '(untitled)'} ({r['date_published'] or 'undated'}, tier {r['evidence_tier']}) — {r['canonical_url']}"
        for r in threads) + "\n"
    (ROOT / "important_posts.md").write_text(posts_md.replace("Important posts and threads", "Important posts", 1), encoding="utf-8")
    (ROOT / "important_threads.md").write_text("# Important threads\n\nLong-form threads are the dominant source type. See `important_posts.md` and `timeline.md`; full text is in the KB records listed there.\n", encoding="utf-8")

    (ROOT / "technical_methods.md").write_text("# Technical methods\n\n14 source-linked cards in `cards/` (TC01–TC14). Render with `py cards.py show <id>`.\n", encoding="utf-8")
    (ROOT / "claims_and_verification.md").write_text("# Claims and verification\n\nSee `data/analysis.md` sections 6, 9 and 11; `data/summaries.jsonl` (S035–S058); `data/verification/mutual_exclusion.md`.\n", encoding="utf-8")
    (ROOT / "repositories_and_resources.md").write_text("# Repositories and resources\n\nMachine-readable list: `data/resources.jsonl`. Key repositories: jackson-video-resources/markov-hedge-fund-method, glady-dqi/rohonchain-strategy, loadxf/quant.\n", encoding="utf-8")
    (ROOT / "contradictions.md").write_text("# Contradictions\n\nNine preserved observations: `data/observations.jsonl`. Summary in `data/analysis.md` sections 7 and 10.\n", encoding="utf-8")

    (ROOT / "images_and_charts.md").write_text(
        f"""# Images and charts\n\n{len(media)} media references were preserved from mirror HTML/JSON metadata.\n**None were downloaded, opened, transcribed, or analysed.** `pbs.twimg.com` is on the\ncollector's hard blocklist; no X CDN request was made.\n\nImages that the mirror text marks as containing equations, code, prompts or examples:\n- R0051 neural networks: structure, MSE, expanded squared loss, RNN hidden state, PyTorch LSTM, training loop, walk-forward code.\n- R0052 Trillion Dollar Equation: Black-Scholes PDE and four figure images.\n- R0053 Grok desk: six-bot diagram, system prompts, watchlist format, morning-brief example.\n- R0054 GPT-6 Astra: OU/Heston/five-factor equations, cluster-score figure, alert example, Python notifier code.\n- R0036/R0037/R0012: preview cards and 12-step teaser image.\n\nNo chart claim is treated as verified. User-supplied screenshots/OCR are needed.\nSee `data/media.jsonl`.\n""", encoding="utf-8")

    (ROOT / "videos_and_audio.md").write_text(
        """# Video and audio\n\nSearch snippets referenced a 24vids channel with a reported 64,764 subscribers and\nRattibha video-download features. **No video or audio was accessed, played, transcribed,\nor inspected.** Only metadata/snippet references exist (R0028, mirror page footers).\nNo duration, scene, timestamp or spoken claim can be reported. User-supplied authorized\nmedia would be required; add it via `import-file` with `--type media_reference`.\n""", encoding="utf-8")

    (ROOT / "profile.md").write_text(
        """# Profile — @RohOnChain (public-source only)\n\nDisplay name "Roan"; self-described backend developer working on quant systems,\nAI agents and prediction markets. No X-native profile was accessed.\n\nObserved metadata is conflicting and preserved, not resolved:\n- Creation: ~September 2025 (R0019, R0022) vs "Joined Nov 2026" (R0036).\n- Followers: ~56K (R0019, mid-2026) vs 88K (R0027) vs 0 (mirror default, R0036).\n- Posts: 5,745 (R0022) / 5K (R0027) / 0 (mirror default).\n- Threads: 12 indexed by ThreadNavigator (R0024) vs counter 26 on Rattibha (R0036/R0056).\n\nNo pinned posts, replies, quote posts, following list, or private data were obtained.\nSee `data/observations.jsonl` OBS001-OBS004.\n""", encoding="utf-8")

    (ROOT / "executive_summary.md").write_text(
        f"""# Executive summary — @RohOnChain\n\n{len(rows)} unique records from permitted public sources; 15 full article/thin-thread\ntexts, 2 arXiv abstracts + 2 full papers, 10 statically reviewed source files,\n7 GitHub documents, 12 search snippets, 9 conflicting observations.\n\nThe material is educational quant/agentic content with strong marketing language.\nVerified: headline arbitrage counts and the Bregman/Frank-Wolfe theorem against primary\npapers; mutual-exclusion helper is a confirmed semantic error in a third-party scaffold.\nUnverified: all profit claims, salary/course stories, model benchmarks, audited P&L.\nContradictions: Kelly sizing has three incompatible variants; Markov state indices\ndiffer between article and code; thread dates/counters conflict.\n\nNo X-native history, media, replies or videos were accessed. Coverage is partial.\nSee `coverage_report.md`, `data/analysis.md`, `data/next_round.md`.\n""", encoding="utf-8")

    print(f"Wrote media={len(media)}, resources={len(resources)}, search_log={len(SEARCH_LOG)}, gaps={len(gaps)}")


if __name__ == "__main__":
    raise SystemExit(main())
