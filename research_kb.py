#!/usr/bin/env python3
"""Local, searchable knowledge base for public @RohOnChain research.

Stdlib only (sqlite3 + FTS5). Source records and analytical summaries are
stored separately. No X API, no scraping X, no network access from this tool.

Commands:
  init        create/reset the database schema
  ingest      ingest data/extracted/records.json (collector output)
  import-file import user-supplied text/md/json/html files incrementally
  search      keyword search with metadata filters
  ask         extractive, source-linked answer from retrieved evidence
  stats       corpus statistics
  limitations print known coverage gaps
  export      dump all records to JSONL
"""
from __future__ import annotations

import argparse
import hashlib
import html
import json
import re
import sqlite3
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DB = ROOT / "data" / "kb.sqlite3"
RAW_JSON = ROOT / "data" / "extracted" / "records.json"
LIMITATIONS = ROOT / "data" / "limitations.md"
SUMMARIES = ROOT / "data" / "summaries.jsonl"

SCHEMA = """
CREATE TABLE IF NOT EXISTS records (
    id TEXT PRIMARY KEY,
    dedup_key TEXT UNIQUE NOT NULL,
    content_hash TEXT NOT NULL,
    canonical_url TEXT NOT NULL,
    also_urls TEXT NOT NULL DEFAULT '[]',
    source_type TEXT NOT NULL,
    title TEXT,
    author TEXT,
    handle TEXT,
    date_published TEXT,
    date_precision TEXT,
    collected_at TEXT NOT NULL,
    retrieval_notes TEXT,
    verification_status TEXT NOT NULL,
    topics TEXT NOT NULL DEFAULT '[]',
    original_post_url TEXT,
    media_urls TEXT NOT NULL DEFAULT '[]',
    text TEXT NOT NULL,
    text_chars INTEGER NOT NULL,
    superseded INTEGER NOT NULL DEFAULT 0,
    version INTEGER NOT NULL DEFAULT 1,
    supersedes TEXT,
    evidence_tier TEXT NOT NULL DEFAULT 'D',
    authenticity TEXT NOT NULL DEFAULT 'unassessed',
    completeness TEXT NOT NULL DEFAULT 'unknown',
    date_certainty TEXT NOT NULL DEFAULT 'unknown',
    evidence_notes TEXT NOT NULL DEFAULT ''
);
CREATE INDEX IF NOT EXISTS idx_type ON records(source_type);
CREATE INDEX IF NOT EXISTS idx_date ON records(date_published);
CREATE INDEX IF NOT EXISTS idx_hash ON records(content_hash);
CREATE VIRTUAL TABLE IF NOT EXISTS records_fts USING fts5(
    title, author, topics, text,
    content='records', content_rowid='rowid', tokenize='unicode61 remove_diacritics 2'
);
CREATE TRIGGER IF NOT EXISTS records_ai AFTER INSERT ON records BEGIN
  INSERT INTO records_fts(rowid, title, author, topics, text)
  VALUES (new.rowid, new.title, new.author, new.topics, new.text);
END;
CREATE TRIGGER IF NOT EXISTS records_ad AFTER DELETE ON records BEGIN
  INSERT INTO records_fts(records_fts, rowid, title, author, topics, text)
  VALUES ('delete', old.rowid, old.title, old.author, old.topics, old.text);
END;
CREATE TRIGGER IF NOT EXISTS records_au AFTER UPDATE ON records BEGIN
  INSERT INTO records_fts(records_fts, rowid, title, author, topics, text)
  VALUES ('delete', old.rowid, old.title, old.author, old.topics, old.text);
  INSERT INTO records_fts(rowid, title, author, topics, text)
  VALUES (new.rowid, new.title, new.author, new.topics, new.text);
END;
"""

STOP = set("the a an and or of to in on for with is are was were be been being this that these those "
           "it its as at by from into what how why who when where did do does can could would should "
           "i you he she they we my your their our about over under between via per not no more most "
           "tell show give explain describe list find search paper thread post".split())


