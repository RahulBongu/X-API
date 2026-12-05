#!/usr/bin/env python3
"""Model-powered, tool-using agent loop over the research archive.

The loop is provider-independent: any client with `generate(messages, tools)`
works (ChatClient from model_layer, MockChatClient in tests, or the offline
planner). Tools are real local operations; nothing is simulated.

Safety rules enforced by ToolRuntime:
  * file_read  : paths must resolve inside the workspace root
  * write_file : only inside the designated project root
  * run_tests  : only inside the designated project root; unittest/pytest only
  * fetch_page : X-family hosts blocked; robots.txt respected; per-run cap
  * no tool executes third-party repository code
"""
from __future__ import annotations

import contextlib
import ipaddress
import json
import re
import socket
import subprocess
import sys
import urllib.parse
import urllib.request
import urllib.robotparser
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
import agent  # noqa: E402
import collect  # noqa: E402
import research_kb as kb  # noqa: E402

SYSTEM_PROMPT = """You are a research agent for a local knowledge base of publicly accessible material about an X account.
Rules:
- Always retrieve evidence with kb_search / kb_get_record before making claims about the author.
- Cite every claim with [R####] record IDs exactly as returned by tools.
- Never invent posts, URLs, dates, quotes or record IDs.
- If the archive lacks the answer, say "INSUFFICIENT EVIDENCE" or "NO EVIDENCE" explicitly.
- Distinguish author-attributed statements from independent verification and analyst interpretation.
- Media references are not media analysis; never claim an image or video was examined unless a tool actually did so.
- X hosts are blocked. Never attempt to access x.com, twitter.com, t.co or twimg.com.
- Keep answers short and source-linked."""


# ---------------------------------------------------------------------------
# tool runtime
# ---------------------------------------------------------------------------


