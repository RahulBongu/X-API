#!/usr/bin/env python3
"""Media analysis workflow: register, classify, inspect and record findings.

Media references found in mirrors (twimg.com etc.) are NEVER fetched. This tool
works only on local files the user supplies (screenshots, images, videos,
audio). Inspection itself is performed by the agent's own media-reading tools
when the actual file is accessible; this tool records the result with a required
method and refuses to mark anything inspected that does not exist locally.

Registry: agent/media_registry.jsonl (idempotent by SHA-256)
Derivatives: agent/media_derivatives/<media_id>.txt

Usage:
  py media_intake.py register path\\to\\file.png --post-url https://... --note "user screenshot"
  py media_intake.py list
  py media_intake.py pending
  py media_intake.py record M0001 --method "read tool image view" --kind full --findings "..." 
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent
REGISTRY = ROOT / "agent" / "media_registry.jsonl"
DERIVATIVES = ROOT / "agent" / "media_derivatives"

MAGIC = [
    (b"\x89PNG\r\n\x1a\n", "image/png"),
    (b"\xff\xd8\xff", "image/jpeg"),
    (b"GIF87a", "image/gif"), (b"GIF89a", "image/gif"),
    (b"RIFF", "audio_or_video/riff"),
    (b"ID3", "audio/mpeg"),
    (b"OggS", "audio/ogg"),
    (b"\x1aE\xdf\xa3", "video/webm_or_audio"),
    (b"%PDF", "document/pdf"),
]
EXT = {".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".gif": "image/gif",
       ".webp": "image/webp", ".mp4": "video/mp4", ".mov": "video/quicktime", ".webm": "video/webm",
       ".mp3": "audio/mpeg", ".wav": "audio/wav", ".ogg": "audio/ogg", ".m4a": "audio/mp4",
       ".pdf": "document/pdf", ".txt": "text/plain", ".md": "text/markdown"}


def now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def rows() -> list[dict]:
    if not REGISTRY.exists():
        return []
    return [json.loads(l) for l in REGISTRY.read_text(encoding="utf-8").splitlines() if l.strip()]


def write(rs: list[dict]) -> None:
    REGISTRY.parent.mkdir(parents=True, exist_ok=True)
    REGISTRY.write_text("\n".join(json.dumps(r, ensure_ascii=False) for r in rs) + "\n", encoding="utf-8")


def classify(path: Path) -> str:
    head = path.read_bytes()[:16]
    for magic, kind in MAGIC:
        if head.startswith(magic):
            if magic == b"RIFF":
                return "video/avi" if b"AVI" in head else "audio/wav"
            return kind
    return EXT.get(path.suffix.lower(), "unknown")


def media_kind(mime: str) -> str:
    if mime.startswith("image/"):
        return "image"
    if mime.startswith("video/"):
        return "video"
    if mime.startswith("audio/"):
        return "audio"
    return "document" if mime.startswith("document/") else "unknown"


def register(args) -> int:
    p = Path(args.file)
    if not p.exists():
        print(f"ERROR: file not found: {p}")
        return 2
    digest = hashlib.sha256(p.read_bytes()).hexdigest()
    rs = rows()
    for r in rs:
        if r["sha256"] == digest:
            if args.post_url and args.post_url not in r["associated_urls"]:
                r["associated_urls"].append(args.post_url)
                write(rs)
            print(f"unchanged: {r['id']} already registered ({r['media_type']})")
            return 0
    mime = classify(p)
    mid = f"M{len(rs) + 1:04d}"
    rs.append({
        "id": mid, "sha256": digest, "bytes": p.stat().st_size, "mime": mime,
        "media_type": media_kind(mime), "local_path": str(p), "registered_at": now(),
        "associated_urls": [args.post_url] if args.post_url else [],
        "note": args.note or "",
        "access": "local_file_available", "inspected": False,
        "inspection": None,
        "limits": ("No playback/transcription tool is available for video or audio unless the "
                   "environment provides one; such media stays uninspected." if media_kind(mime) in ("video", "audio") else ""),
    })
    write(rs)
    print(f"registered {mid}: {mime} ({media_kind(mime)}), {p.stat().st_size} bytes")
    return 0


def record(args) -> int:
    rs = rows()
    hit = [r for r in rs if r["id"].lower() == args.media_id.lower()]
    if not hit:
        print(f"ERROR: unknown media id {args.media_id}")
        return 2
    r = hit[0]
    if not Path(r["local_path"]).exists():
        print("ERROR: the local file no longer exists; refusing to record an inspection of inaccessible media.")
        return 2
    if args.kind in ("full", "partial") and not args.findings.strip():
        print("ERROR: --findings is required for a full or partial inspection.")
        return 2
    if r["media_type"] in ("video", "audio") and args.kind == "full":
        print("WARNING: full A/V inspection must be supported by an actual playback/transcription tool; "
              "record what was really examined (partial or metadata) if it was not.")
    r["inspected"] = args.kind in ("full", "partial")
    r["inspection"] = {"kind": args.kind, "method": args.method, "findings": args.findings,
                       "inspected_at": now()}
    if args.findings.strip():
        DERIVATIVES.mkdir(parents=True, exist_ok=True)
        (DERIVATIVES / f"{r['id']}.txt").write_text(args.findings, encoding="utf-8")
    write(rs)
    print(f"recorded {r['id']}: kind={args.kind} inspected={r['inspected']}")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("register"); p.add_argument("file"); p.add_argument("--post-url"); p.add_argument("--note")
    sub.add_parser("list"); sub.add_parser("pending")
    p = sub.add_parser("record"); p.add_argument("media_id"); p.add_argument("--method", required=True)
    p.add_argument("--kind", choices=("full", "partial", "metadata"), required=True)
    p.add_argument("--findings", default="")
    args = ap.parse_args()
    if args.cmd == "register":
        return register(args)
    if args.cmd == "record":
        return record(args)
    rs = rows()
    if args.cmd == "pending":
        rs = [r for r in rs if not r["inspected"]]
    for r in rs:
        print(f"{r['id']}  {r['media_type']:<8} inspected={r['inspected']!s:<5} {r['mime']:<22} {r['local_path']}")
    print(f"Total: {len(rs)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