def now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def connect() -> sqlite3.Connection:
    DB.parent.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(DB)
    con.row_factory = sqlite3.Row
    con.execute("PRAGMA journal_mode=WAL")
    return con


def canonical(url: str | None) -> str:
    import urllib.parse
    if not url:
        return "user-input:" + hashlib.sha1((now() + str(id(url))).encode()).hexdigest()
    p = urllib.parse.urlparse(url)
    host = (p.hostname or "").lower()
    if host.startswith("www."):
        host = host[4:]
    # Keep query and fragment: distinct search-result anchors must not collide
    # with the underlying full document's URL.
    return urllib.parse.urlunparse((p.scheme.lower(), host, (p.path.rstrip("/") or "/"), "", p.query, p.fragment))


def text_hash(text: str) -> str:
    return hashlib.sha256(re.sub(r"\s+", " ", text).strip().encode("utf-8")).hexdigest()


def init_db(reset: bool = False) -> None:
    if reset and DB.exists():
        DB.unlink()
    con = connect()
    con.executescript(SCHEMA)
    con.commit()
    con.close()
    print(f"Initialized {DB}")


def upsert(con: sqlite3.Connection, rec: dict) -> str:
    text = (rec.get("text") or "").strip()
    if not text:
        return "empty"
    chash = rec.get("content_hash") or text_hash(text)
    raw_url = rec.get("canonical_url") or (rec.get("source_urls") or [None])[0]
    # Deterministic fallback: importing the same text twice without a URL must
    # deduplicate, so the key derives from the content hash, not from time.
    key = canonical(raw_url) if raw_url else "user-input:" + chash
    urls = list(dict.fromkeys([rec.get("canonical_url")] + list(rec.get("source_urls") or [])))
    urls = [u for u in urls if u]

    row = con.execute("SELECT * FROM records WHERE dedup_key=?", (key,)).fetchone()
    if row is not None:
        if row["content_hash"] == chash:
            old = json.loads(row["also_urls"])
            merged = list(dict.fromkeys(old + urls))
            if merged != old:
                con.execute("UPDATE records SET also_urls=? WHERE id=?", (json.dumps(merged), row["id"]))
                return f"merged-urls:{row['id']}"
            return f"unchanged:{row['id']}"
        else:
            v = row["version"] + 1
            newkey = f"{key}#v{v}"
            rid = next_id(con)
            con.execute("""INSERT INTO records(id,dedup_key,content_hash,canonical_url,also_urls,source_type,
                title,author,handle,date_published,date_precision,collected_at,retrieval_notes,
                verification_status,topics,original_post_url,media_urls,text,text_chars,version,supersedes,
                evidence_tier,authenticity,completeness,date_certainty,evidence_notes)
                VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                (rid, newkey, chash, rec.get("canonical_url") or key, json.dumps(urls),
                 rec.get("source_type", "imported"), rec.get("title"), rec.get("author"), rec.get("handle"),
                 rec.get("date_published"), rec.get("date_precision", "unknown"), rec.get("collected_at") or now(),
                 rec.get("retrieval_notes"), rec.get("verification_status", "unverified"),
                 json.dumps(rec.get("topics") or []), rec.get("original_post_url"),
                 json.dumps(rec.get("media_urls") or []), text, len(text), v, row["id"],
                 rec.get("evidence_tier", "D"), rec.get("authenticity", "unassessed"),
                 rec.get("completeness", "unknown"), rec.get("date_certainty", "unknown"),
                 rec.get("evidence_notes", "")))
            con.execute("UPDATE records SET superseded=1 WHERE id=?", (row["id"],))
            return f"new-version:{rid}"
    same = con.execute("SELECT id,also_urls FROM records WHERE content_hash=? AND superseded=0", (chash,)).fetchone()
    if same is not None:
        old = json.loads(same["also_urls"])
        merged = list(dict.fromkeys(old + urls))
        con.execute("UPDATE records SET also_urls=? WHERE id=?", (json.dumps(merged), same["id"]))
        return f"merged-duplicate:{same['id']}"

    rid = next_id(con)
    con.execute("""INSERT INTO records(id,dedup_key,content_hash,canonical_url,also_urls,source_type,
        title,author,handle,date_published,date_precision,collected_at,retrieval_notes,
        verification_status,topics,original_post_url,media_urls,text,text_chars,
        evidence_tier,authenticity,completeness,date_certainty,evidence_notes)
        VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
        (rid, key, chash, rec.get("canonical_url") or key, json.dumps(urls),
         rec.get("source_type", "imported"), rec.get("title"), rec.get("author"), rec.get("handle"),
         rec.get("date_published"), rec.get("date_precision", "unknown"), rec.get("collected_at") or now(),
         rec.get("retrieval_notes"), rec.get("verification_status", "unverified"),
         json.dumps(rec.get("topics") or []), rec.get("original_post_url"),
         json.dumps(rec.get("media_urls") or []), text, len(text),
         rec.get("evidence_tier", "D"), rec.get("authenticity", "unassessed"),
         rec.get("completeness", "unknown"), rec.get("date_certainty", "unknown"),
         rec.get("evidence_notes", "")))
    return f"new:{rid}"


