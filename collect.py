#!/usr/bin/env python3
"""Collect permitted, publicly accessible sources for @RohOnChain research.

HARD RULE: this script never requests x.com, twitter.com, t.co, or any X
subdomain. It only fetches third-party mirrors, public search-result pages,
public repositories/documents, and URLs explicitly placed in the manifest.

Raw responses are preserved byte-for-byte under data/raw/. Parsed, normalized
records are written to data/extracted/records.json for research_kb.py to ingest.
Standard library only. No API keys, no paid services.
"""
from __future__ import annotations

import argparse
import hashlib
import html
import json
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent
RAW = ROOT / "data" / "raw"
EXTRACTED = ROOT / "data" / "extracted"
UA = "RohOnChain-PublicResearch/1.0 (educational; no X API; no automation of X)"

BLOCKED_HOSTS = ("x.com", "twitter.com", "t.co", "twimg.com")
# twimg.com is only ever recorded as media metadata; never fetched.

THREADNAV_AUTHOR = "https://threadnavigator.com/author/rohonchain/"
GITHUB_FILES = [
    "https://raw.githubusercontent.com/jackson-video-resources/markov-hedge-fund-method/main/README.md",
    "https://raw.githubusercontent.com/jackson-video-resources/markov-hedge-fund-method/main/markov-hedge-fund-method.md",
    "https://raw.githubusercontent.com/jackson-video-resources/markov-hedge-fund-method/main/skills/regime/SKILL.md",
    "https://raw.githubusercontent.com/jackson-video-resources/markov-hedge-fund-method/main/pine-script/markov-hedge-fund-method.pine",
    "https://raw.githubusercontent.com/glady-dqi/rohonchain-strategy/main/README.md",
    "https://raw.githubusercontent.com/glady-dqi/rohonchain-strategy/main/ROADMAP.md",
    "https://raw.githubusercontent.com/loadxf/quant/main/docs/rohonchain-review.md",
]
ARXIV = [
    "https://arxiv.org/abs/2508.03474",
    "https://arxiv.org/abs/1606.02825",
]
SEARCH_QUERIES = [
    '"RohOnChain"',
    'site:x.com/RohOnChain/status "Kelly"',
    '"RohOnChain" "weather" Hermes',
    '"RohOnChain" "50 weak signals"',
    '"RohOnChain" "12-step" quant',
    '"RohOnChain" "game theory"',
    '"RohOnChain" graph engineering alpha model',
    '"RohOnChain" "self-improving" agents',
    '"RohOnChain" "candlestick" AI',
    '"RohOnChain" "REA" reverse engineering TradingView',
    '"RohOnChain" "Fable 5.2"',
    '"RohOnChain" "GPT-6 Astra"',
    '"RohOnChain" "Zero One Systems"',
]

# --------------------------------------------------------------------------
# safety
# --------------------------------------------------------------------------


def is_permitted(url: str) -> tuple[bool, str]:
    try:
        p = urllib.parse.urlparse(url)
    except Exception as exc:  # noqa: BLE001
        return False, f"unparseable URL: {exc}"
    if p.scheme not in ("http", "https"):
        return False, f"unsupported scheme: {p.scheme}"
    host = (p.hostname or "").lower()
    if not host:
        return False, "missing hostname"
    for blocked in BLOCKED_HOSTS:
        if host == blocked or host.endswith("." + blocked):
            return False, f"blocked X-family host: {host}"
    return True, ""


# --------------------------------------------------------------------------
# fetching + raw preservation
# --------------------------------------------------------------------------


def utcnow() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def fetch(url: str, timeout: int = 30, delay: float = 0.4) -> dict:
    ok, reason = is_permitted(url)
    if not ok:
        return {"url": url, "ok": False, "error": f"BLOCKED: {reason}", "fetched_at": utcnow()}
    if delay:
        time.sleep(delay)
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept-Language": "en-US,en"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            body = resp.read()
            final = resp.geturl()
            status = getattr(resp, "status", 200)
    except urllib.error.HTTPError as exc:
        body = exc.read() or b""
        final = url
        status = exc.code
    except Exception as exc:  # noqa: BLE001
        return {"url": url, "ok": False, "error": f"{type(exc).__name__}: {exc}", "fetched_at": utcnow()}

    digest = hashlib.sha256(url.encode("utf-8")).hexdigest()[:20]
    suffix = ".html" if "html" in (final or "") or url.endswith("/") else ".txt"
    path = RAW / f"{digest}{suffix}"
    RAW.mkdir(parents=True, exist_ok=True)
    path.write_bytes(body)
    meta = {
        "url": url,
        "final_url": final,
        "http_status": status,
        "bytes": len(body),
        "raw_file": str(path.relative_to(ROOT)).replace("\\", "/"),
        "raw_sha256": hashlib.sha256(body).hexdigest(),
        "fetched_at": utcnow(),
        "method": "direct HTTP GET; permitted public source; no X host contacted",
        "ok": 200 <= status < 300,
    }
    (RAW / f"{digest}.meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")
    return meta


