"""Validate [R####] citations in a research answer against knowledge-base records."""
from __future__ import annotations

import re

CITE = re.compile(r"\[(R\d{4})\]")


def parse_citations(answer_text: str) -> list[str]:
    """Return sorted unique record IDs cited as [R####]."""
    return sorted(set(CITE.findall(answer_text or "")))


def _url(rec) -> str | None:
    if isinstance(rec, str):
        return rec
    if isinstance(rec, dict):
        return rec.get("url") or rec.get("canonical_url")
    return None


def validate(answer_text: str, records: dict) -> dict:
    """Check citations against records: {id: url_or_record}.

    A citation is a URL mismatch when the cited record's source URL does not
    appear anywhere in the answer text.
    """
    cited = parse_citations(answer_text)
    known = [c for c in cited if c in records]
    unknown = [c for c in cited if c not in records]
    url_missing = [c for c in known if (_url(records[c]) or "") and _url(records[c]) not in answer_text]
    return {
        "cited": cited,
        "known": known,
        "unknown": unknown,
        "url_missing_for": url_missing,
        "valid": bool(cited) and not unknown and not url_missing,
    }