def next_id(con: sqlite3.Connection) -> str:
    n = con.execute("SELECT COUNT(*) FROM records").fetchone()[0] + 1
    while con.execute("SELECT 1 FROM records WHERE id=?", (f"R{n:04d}",)).fetchone():
        n += 1
    return f"R{n:04d}"


def ingest(args) -> None:
    if not RAW_JSON.exists():
        print(f"Missing {RAW_JSON}; run collect.py first.")
        return
    recs = json.loads(RAW_JSON.read_text(encoding="utf-8"))
    for fname, label in (("search_snippets.json", "search snippets"), ("imports.json", "user imports")):
        seed = ROOT / "data" / "extracted" / fname
        if seed.exists():
            extra = json.loads(seed.read_text(encoding="utf-8"))
            if isinstance(extra, dict):
                extra = extra.get("records", [])
            for rec in extra:
                if "text" not in rec and rec.get("file"):
                    f = ROOT / rec["file"]
                    rec["text"] = f.read_text(encoding="utf-8", errors="replace") if f.exists() else ""
            recs += extra
            print(f"Including {len(extra)} {label} from {fname}")
    verify = ROOT / "data" / "extracted" / "verify_records.json"
    if verify.exists():
        extra = json.loads(verify.read_text(encoding="utf-8"))
        recs += extra
        print(f"Including {len(extra)} verification records from verify_records.json")
    con = connect()
    counts: dict[str, int] = {}
    for rec in recs:
        status = upsert(con, rec)
        kind = status.split(":")[0]
        counts[kind] = counts.get(kind, 0) + 1
    con.commit()
    con.close()
    print(f"Ingested {len(recs)} normalized records: " + ", ".join(f"{k}={v}" for k, v in sorted(counts.items())))