# --------------------------------------------------------------------------
# extraction helpers
# --------------------------------------------------------------------------


def strip_tags(fragment: str) -> str:
    fragment = re.sub(r"(?is)<(script|style|noscript).*?</\1>", " ", fragment)
    fragment = re.sub(r"(?s)<br\s*/?>", "\n", fragment)
    fragment = re.sub(r"(?s)</(p|div|h[1-6]|li|pre|blockquote)>", "\n", fragment)
    fragment = re.sub(r"(?s)<[^>]+>", "", fragment)
    fragment = html.unescape(fragment)
    fragment = fragment.replace("\u00a0", " ")
    lines = [re.sub(r"[ \t]+", " ", ln).strip() for ln in fragment.splitlines()]
    return "\n".join(ln for ln in lines if ln).strip()


def norm_date(raw: str | None) -> tuple[str | None, str]:
    if not raw:
        return None, "unknown"
    raw = raw.strip()
    m = re.match(r"^(\d{4})-(\d{2})-(\d{2})", raw)
    if m:
        return "-".join(m.groups()), "day"
    for fmt in ("%b %d, %Y", "%B %d, %Y", "%d %b %Y", "%d %B %Y"):
        try:
            d = datetime.strptime(raw, fmt)
            return d.strftime("%Y-%m-%d"), "day"
        except ValueError:
            pass
    m = re.match(r"^(\d{4})-(\d{2})$", raw)
    if m:
        return raw, "month"
    m = re.match(r"^(\d{4})$", raw)
    if m:
        return raw, "year"
    return raw, "unknown"


def first_heading(text: str) -> str | None:
    for line in text.splitlines():
        if line.startswith("# "):
            return line[2:].strip()
    return None


def canonical(url: str) -> str:
    p = urllib.parse.urlparse(url)
    host = (p.hostname or "").lower()
    if host.startswith("www."):
        host = host[4:]
    path = p.path.rstrip("/") or "/"
    if host in ("github.com", "raw.githubusercontent.com"):
        q = ""
    else:
        q = ""
    return urllib.parse.urlunparse((p.scheme.lower(), host, path, "", q, ""))


def make_record(url: str, source_type: str, title: str | None, text: str,
                *, author: str = "Roan", handle: str = "@RohOnChain",
                date_raw: str | None = None, topics: list[str] | None = None,
                original_post_url: str | None = None, media: list[str] | None = None,
                notes: str = "", verification: str = "mirror_verbatim") -> dict:
    date, precision = norm_date(date_raw)
    text = text.strip()
    return {
        "canonical_url": canonical(url),
        "source_urls": [url],
        "source_type": source_type,
        "title": (title or "").strip() or None,
        "author": author,
        "handle": handle,
        "date_published": date,
        "date_precision": precision,
        "collected_at": utcnow(),
        "retrieval_notes": notes,
        "verification_status": verification,
        "topics": topics or [],
        "original_post_url": original_post_url,
        "media_urls": media or [],
        "text": text,
        "content_hash": hashlib.sha256(re.sub(r"\s+", " ", text).strip().encode("utf-8")).hexdigest(),
    }


# --------------------------------------------------------------------------
# source-specific parsers
# --------------------------------------------------------------------------


def parse_threadnavigator_index(html_text: str) -> list[dict]:
    out = []
    # Each card: <a class="card ..." href="/thread/ID/"> ... <p ...>desc</p> ... <span>Date</span>
    for m in re.finditer(r'<a class="card[^"]*" href="(/thread/(\d+)/)">(.*?)</a>', html_text, re.S):
        href, tid, block = m.group(1), m.group(2), m.group(3)
        pm = re.search(r"<p[^>]*>(.*?)</p>", block, re.S)
        desc = strip_tags(pm.group(1)) if pm else ""
        dm = re.search(r"<span>([A-Z][a-z]{2} \d{1,2}, \d{4})</span>", block)
        date = dm.group(1) if dm else None
        bm = re.findall(r'badge badge-sm badge-ghost opacity-70">([^<]+)</span>', block)
        topics = [html.unescape(b).strip() for b in bm]
        out.append({
            "thread_id": tid,
            "url": urllib.parse.urljoin(THREADNAV_AUTHOR, href),
            "description": desc,
            "date_raw": date,
            "topics": topics,
        })
    return out


