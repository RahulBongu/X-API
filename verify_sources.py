#!/usr/bin/env python3
"""Fetch primary technical evidence and public source code for claim verification.

Scope: public arXiv full text, official library/protocol documentation, and
public repository source files. Code is READ STATICALLY as text; nothing is
executed, installed, or imported. collect.is_permitted() is reused so X-family
hosts remain blocked. Raw bytes and retrieval timestamps are preserved.
"""
from __future__ import annotations

import argparse
import html
import json
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent
RAW = ROOT / "data" / "verify" / "raw"
OUT = ROOT / "data" / "extracted" / "verify_records.json"
UA = "RohOnChain-Verification/1.0 (educational static review; no X access)"

# tier, authenticity, completeness, date_certainty, verification
SOURCES = [
    ("https://arxiv.org/html/2508.03474", "primary_paper_full", "A", "primary_publication", "full", "publication_day", "primary_source_full", "Full arXiv HTML of Saguillo et al., AFT 2025."),
    ("https://ar5iv.labs.arxiv.org/html/1606.02825", "primary_paper_full", "A", "primary_publication", "full", "publication_day", "primary_source_full", "Full arXiv HTML (ar5iv rendering) of Kroer et al., EC 2016."),
    ("https://hmmlearn.readthedocs.io/en/latest/api.html", "official_doc", "C", "official_documentation", "full", "unknown", "official_documentation", "Official hmmlearn API documentation: Baum-Welch fit, Viterbi decode, HMM variants."),
    ("https://raw.githubusercontent.com/jackson-video-resources/markov-hedge-fund-method/main/scripts/markov_regime.py", "source_code", "C", "public_repository_code", "full", "commit_unknown", "static_code_review", "Markov regime implementation referenced by R0013-R0016; read only."),
    ("https://raw.githubusercontent.com/glady-dqi/rohonchain-strategy/main/src/arbitrage/constraints.py", "source_code", "C", "public_repository_code", "full", "commit_unknown", "static_code_review", "Constraint construction for combinatorial arbitrage; read only."),
    ("https://raw.githubusercontent.com/glady-dqi/rohonchain-strategy/main/src/projection/bregman.py", "source_code", "C", "public_repository_code", "full", "commit_unknown", "static_code_review", "Bregman projection implementation; read only."),
    ("https://raw.githubusercontent.com/glady-dqi/rohonchain-strategy/main/src/projection/frank_wolfe.py", "source_code", "C", "public_repository_code", "full", "commit_unknown", "static_code_review", "Frank-Wolfe / barrier FW implementation; read only."),
    ("https://raw.githubusercontent.com/glady-dqi/rohonchain-strategy/main/src/execution/vwap.py", "source_code", "C", "public_repository_code", "full", "commit_unknown", "static_code_review", "VWAP execution model; read only."),
    ("https://raw.githubusercontent.com/glady-dqi/rohonchain-strategy/main/src/execution/non_atomic.py", "source_code", "C", "public_repository_code", "full", "commit_unknown", "static_code_review", "Non-atomic fill-risk model; read only."),
    ("https://raw.githubusercontent.com/glady-dqi/rohonchain-strategy/main/src/execution/sizing.py", "source_code", "C", "public_repository_code", "full", "commit_unknown", "static_code_review", "Position sizing / Kelly-related code; read only."),
    ("https://raw.githubusercontent.com/glady-dqi/rohonchain-strategy/main/src/arbitrage/detect.py", "source_code", "C", "public_repository_code", "full", "commit_unknown", "static_code_review", "Arbitrage detection pipeline; read only."),
    ("https://raw.githubusercontent.com/glady-dqi/rohonchain-strategy/main/src/pipeline/backtest.py", "source_code", "C", "public_repository_code", "full", "commit_unknown", "static_code_review", "Backtest pipeline; read only."),
    ("https://raw.githubusercontent.com/glady-dqi/rohonchain-strategy/main/tests/test_constraints.py", "source_code", "C", "public_repository_code", "full", "commit_unknown", "static_code_review", "Constraint unit tests (read, not run); read only."),
]

COMMITS = [
    "https://api.github.com/repos/jackson-video-resources/markov-hedge-fund-method/commits/main",
    "https://api.github.com/repos/glady-dqi/rohonchain-strategy/commits/main",
    "https://api.github.com/repos/loadxf/quant/commits/main",
]


def utcnow() -> str:
    from datetime import datetime, timezone
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def plain(html_text: str) -> str:
    s = re.sub(r"(?is)<(script|style|noscript|svg).*?</\1>", " ", html_text)
    # Preserve equations: LaTeX annotation is the most faithful representation.
    def math_repl(m: re.Match) -> str:
        block = m.group(0)
        tex = re.search(r'<annotation encoding="application/x-tex">(.*?)</annotation>', block, re.S)
        if tex:
            return " [MATH: " + html.unescape(re.sub(r"(?s)<[^>]+>", "", tex.group(1))).strip() + " ] "
        alt = re.search(r'alttext="([^"]*)"', block)
        return " [MATH: " + html.unescape(alt.group(1)).strip() + " ] " if alt else " [MATH] "
    s = re.sub(r"(?is)<math[^>]*>.*?</math>", math_repl, s)
    s = re.sub(r"(?s)<(br|/p|/div|/h[1-6]|/li|/tr|/blockquote)>", "\n", s)
    s = re.sub(r"(?s)<[^>]+>", " ", s)
    s = html.unescape(s).replace("\xa0", " ")
    lines = [re.sub(r"[ \t]+", " ", ln).strip() for ln in s.splitlines()]
    return "\n".join(ln for ln in lines if ln).strip()