def import_files(args) -> None:
    paths: list[Path] = []
    for spec in args.files:
        p = Path(spec)
        if p.is_dir():
            paths += [f for f in p.rglob("*") if f.suffix.lower() in (".txt", ".md", ".markdown", ".html", ".jsonl", ".json")]
        elif p.exists():
            paths.append(p)
        else:
            print(f"WARN missing: {p}")
    con = connect()
    counts: dict[str, int] = {}
    for p in paths:
        if p.name.endswith(".meta.json"):
            continue
        items = []
        if p.suffix.lower() == ".jsonl":
            for line in p.read_text(encoding="utf-8", errors="replace").splitlines():
                line = line.strip()
                if line:
                    try:
                        items.append(json.loads(line))
                    except json.JSONDecodeError:
                        items.append({"text": line})
        elif p.suffix.lower() == ".json":
            data = json.loads(p.read_text(encoding="utf-8", errors="replace"))
            items = data if isinstance(data, list) else [data]
        else:
            raw = p.read_text(encoding="utf-8", errors="replace")
            items = [{"text": strip_html(raw) if p.suffix.lower() == ".html" else raw}]
        for item in items:
            if isinstance(item, str):
                item = {"text": item}
            rec = {
                "canonical_url": args.url or item.get("canonical_url") or item.get("url") or None,
                "source_urls": [args.url] if args.url else ([item.get("url")] if item.get("url") else []),
                "source_type": args.type or item.get("source_type") or "user_import",
                "title": args.title or item.get("title") or p.name,
                "author": args.author or item.get("author") or "user-provided",
                "handle": args.handle or item.get("handle") or "",
                "date_published": args.date or item.get("date_published") or item.get("date"),
                "date_precision": "day" if (args.date or item.get("date")) else "unknown",
                "collected_at": now(),
                "retrieval_notes": args.note or item.get("retrieval_notes") or f"User-supplied local file: {p}",
                "verification_status": args.verification or item.get("verification_status") or "user_provided_unverified",
                "topics": [t.strip() for t in args.topics.split(",") if t.strip()] if args.topics else item.get("topics", []),
                "original_post_url": args.original_post_url or item.get("original_post_url"),
                "media_urls": item.get("media_urls", []),
                "text": item.get("text", ""),
                "evidence_tier": (args.tier or item.get("evidence_tier") or "D").upper(),
                "authenticity": args.authenticity or item.get("authenticity") or "user_supplied",
                "completeness": args.completeness or item.get("completeness") or "unknown",
                "date_certainty": args.date_certainty or item.get("date_certainty") or "unknown",
                "evidence_notes": item.get("evidence_notes", ""),
            }
            status = upsert(con, rec)
            kind = status.split(":")[0]
            counts[kind] = counts.get(kind, 0) + 1
    con.commit()
    con.close()
    print("Import: " + (", ".join(f"{k}={v}" for k, v in sorted(counts.items())) or "no items"))
    print("Re-running with the same material is safe: identical text/URLs are skipped or merged.")


def strip_html(s: str) -> str:
    s = re.sub(r"(?is)<(script|style).*?</\1>", " ", s)
    s = re.sub(r"(?s)<[^>]+>", "\n", s)
    return html.unescape(s)


def tokens(query: str) -> list[str]:
    raw = re.findall(r'"([^"]+)"|([A-Za-z0-9_@#$%.\-]+)', query)
    out = []
    for phrase, tok in raw:
        if phrase:
            out.append('"' + phrase.replace('"', '') + '"')
        elif tok and tok.lower() not in STOP and len(tok) > 1:
            # Quote every bare term: hyphens/dots in IDs and model names would
            # otherwise be parsed as FTS5 column filters (e.g. "11-step").
            out.append('"' + tok.replace('"', '') + '"')
    return out


def match_query(query: str, operator: str = "AND") -> tuple[str, list[str]]:
    toks = tokens(query)
    if not toks:
        toks = ['"' + t + '"' for t in re.findall(r"\w+", query)[:5]]
    # Long natural-language questions produce over-conjunctive queries that
    # match nothing; keep the most informative terms only.
    toks = toks[:8]
    return f" {operator} ".join(toks), toks