class ToolRuntime:
    def __init__(self, workspace: Path = ROOT, project_root: Path | None = None,
                 allow_network: bool = False, max_fetch: int = 3, timeout: int = 60,
                 db_path: Path | None = None):
        self.workspace = Path(workspace).resolve()
        self.project_root = Path(project_root).resolve() if project_root else None
        self.allow_network = allow_network
        self.max_fetch = max_fetch
        self.timeout = timeout
        self.db_path = Path(db_path) if db_path else None
        self.fetches = 0
        self.calls: list[dict] = []

    @contextlib.contextmanager
    def _db(self):
        """Bind the knowledge-base module to this runtime's target database only."""
        old = kb.DB
        if self.db_path:
            kb.DB = self.db_path
        try:
            yield
        finally:
            kb.DB = old

    # -- path guards ------------------------------------------------------
    def _inside(self, base: Path, path: str) -> Path:
        p = (base / path).resolve() if not Path(path).is_absolute() else Path(path).resolve()
        if p != base and base not in p.parents:
            raise PermissionError(f"path escapes {base}: {path}")
        return p

    # -- tool implementations ---------------------------------------------
    def kb_search(self, query: str, limit: int = 5) -> dict:
        with self._db():
            con = kb.connect()
            try:
                return agent.tool_search_kb(con, query, min(int(limit), 10))
            finally:
                con.close()

    def kb_get_record(self, record_id: str) -> dict:
        with self._db():
            con = kb.connect()
            try:
                return agent.tool_get_record(con, record_id)
            finally:
                con.close()

    def kb_coverage(self) -> dict:
        return agent.tool_coverage()

    def kb_conflicts(self, subject: str | None = None) -> dict:
        terms = [subject.lower()] if subject else None
        return agent.tool_conflicts(terms)

    def kb_card(self, card_id: str | None = None) -> dict:
        return agent.tool_show_card(card_id)

    def kb_media(self) -> dict:
        return agent.tool_media()

    def missing_reference(self, question: str) -> str | None:
        with self._db():
            con = kb.connect()
            try:
                return kb.absent_reference(con, question)
            finally:
                con.close()

    def file_read(self, path: str, max_chars: int = 4000) -> dict:
        p = self._inside(self.workspace, path)
        if any(part == ".git" for part in p.relative_to(self.workspace).parts):
            return {"error": "reading .git internals is not permitted"}
        if not p.exists() or not p.is_file():
            return {"error": f"file not found: {path}"}
        if p.stat().st_size > 2_000_000:
            return {"error": "file too large"}
        text = p.read_text(encoding="utf-8", errors="replace")
        return {"path": str(p.relative_to(self.workspace)), "chars": len(text), "text": text[:max_chars]}

    def fetch_page(self, url: str) -> dict:
        if not self.allow_network:
            return {"error": "network access is disabled for this run (start with --allow-network)"}
        ok, reason = collect.is_permitted(url)
        if not ok:
            return {"error": f"blocked: {reason}"}
        if self.fetches >= self.max_fetch:
            return {"error": f"fetch limit reached ({self.max_fetch})"}
        p = urllib.parse.urlparse(url)
        # SSRF guard: never fetch loopback/private/link-local/reserved hosts.
        try:
            infos = socket.getaddrinfo(p.hostname, p.port or (443 if p.scheme == "https" else 80))
            for info in infos:
                ip = ipaddress.ip_address(info[4][0])
                if (ip.is_private or ip.is_loopback or ip.is_link_local or ip.is_reserved
                        or ip.is_multicast or ip.is_unspecified):
                    return {"error": f"blocked: host resolves to non-public address {ip}"}
        except (socket.gaierror, ValueError) as exc:
            return {"error": f"blocked: cannot resolve host ({exc})"}
        try:
            robots = urllib.robotparser.RobotFileParser()
            robots.set_url(f"{p.scheme}://{p.netloc}/robots.txt")
            robots.read()
            if not robots.can_fetch("RohOnChain-Agent", url):
                return {"error": "robots.txt disallows fetching"}
        except Exception:  # noqa: BLE001 - missing robots.txt means allowed
            pass
        self.fetches += 1
        req = urllib.request.Request(url, headers={"User-Agent": "RohOnChain-Agent/1.0"})
        try:
            with urllib.request.urlopen(req, timeout=self.timeout) as resp:
                body = resp.read(2_000_000).decode("utf-8", "replace")
                return {"url": url, "status": resp.status, "chars": len(body),
                        "text": collect.strip_tags(body)[:5000] if "<html" in body.lower() else body[:5000]}
        except Exception as exc:  # noqa: BLE001
            return {"error": f"{type(exc).__name__}: {exc}"}

    def write_file(self, path: str, content: str) -> dict:
        if not self.project_root:
            return {"error": "no designated project root; writing is disabled"}
        p = self._inside(self.project_root, path)
        if len(content) > 200_000:
            return {"error": "content too large"}
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(content, encoding="utf-8")
        return {"written": str(p.relative_to(self.project_root)), "bytes": len(content.encode())}

    def run_tests(self, command: list[str] | None = None) -> dict:
        if not self.project_root:
            return {"error": "no designated project root; test execution is disabled"}
        cmd = command or [sys.executable or "py", "-m", "unittest", "discover", "-s", ".", "-v"]
        allowed = (len(cmd) >= 3 and Path(cmd[0]).name.lower() in ("python", "python.exe", "py", "py.exe")
                   and cmd[1] == "-m" and cmd[2] in ("unittest", "pytest"))
        if not allowed:
            return {"error": "only 'python -m unittest' or 'python -m pytest' are allowed"}
        try:
            proc = subprocess.run(cmd, cwd=str(self.project_root), capture_output=True, text=True,
                                  encoding="utf-8", errors="replace", timeout=min(self.timeout * 2, 180))
        except subprocess.TimeoutExpired:
            return {"error": "tests timed out"}
        out = (proc.stdout or "") + (proc.stderr or "")
        ran = re.search(r"Ran (\d+) tests?", out)
        return {"command": cmd, "returncode": proc.returncode, "tests_run": int(ran.group(1)) if ran else None,
                "passed": proc.returncode == 0, "output_tail": out[-2000:]}

    # -- schemas ----------------------------------------------------------
    SPECS = [
        ("kb_search", "Full-text search over source records. Returns records with ID, URL, date, evidence tier, completeness and verification.", {"query": {"type": "string"}, "limit": {"type": "integer", "minimum": 1, "maximum": 10}}, ["query"]),
        ("kb_get_record", "Look up one record's metadata and excerpt.", {"record_id": {"type": "string", "pattern": "^R[0-9]{4}$"}}, ["record_id"]),
        ("kb_coverage", "Gap dispositions, coverage counts and media inspection counts.", {}, []),
        ("kb_conflicts", "Preserved conflicting observations, optionally filtered by subject.", {"subject": {"type": "string"}}, []),
        ("kb_card", "List technical cards or show one card by ID.", {"card_id": {"type": "string"}}, []),
        ("kb_media", "Media reference counts and how many media were actually inspected.", {}, []),
        ("file_read", "Read a text file inside the research workspace.", {"path": {"type": "string"}}, ["path"]),
        ("fetch_page", "Fetch ONE permitted public page (X-family hosts blocked, robots.txt respected). Only when network is enabled.", {"url": {"type": "string"}}, ["url"]),
        ("write_file", "Write a file inside the designated project root only.", {"path": {"type": "string"}, "content": {"type": "string"}}, ["path", "content"]),
        ("run_tests", "Run unittest or pytest inside the designated project root only.", {"command": {"type": "array", "items": {"type": "string"}}}, []),
    ]

    def specs(self) -> list[dict]:
        return [{"type": "function", "function": {"name": n, "description": d, "parameters": {
            "type": "object", "properties": props, "required": req}}} for n, d, props, req in self.SPECS]

    def call(self, name: str, args: dict) -> dict:
        entry = {"tool": name, "args": args}
        fn = getattr(self, name, None)
        if not callable(fn) or name.startswith("_"):
            entry["result"] = {"error": f"unknown tool: {name}"}
        else:
            try:
                entry["result"] = fn(**args)
            except Exception as exc:  # noqa: BLE001
                entry["result"] = {"error": f"{type(exc).__name__}: {exc}"}
        self.calls.append(entry)
        return entry["result"]


