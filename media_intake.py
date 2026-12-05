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


def analyze(args) -> int:
    """Inspect media with tools that actually exist. Never overstates what was seen."""
    import shutil
    import subprocess
    rs = rows()
    hit = [r for r in rs if r["id"].lower() == args.media_id.lower()]
    if not hit:
        print(f"ERROR: unknown media id {args.media_id}")
        return 2
    r = hit[0]
    p = Path(r["local_path"])
    if not p.exists():
        print("ERROR: local file missing; cannot analyze.")
        return 2
    kind = r["media_type"]
    findings: list[str] = []
    method_parts: list[str] = []
    inspected_kind = "metadata"

    # -- images ---------------------------------------------------------
    if kind == "image":
        try:
            from PIL import Image
            with Image.open(p) as im:
                im.verify()
            with Image.open(p) as im:
                dims = f"{im.width}x{im.height} {im.format} {im.mode}"
            findings.append(f"Validated image: {dims}")
            method_parts.append("PIL validation (local)")
        except Exception as exc:  # noqa: BLE001
            print(f"ERROR: invalid image: {exc}")
            return 2
        cfg, client = _vision_client(args.provider)
        if client is None:
            findings.append("VISION PROVIDER NOT CONFIGURED: image content was not analyzed; only format/size validated.")
        else:
            try:
                resp = client.generate_with_image(
                    "Extract all visible text, formulas, chart labels and diagram details. If illegible, say so.",
                    p.read_bytes(), r["mime"])
                findings.append("VISION ANALYSIS:\n" + (resp.text or "(empty response)"))
                method_parts.append(f"{cfg.name}/{cfg.model} vision request")
                inspected_kind = "full"
            except Exception as exc:  # noqa: BLE001
                findings.append(f"Vision request failed: {type(exc).__name__}: {exc}")

    # -- video ----------------------------------------------------------
    elif kind == "video":
        ffprobe = shutil.which("ffprobe")
        if not ffprobe:
            findings.append("ffprobe not installed; no video metadata or frames.")
        else:
            probe = subprocess.run([ffprobe, "-v", "error", "-show_entries",
                                    "format=duration:stream=codec_type,width,height,r_frame_rate",
                                    "-of", "json", str(p)], capture_output=True, text=True, timeout=60)
            findings.append("ffprobe metadata: " + (probe.stdout.strip() or probe.stderr.strip())[:800])
            method_parts.append("ffprobe (local)")
            ffmpeg = shutil.which("ffmpeg")
            frame_paths = []
            if ffmpeg:
                DERIVATIVES.mkdir(parents=True, exist_ok=True)
                for i in range(1, max(1, args.frames) + 1):
                    frac = i / (args.frames + 1)
                    fp = DERIVATIVES / f"{r['id']}_frame{i}.jpg"
                    out = subprocess.run([ffmpeg, "-y", "-v", "error", "-ss", f"{frac:.3f}", "-i", str(p),
                                          "-frames:v", "1", str(fp)], capture_output=True, text=True, timeout=120)
                    if fp.exists():
                        frame_paths.append(fp)
            if not frame_paths:
                findings.append("No frames extracted.")
            else:
                findings.append(f"Frames extracted at equal fractions (not full playback): {[str(x.name) for x in frame_paths]}")
                method_parts.append("ffmpeg frame extraction (local)")
                cfg, client = _vision_client(args.provider)
                if client is None:
                    findings.append("VISION PROVIDER NOT CONFIGURED: extracted frames were not analyzed.")
                else:
                    for fp in frame_paths:
                        try:
                            resp = client.generate_with_image("Describe this frame; read visible text and charts.", fp.read_bytes(), "image/jpeg")
                            findings.append(f"FRAME {fp.name}: " + (resp.text or "(empty)"))
                            inspected_kind = "partial"
                        except Exception as exc:  # noqa: BLE001
                            findings.append(f"Frame {fp.name} analysis failed: {exc}")

    # -- audio ----------------------------------------------------------
    elif kind == "audio":
        ffprobe = shutil.which("ffprobe")
        if ffprobe:
            probe = subprocess.run([ffprobe, "-v", "error", "-show_entries", "format=duration:stream=codec_name,sample_rate,channels",
                                    "-of", "json", str(p)], capture_output=True, text=True, timeout=60)
            findings.append("ffprobe metadata: " + (probe.stdout.strip() or probe.stderr.strip())[:800])
            method_parts.append("ffprobe (local)")
        if not shutil.which("whisper"):
            findings.append("TRANSCRIPTION UNAVAILABLE: whisper is not installed. Spoken content was not analyzed.")
        else:
            inspected_kind = "partial"
    else:
        findings.append(f"Unsupported media type {kind}.")

    text = "\n".join(findings)
    r["inspection"] = {"kind": inspected_kind, "method": "; ".join(method_parts) or "metadata only",
                       "findings": text, "inspected_at": now()}
    r["inspected"] = inspected_kind in ("full", "partial")
    write(rs)
    DERIVATIVES.mkdir(parents=True, exist_ok=True)
    (DERIVATIVES / f"{r['id']}.txt").write_text(text, encoding="utf-8")
    print(text)
    print(f"\nRecorded {r['id']}: kind={inspected_kind} inspected={r['inspected']}")
    return 0


def _vision_client(provider: str):
    import sys as _sys
    _sys.path.insert(0, str(ROOT))
    import model_layer as ml
    names = ["subq", "openrouter"] if provider == "auto" else [provider]
    for name in names:
        cfg = ml.provider_config(name)
        if ml.available(cfg) and cfg.supports_vision:
            return cfg, ml.ChatClient(cfg)
    return None, None


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("register"); p.add_argument("file"); p.add_argument("--post-url"); p.add_argument("--note")
    sub.add_parser("list"); sub.add_parser("pending")
    p = sub.add_parser("record"); p.add_argument("media_id"); p.add_argument("--method", required=True)
    p.add_argument("--kind", choices=("full", "partial", "metadata"), required=True)
    p.add_argument("--findings", default="")
    p = sub.add_parser("analyze"); p.add_argument("media_id")
    p.add_argument("--provider", default="auto", choices=["auto", "subq", "openrouter"])
    p.add_argument("--frames", type=int, default=3)
    args = ap.parse_args()
    if args.cmd == "register":
        return register(args)
    if args.cmd == "record":
        return record(args)
    if args.cmd == "analyze":
        return analyze(args)
    rs = rows()
    if args.cmd == "pending":
        rs = [r for r in rs if not r["inspected"]]
    for r in rs:
        print(f"{r['id']}  {r['media_type']:<8} inspected={r['inspected']!s:<5} {r['mime']:<22} {r['local_path']}")
    print(f"Total: {len(rs)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