def build_where(args) -> tuple[str, list]:
    clauses, params = [], []
    if getattr(args, "id", None):
        clauses.append("r.id = ?"); params.append(args.id)
    if getattr(args, "type", None):
        clauses.append("r.source_type = ?"); params.append(args.type)
    if getattr(args, "verification", None):
        clauses.append("r.verification_status = ?"); params.append(args.verification)
    if getattr(args, "tier", None):
        clauses.append("r.evidence_tier = ?"); params.append(args.tier.upper())
    if getattr(args, "completeness", None):
        clauses.append("r.completeness = ?"); params.append(args.completeness)
    if getattr(args, "from_date", None):
        clauses.append("r.date_published >= ?"); params.append(args.from_date)
    if getattr(args, "to_date", None):
        clauses.append("r.date_published <= ?"); params.append(args.to_date)
    if getattr(args, "topic", None):
        clauses.append("EXISTS (SELECT 1 FROM json_each(r.topics) WHERE lower(value) LIKE ?)")
        params.append("%" + args.topic.lower() + "%")
    if getattr(args, "author", None):
        clauses.append("lower(coalesce(r.author,'')) LIKE ?"); params.append("%" + args.author.lower() + "%")
    if not getattr(args, "include_superseded", False):
        clauses.append("r.superseded = 0")
    return (" AND " + " AND ".join(clauses)) if clauses else "", params


def search(args) -> None:
    con = connect()
    mq, toks = match_query(args.query)
    where, wparams = build_where(args)
    sql = f"""SELECT r.*, bm25(records_fts) AS score,
              snippet(records_fts, 3, '[', ']', ' … ', 14) AS snip
              FROM records_fts f JOIN records r ON r.rowid = f.rowid
              WHERE records_fts MATCH ? {where} ORDER BY score LIMIT ?"""
    try:
        rows = con.execute(sql, [mq] + wparams + [args.limit]).fetchall()
    except sqlite3.OperationalError as exc:
        print("FTS syntax error:", exc)
        con.close(); return
    if not rows and " AND " in mq:
        try:
            orq, _ = match_query(args.query, "OR")
            rows = con.execute(sql, [orq] + wparams + [args.limit]).fetchall()
        except sqlite3.OperationalError:
            pass
    print(f"QUERY: {args.query}   (FTS: {mq})")
    print(f"RESULTS: {len(rows)}")
    for r in rows:
        print(f"\n[{r['id']}] {r['title'] or '(no title)'}")
        print(f"  date={r['date_published'] or 'unknown'} ({r['date_certainty']})  type={r['source_type']}  evidence={r['evidence_tier']}/{r['completeness']}  verification={r['verification_status']}")
        print(f"  url={r['canonical_url']}")
        if json.loads(r["also_urls"]):
            print("  mirrors=" + "; ".join(json.loads(r["also_urls"])))
        print("  " + re.sub(r"\s+", " ", r["snip"]).strip())
    con.close()


def passages(text: str, toks: list[str], limit: int = 3) -> list[tuple[float, str]]:
    parts = re.split(r"\n{2,}|(?=\[post \d+\])", text)
    terms = [t.strip('"').lower() for t in toks]
    scored, seen = [], set()
    for part in parts:
        p = re.sub(r"\s+", " ", part).strip()
        p = re.sub(r"^[-*#>\s]+", "", p)
        if len(p) < 40:
            continue
        low = p.lower()
        score = sum(low.count(t) for t in terms)
        if not score:
            continue
        key = p[:120]
        if key in seen:
            continue
        seen.add(key)
        scored.append((score, p[:700]))
    scored.sort(key=lambda x: -x[0])
    return scored[:limit]


MONTHS = ("January", "February", "March", "April", "May", "June", "July", "August",
          "September", "October", "November", "December")