def fetch(url: str, timeout: int, delay: float) -> dict:
    sys.path.insert(0, str(ROOT))
    import collect
    ok, reason = collect.is_permitted(url)
    if not ok:
        return {"url": url, "ok": False, "error": "BLOCKED: " + reason}
    if delay:
        time.sleep(delay)
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "*/*"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            body, status = resp.read(), getattr(resp, "status", 200)
    except urllib.error.HTTPError as exc:
        body, status = exc.read() or b"", exc.code
    except Exception as exc:  # noqa: BLE001
        return {"url": url, "ok": False, "error": f"{type(exc).__name__}: {exc}"}
    import hashlib
    digest = hashlib.sha256(url.encode()).hexdigest()[:20]
    RAW.mkdir(parents=True, exist_ok=True)
    suffix = ".html" if url.endswith((".html", "/")) and "raw.githubusercontent" not in url else ".txt"
    p = RAW / f"{digest}{suffix}"
    p.write_bytes(body)
    meta = {"url": url, "http_status": status, "bytes": len(body),
            "raw_file": str(p.relative_to(ROOT)).replace("\\", "/"),
            "raw_sha256": hashlib.sha256(body).hexdigest(),
            "fetched_at": utcnow(), "method": "direct GET; permitted public source; static review only",
            "ok": 200 <= status < 300}
    (RAW / f"{digest}.meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")
    return meta


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--timeout", type=int, default=35)
    ap.add_argument("--delay", type=float, default=0.4)
    ap.add_argument("--reuse", action="store_true", help="re-extract from preserved raw bytes without network")
    args = ap.parse_args()
    records, log = [], []
    for url, stype, tier, auth, complete, date_cert, verification, note in SOURCES:
        if args.reuse:
            import hashlib
            digest = hashlib.sha256(url.encode()).hexdigest()[:20]
            mp = RAW / f"{digest}.meta.json"
            if not mp.exists():
                log.append(f"SKIP (no raw) {url}")
                continue
            m = json.loads(mp.read_text(encoding="utf-8"))
        else:
            m = fetch(url, args.timeout, args.delay)
        if not m.get("ok"):
            log.append(f"SKIP {url}: {m.get('error') or m.get('http_status')}")
            continue
        p = ROOT / m["raw_file"]
        raw = p.read_text(encoding="utf-8", errors="replace")
        is_html = "raw.githubusercontent" not in url and ("arxiv" in url or "readthedocs" in url or url.endswith((".html", "/")))
        text = plain(raw) if is_html else raw
        records.append({
            "canonical_url": url, "source_urls": [url], "source_type": stype,
            "title": urllib.parse.urlparse(url).path.split("/")[-1] or url,
            "author": "public primary source" if tier == "A" else "public technical source",
            "handle": "", "date_published": None, "date_precision": "unknown",
            "collected_at": m["fetched_at"],
            "retrieval_notes": note + " Raw bytes: " + m["raw_file"] + ". Static text only; no code executed.",
            "verification_status": verification, "topics": ["verification", stype],
            "original_post_url": None, "media_urls": [], "text": text.strip(),
            "evidence_tier": tier, "authenticity": auth, "completeness": complete,
            "date_certainty": date_cert, "raw_sha256": m["raw_sha256"],
        })
        log.append(f"OK {tier} {stype} {len(text)} chars {url}")
    commit_info = {}
    for url in COMMITS:
        m = fetch(url, args.timeout, args.delay)
        if not m.get("ok"):
            log.append(f"SKIP commit metadata {url}: {m.get('error') or m.get('http_status')}")
            continue
        try:
            d = json.loads((ROOT / m["raw_file"]).read_text(encoding="utf-8", errors="replace"))
            commit_info[url] = {"sha": d.get("sha"), "committer_date": d.get("commit", {}).get("committer", {}).get("date"),
                                "message": (d.get("commit", {}).get("message") or "").splitlines()[0]}
            log.append(f"COMMIT {url} {commit_info[url]}")
        except Exception as exc:  # noqa: BLE001
            log.append(f"COMMIT parse failed {url}: {exc}")
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(records, ensure_ascii=False, indent=2), encoding="utf-8")
    (ROOT / "data" / "verify" / "commit_dates.json").write_text(json.dumps(commit_info, ensure_ascii=False, indent=2), encoding="utf-8")
    print("\n".join(log))
    print(f"Wrote {len(records)} verification records to {OUT.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