def parse_threadnavigator_thread(html_text: str, url: str) -> dict | None:
    hm = re.search(r"<h1[^>]*>(.*?)</h1>", html_text, re.S)
    title = strip_tags(hm.group(1)) if hm else None
    dm = re.search(r'"datePublished"\s*:\s*"([^"]+)"', html_text)
    date_raw = dm.group(1) if dm else None
    # Two markup variants exist on the mirror:
    #  <div id="post-N" data-tweet-index="N">...</div>  (regular threads)
    #  <div class="... " id="post-N" data-tweet-index="N">...</div> (article-style)
    # Slice between consecutive post markers so nested divs are handled.
    marks = [(int(m.group(1)), m.start()) for m in re.finditer(r'id="post-(\d+)"', html_text)]
    # Include each whole opening <div> so strip_tags removes its attributes.
    adjusted = []
    for idx, start in marks:
        tag_start = html_text.rfind("<div", 0, start)
        adjusted.append((idx, tag_start if tag_start != -1 and 0 <= start - tag_start < 400 else start))
    posts = []
    for k, (idx, start) in enumerate(adjusted):
        end = adjusted[k + 1][1] if k + 1 < len(adjusted) else len(html_text)
        chunk = html_text[start:end]
        # Drop trailing page furniture on the final post.
        for cut in ("<footer", "thread-related-content", "<aside", "id=\"comments\""):
            ci = chunk.find(cut)
            if ci > 0:
                chunk = chunk[:ci]
        txt = strip_tags(chunk)
        # Remove the "N" post-number gutter that the mirror injects.
        txt = re.sub(r"^\s*\d+\s*\n", "", txt).strip()
        if txt:
            posts.append((idx, txt))
    posts.sort()
    if not posts:
        return None
    text = "\n\n".join(f"[post {idx}] {txt}" for idx, txt in posts)
    media = sorted(set(re.findall(r"https://pbs\.twimg\.com/media/[A-Za-z0-9_\-]+", html_text)))
    tid = re.search(r"/thread/(\d+)/", url)
    post_url = f"https://x.com/RohOnChain/status/{tid.group(1)}" if tid else None
    topics = []
    tm = re.search(r'<div class="flex flex-wrap gap-1\.5 mb-3">(.*?)</div>', html_text, re.S)
    if tm:
        topics = [html.unescape(t).strip() for t in re.findall(r'badge badge-sm badge-ghost opacity-70">([^<]+)</span>', tm.group(1))]
    return make_record(
        url, "thread_mirror", title, text,
        date_raw=date_raw, topics=topics,
        original_post_url=post_url, media=media,
        notes=("Fetched from ThreadNavigator, a public third-party thread mirror. "
               "Text is the mirror's rendering of X posts, preserved in [post N] order. "
               "X itself was never contacted; original post URL recorded as metadata only. "
               "Mirror may omit deleted/media-only tweets."),
    )


def parse_ddg(html_text: str, query: str, url: str) -> list[dict]:
    out = []
    for block in re.findall(r'<div class="result results_links[^"]*".*?(?=<div class="result results_links|<div class="nav-link|$)', html_text, re.S):
        am = re.search(r'class="result__a"[^>]*href="([^"]+)"[^>]*>(.*?)</a>', block, re.S)
        sm = re.search(r'class="result__snippet"[^>]*>(.*?)</a>', block, re.S)
        if not am:
            continue
        href = html.unescape(am.group(1))
        if href.startswith("//duckduckgo.com/l/"):
            qs = urllib.parse.parse_qs(urllib.parse.urlparse("https:" + href).query)
            href = qs.get("uddg", [href])[0]
        title = strip_tags(am.group(2))
        snippet = strip_tags(sm.group(1)) if sm else ""
        out.append(make_record(
            url + "#q=" + urllib.parse.quote(query), "search_snippet", title,
            f"Query: {query}\nResult title: {title}\nResult URL: {href}\nSnippet: {snippet}",
            author="DuckDuckGo indexed result", handle="",
            date_raw=None, topics=["search result"], original_post_url=href if "x.com" in href else None,
            notes=("Public DuckDuckGo HTML search-result snippet. Search-engine indexed text, "
                   "NOT a verbatim preserved post. Use only as a discovery clue / unverified claim."),
            verification="search_snippet_unverified",
        ))
    return out


def parse_arxiv(html_text: str, url: str) -> dict | None:
    tm = re.search(r'<h1 class="title mathjax">(.*?)</h1>', html_text, re.S)
    am = re.search(r'<blockquote class="abstract mathjax">(.*?)</blockquote>', html_text, re.S)
    if not am:
        return None
    title = strip_tags(tm.group(1)).replace("Title:", "").strip() if tm else url
    abstract = strip_tags(am.group(1)).replace("Abstract:", "").strip()
    dm = re.search(r'<div class="dateline">(.*?)</div>', html_text, re.S)
    dateline = strip_tags(dm.group(1)) if dm else ""
    submission = re.search(r"Submitted on (\d{1,2} [A-Z][a-z]{2} \d{4})", dateline)
    return make_record(
        url, "public_paper", title, abstract,
        author="arXiv (public paper)", handle="",
        date_raw=submission.group(1) if submission else None,
        topics=["primary source", "academic"],
        notes="Public arXiv abstract, fetched directly. Used to verify claims made in secondary material.",
        verification="primary_source",
    )