def absent_reference(con: sqlite3.Connection, query: str) -> str | None:
    """Detect questions about an identifier or period the archive cannot contain."""
    ids = re.findall(r"\b\d{15,20}\b", query)
    if ids:
        rows = con.execute("SELECT text,canonical_url,original_post_url,evidence_tier,completeness FROM records").fetchall()
        blob = "\n".join((r["text"] or "") + (r["canonical_url"] or "") + (r["original_post_url"] or "") for r in rows)
        missing = [i for i in ids if i not in blob]
        if missing:
            return ("NO EVIDENCE: the referenced thread/status ID(s) " + ", ".join(missing)
                    + " are not present in this archive. No answer can be given.")
        unretained = [i for i in ids if not any(
            i in (r["canonical_url"] or "") + (r["original_post_url"] or "")
            and r["evidence_tier"] == "B" and r["completeness"] == "full" for r in rows)]
        if unretained:
            return ("NO EVIDENCE: the referenced thread/status ID(s) " + ", ".join(unretained)
                    + " occur only as second-hand references; no full mirrored text is retained in this archive.")
    for m in re.finditer(r"\b(" + "|".join(MONTHS) + r")\s+(20\d{2})\b", query, re.I):
        ym = f"{m.group(2)}-{MONTHS.index(m.group(1).capitalize()) + 1:02d}"
        n = con.execute("SELECT COUNT(*) n FROM records WHERE date_published LIKE ?", (ym + "%",)).fetchone()["n"]
        if not n:
            return f"NO EVIDENCE: no records dated {m.group(1)} {m.group(2)} exist in this archive."
    return None


def ask(args) -> None:
    con = connect()
    guard = absent_reference(con, args.query)
    if guard:
        print(f"QUESTION: {args.query}")
        print(guard)
        con.close()
        return
    mq, toks = match_query(args.query)
    where, wparams = build_where(args)
    sql = f"""SELECT r.*, bm25(records_fts) AS score FROM records_fts f
              JOIN records r ON r.rowid=f.rowid WHERE records_fts MATCH ? {where}
              ORDER BY score LIMIT ?"""
    try:
        rows = con.execute(sql, [mq] + wparams + [args.limit]).fetchall()
        if not rows and " AND " in mq:
            orq, toks = match_query(args.query, "OR")
            rows = con.execute(sql, [orq] + wparams + [args.limit]).fetchall()
    except sqlite3.OperationalError as exc:
        print(f"Query error: {exc}. No answer can be given without valid evidence.")
        con.close()
        return
    print(f"QUESTION: {args.query}")
    sufficient = {"full", "full_text_of_file", "full_file", "abstract"}
    if rows and not any(r["completeness"] in sufficient for r in rows):
        print("INSUFFICIENT EVIDENCE: all retrieved records are snippets, teasers or partial metadata; "
              "the archive does not contain a supported answer. Excerpts below are discovery clues only.\n")
    else:
        print(f"EVIDENCE-BASED ANSWER (extractive from {len(rows)} retrieved records; not an independent fact-check):\n")
    if not rows:
        print("No matching records in the knowledge base. No answer can be given without evidence.")
        con.close(); return
    used = []
    for r in rows:
        for score, p in passages(r["text"], toks, args.per_record):
            print(f"- {p}  [{r['id']}]")
            used.append(r)
    print("\nSOURCES (original URLs and provenance):")
    seen = set()
    for r in used:
        if r["id"] in seen:
            continue
        seen.add(r["id"])
        print(f"  [{r['id']}] {r['title'] or '(untitled)'}")
        print(f"      date={r['date_published'] or 'unknown'} ({r['date_certainty']})  evidence={r['evidence_tier']}/{r['completeness']}  verification={r['verification_status']}")
        print(f"      {r['canonical_url']}")
        if r["original_post_url"]:
            print(f"      original post (metadata only, not fetched): {r['original_post_url']}")
    con.close()


def stats(args) -> None:
    con = connect()
    def col(c: str, where: str = "") -> list:
        return con.execute(f"SELECT {c} AS k, COUNT(*) AS n FROM records {where} GROUP BY {c} ORDER BY n DESC").fetchall()
    total = con.execute("SELECT COUNT(*) n, SUM(superseded) s FROM records").fetchone()
    dates = con.execute("SELECT MIN(date_published) a, MAX(date_published) b FROM records WHERE date_published IS NOT NULL").fetchone()
    print(f"Unique records: {total['n'] - (total['s'] or 0)} (total rows incl. superseded: {total['n']})")
    print(f"Date range: {dates['a'] or 'n/a'} .. {dates['b'] or 'n/a'}")
    for label, rows in (("source_type", col("source_type")), ("verification", col("verification_status")),
                        ("evidence_tier", col("evidence_tier")), ("completeness", col("completeness"))):
        print(f"\nBy {label}:")
        for r in rows:
            print(f"  {r['k']}: {r['n']}")
    print("\nTopics (top 15):")
    for r in con.execute("SELECT value k, COUNT(*) n FROM records, json_each(topics) GROUP BY k ORDER BY n DESC LIMIT 15"):
        print(f"  {r['k']}: {r['n']}")
    print("\nLargest records:")
    for r in con.execute("SELECT id,title,text_chars FROM records ORDER BY text_chars DESC LIMIT 8"):
        print(f"  {r['id']} {r['text_chars']:>7} chars  {r['title']}")
    con.close()