# ---------------------------------------------------------------------------
# the loop
# ---------------------------------------------------------------------------


def compact(obj, limit: int = 1200):
    """Truncate long strings without breaking JSON structure."""
    if isinstance(obj, str):
        return obj if len(obj) <= limit else obj[:limit] + " …[truncated]"
    if isinstance(obj, dict):
        return {k: compact(v, limit) for k, v in obj.items()}
    if isinstance(obj, list):
        return [compact(v, limit) for v in obj]
    return obj


class AgentLoop:
    def __init__(self, client, runtime: ToolRuntime, max_steps: int = 8, max_tool_calls: int = 12,
                 cancel=None, memory: bool = True, system_prompt: str = SYSTEM_PROMPT,
                 guard=None, max_context_chars: int = 300_000):
        self.client = client
        self.runtime = runtime
        self.max_steps = max_steps
        self.max_tool_calls = max_tool_calls
        self.cancel = cancel
        self.memory = memory
        self.system_prompt = system_prompt
        self.guard = guard
        self.max_context_chars = max_context_chars

    @staticmethod
    def _size(messages: list[dict]) -> int:
        return sum(len(str(m.get("content") or "")) for m in messages)

    def _trim(self, messages: list[dict]) -> list[dict]:
        """Drop oldest exchanges (never the system/user head) to bound context."""
        messages = list(messages)
        while self._size(messages) > self.max_context_chars and len(messages) > 2:
            i = 2
            if messages[i].get("role") == "assistant" and messages[i].get("tool_calls"):
                del messages[i]
                while i < len(messages) and messages[i].get("role") == "tool":
                    del messages[i]
            else:
                del messages[i]
        return messages

    def _records_seen(self) -> set[str]:
        seen = set()
        for c in self.runtime.calls:
            res = c["result"]
            for r in (res.get("results") or []) if isinstance(res, dict) else []:
                if r.get("id"):
                    seen.add(r["id"])
            if isinstance(res, dict) and res.get("record", {}).get("id"):
                seen.add(res["record"]["id"])
        return seen

    def _validate_citations(self, text: str) -> dict:
        cited = sorted(set(re.findall(r"\[(R\d{4})\]", text or "")))
        seen = self._records_seen()
        unknown = [c for c in cited if c not in seen]
        return {"cited": cited, "retrieved": sorted(seen), "unknown": unknown, "valid": not unknown}

    def run(self, request: str) -> dict:
        if self.guard:
            message = self.guard(request)
            if message:
                out = {"request": request, "answer": message, "steps": 0, "tool_calls": 0,
                       "tool_errors": 0, "stopped": "no_evidence",
                       "citation_check": {"cited": [], "retrieved": [], "unknown": [], "valid": True},
                       "usage": None, "provider": "guard", "tools_used": []}
                if self.memory:
                    agent.memory_add({"question": request, "source_ids": [],
                                      "evidence_label": "NO EVIDENCE", "tools_used": [],
                                      "target": "account:rohonchain"})
                return out
        messages = [{"role": "system", "content": self.system_prompt},
                    {"role": "user", "content": request}]
        steps, tool_calls, usage = 0, 0, None
        stopped = "max_steps"
        final = ""
        while steps < self.max_steps:
            if self.cancel:
                self.cancel.raise_if_cancelled()
            steps += 1
            resp = self.client.generate(self._trim(messages), tools=self.runtime.specs())
            usage = getattr(self.client, "usage", None)
            if resp.tool_calls:
                if tool_calls >= self.max_tool_calls:
                    stopped = "tool_limit"
                    break
                messages.append({"role": "assistant", "content": resp.text or "",
                                 "tool_calls": [{"id": c.id, "type": "function",
                                                 "function": {"name": c.name, "arguments": json.dumps(c.arguments)}} for c in resp.tool_calls]})
                for call in resp.tool_calls:
                    if tool_calls >= self.max_tool_calls:
                        break
                    tool_calls += 1
                    result = self.runtime.call(call.name, call.arguments or {})
                    messages.append({"role": "tool", "tool_call_id": call.id, "name": call.name,
                                     "content": json.dumps(compact(result), ensure_ascii=False)})
                continue
            if resp.text:
                final = resp.text
                stopped = "answer"
                break
        report = self._validate_citations(final)
        tool_errors = sum(1 for c in self.runtime.calls if isinstance(c.get("result"), dict) and "error" in c["result"])
        out = {"request": request, "answer": final, "steps": steps, "tool_calls": tool_calls,
               "tool_errors": tool_errors,
               "stopped": stopped, "citation_check": report,
               "usage": usage.to_dict() if usage else None,
               "provider": getattr(self.client, "cfg", None).name if getattr(self.client, "cfg", None) else "offline/mock",
               "tools_used": [c["tool"] for c in self.runtime.calls]}
        if self.memory and final:
            agent.memory_add({"question": request, "source_ids": report["retrieved"],
                              "evidence_label": "AGENT LOOP", "tools_used": out["tools_used"],
                              "target": "account:rohonchain"})
        return out