def parse_plain(text: str, url: str, source_type: str, notes: str) -> dict:
    return make_record(
        url, source_type, first_heading(text), text,
        author="GitHub public repository" if "github" in url else "Public document", handle="",
        topics=["code" if "github" in url else "document"],
        notes=notes,
        verification="public_document",
    )


# --------------------------------------------------------------------------
# orchestration
# --------------------------------------------------------------------------


def collect(args) -> dict:
    EXTRACTED.mkdir(parents=True, exist_ok=True)
    records: list[dict] = []
    log: list[str] = []

    # 1. ThreadNavigator author index -> thread list
    idx = fetch(THREADNAV_AUTHOR, args.timeout, args.delay)
    threads: list[dict] = []
    if idx.get("ok"):
        raw_path = ROOT / idx["raw_file"]
        threads = parse_threadnavigator_index(raw_path.read_text(encoding="utf-8", errors="replace"))
        # page 2
        p2 = fetch(THREADNAV_AUTHOR + "?page=2", args.timeout, args.delay)
        if p2.get("ok"):
            threads += parse_threadnavigator_index((ROOT / p2["raw_file"]).read_text(encoding="utf-8", errors="replace"))
    seen_t = set()
    threads = [t for t in threads if not (t["thread_id"] in seen_t or seen_t.add(t["thread_id"]))]
    log.append(f"ThreadNavigator index: {len(threads)} unique threads discovered")

    for t in threads:
        r = fetch(t["url"], args.timeout, args.delay)
        if not r.get("ok"):
            log.append(f"SKIP {t['url']}: {r.get('error') or r.get('http_status')}")
            continue
        rec = parse_threadnavigator_thread((ROOT / r["raw_file"]).read_text(encoding="utf-8", errors="replace"), t["url"])
        if not rec:
            log.append(f"NO POSTS {t['url']}")
            continue
        rec["topics"] = t["topics"] or rec["topics"]
        rec["date_published"], rec["date_precision"] = norm_date(t["date_raw"] or rec["date_published"])
        records.append(rec)
    log.append(f"ThreadNavigator threads parsed: {sum(1 for r in records if r['source_type']=='thread_mirror')}")

    # 2. GitHub / public docs
    for url in GITHUB_FILES:
        r = fetch(url, args.timeout, args.delay)
        if not r.get("ok"):
            log.append(f"SKIP {url}: {r.get('error') or r.get('http_status')}")
            continue
        text = (ROOT / r["raw_file"]).read_text(encoding="utf-8", errors="replace")
        records.append(parse_plain(text, url, "github_document",
            "Public GitHub raw file, fetched directly. Third-party implementation or documentation; "
            "attribution to @RohOnChain is the repo author's claim, not independently verified."))

    # 3. arXiv primary sources
    for url in ARXIV:
        r = fetch(url, args.timeout, args.delay)
        if not r.get("ok"):
            log.append(f"SKIP {url}: {r.get('error') or r.get('http_status')}")
            continue
        rec = parse_arxiv((ROOT / r["raw_file"]).read_text(encoding="utf-8", errors="replace"), url)
        if rec:
            records.append(rec)

    # 4. Search-result discovery (snippets, explicitly unverified)
    for q in SEARCH_QUERIES:
        url = "https://html.duckduckgo.com/html/?q=" + urllib.parse.quote(q)
        r = fetch(url, args.timeout, args.delay)
        if not r.get("ok"):
            log.append(f"SKIP search '{q}': {r.get('error') or r.get('http_status')}")
            continue
        found = parse_ddg((ROOT / r["raw_file"]).read_text(encoding="utf-8", errors="replace"), q, url)
        records.extend(found)
        log.append(f"search '{q}': {len(found)} snippets")

    out = EXTRACTED / "records.json"
    out.write_text(json.dumps(records, ensure_ascii=False, indent=2), encoding="utf-8")
    log.append(f"Wrote {len(records)} normalized records to {out.relative_to(ROOT)}")
    return {"records": records, "log": log}


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--timeout", type=int, default=30)
    ap.add_argument("--delay", type=float, default=0.4, help="seconds between HTTP requests")
    args = ap.parse_args()
    result = collect(args)
    for line in result["log"]:
        print(line)
    return 0


if __name__ == "__main__":
    sys.exit(main())