def export(args) -> None:
    con = connect()
    out = Path(args.output)
    rows = con.execute("SELECT * FROM records ORDER BY id").fetchall()
    with out.open("w", encoding="utf-8") as f:
        for r in rows:
            f.write(json.dumps(dict(r), ensure_ascii=False) + "\n")
    print(f"Exported {len(rows)} records to {out}")
    con.close()


def main() -> int:
    global DB
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--db", default=None,
                    help="use an isolated database file (place before the subcommand)")
    sub = ap.add_subparsers(dest="cmd", required=True)

    p = sub.add_parser("init"); p.add_argument("--reset", action="store_true"); p.set_defaults(fn=lambda a: init_db(a.reset))
    p = sub.add_parser("ingest"); p.set_defaults(fn=ingest)
    p = sub.add_parser("import-file")
    p.add_argument("files", nargs="+")
    p.add_argument("--url"); p.add_argument("--title"); p.add_argument("--date"); p.add_argument("--author")
    p.add_argument("--handle"); p.add_argument("--note"); p.add_argument("--type")
    p.add_argument("--verification"); p.add_argument("--topics"); p.add_argument("--original-post-url")
    p.add_argument("--tier"); p.add_argument("--authenticity"); p.add_argument("--completeness")
    p.add_argument("--date-certainty"); p.set_defaults(fn=import_files)
    p = sub.add_parser("search"); p.add_argument("query"); p.add_argument("--limit", type=int, default=10)
    p.add_argument("--type"); p.add_argument("--verification"); p.add_argument("--from-date")
    p.add_argument("--to-date"); p.add_argument("--topic"); p.add_argument("--author")
    p.add_argument("--tier"); p.add_argument("--completeness"); p.add_argument("--id")
    p.add_argument("--include-superseded", action="store_true"); p.set_defaults(fn=search)

    def add_ask_filters(p):
        p.add_argument("--limit", type=int, default=8); p.add_argument("--per-record", type=int, default=2)
        p.add_argument("--type"); p.add_argument("--verification"); p.add_argument("--from-date")
        p.add_argument("--to-date"); p.add_argument("--topic"); p.add_argument("--author")
        p.add_argument("--tier"); p.add_argument("--completeness"); p.add_argument("--id")
        p.add_argument("--include-superseded", action="store_true")
    p = sub.add_parser("ask"); p.add_argument("query"); add_ask_filters(p); p.set_defaults(fn=ask)

    p = sub.add_parser("stats"); p.set_defaults(fn=stats)
    p = sub.add_parser("limitations"); p.set_defaults(fn=lambda a: print(LIMITATIONS.read_text(encoding="utf-8") if LIMITATIONS.exists() else "No limitations file yet."))
    p = sub.add_parser("export"); p.add_argument("--output", default=str(ROOT / "data" / "records_export.jsonl")); p.set_defaults(fn=export)

    args = ap.parse_args()
    if getattr(args, "db", None):
        DB = Path(args.db)
        DB.parent.mkdir(parents=True, exist_ok=True)
    if args.cmd != "init" and not DB.exists():
        init_db()
    args.fn(args)
    return 0


if __name__ == "__main__":
    sys.exit(main())