# ---------------------------------------------------------------------------
# offline planner implementing the same client surface
# ---------------------------------------------------------------------------


class OfflinePlannerClient:
    """Deterministic client: plans tool calls from the question, then answers
    from the tool results using the archive's existing synthesis. No model."""

    # archive plan step -> (runtime tool, argument mapping)
    STEP_MAP = {
        "search_kb": ("kb_search", lambda a: {"query": a.get("query", ""), "limit": int(a.get("limit", 5))}),
        "get_record": ("kb_get_record", lambda a: {"record_id": a["record_id"]}),
        "show_card": ("kb_card", lambda a: {"card_id": a.get("card_id")}),
        "conflicts": ("kb_conflicts", lambda a: {"subject": " ".join(a.get("subject_terms") or []) or None}),
        "coverage": ("kb_coverage", lambda a: {}),
        "media": ("kb_media", lambda a: {}),
    }

    def __init__(self):
        self.stage = 0
        self.plan: list[dict] = []
        self.usage = None

    def generate(self, messages: list[dict], tools: list[dict] | None = None, **kw):
        from model_layer import ModelResponse, ToolCall
        if self.stage == 0:
            question = next(m["content"] for m in messages if m["role"] == "user")
            self.plan = agent.plan(question)
            self.stage = 1
            calls = []
            for i, s in enumerate(self.plan):
                mapped = self.STEP_MAP.get(s["tool"])
                if not mapped:
                    continue
                name, argfn = mapped
                try:
                    args = argfn(s["args"])
                except (KeyError, TypeError):
                    args = {}
                calls.append(ToolCall(id=f"call_{i}", name=name, arguments=args))
            return ModelResponse(tool_calls=calls, provider="offline-planner")
        results = []
        for m in messages:
            if m.get("role") == "tool":
                try:
                    results.append(json.loads(m["content"]))
                except (json.JSONDecodeError, TypeError):
                    pass
        question = next(m["content"] for m in messages if m["role"] == "user")
        synth = agent.synthesize(question, results)
        lines = [f"EVIDENCE LABEL: {synth['evidence_label']}"] + synth["answer"]
        if synth["sources"]:
            lines.append("SOURCES:")
            for s in synth["sources"]:
                lines.append(f"[{s['id']}] {s['url']} (date={s['date'] or 'unknown'}, {s['tier']}/{s['completeness']}, {s['verification']})")
        self.stage = 2
        return ModelResponse(text="\n".join(lines), provider="offline-planner")
