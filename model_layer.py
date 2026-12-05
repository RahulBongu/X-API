#!/usr/bin/env python3
"""Provider-independent model layer (OpenAI-compatible chat interface).

No new dependencies: HTTP is urllib, configuration is environment variables.
API keys are read at call time and never printed, stored or committed.

Providers
  subq        https://api.subq.ai/v1            model subq-savant-1.4      env SUBQ_API_KEY
  openrouter  https://openrouter.ai/api/v1      model stealth/tinsel-alpha env OPENROUTER_API_KEY

Capabilities are declared per provider and are conservative: a provider is
only treated as vision-capable when its config says so. Availability means the
API key environment variable is present; it does not prove the model works.
"""
from __future__ import annotations

import json
import os
import time
import urllib.error
import urllib.request
from dataclasses import dataclass, field, asdict
from typing import Any, Callable

USER_AGENT = "RohOnChain-Agent/1.0 (model layer)"


@dataclass
class ProviderConfig:
    name: str
    base_url: str
    api_key_env: str
    model: str
    timeout: float = 60.0
    max_retries: int = 2
    backoff: float = 0.5
    max_output_tokens: int | None = None
    supports_tools: bool = True
    supports_structured: bool = True
    supports_vision: bool = False
    input_cost_per_mtok: float | None = None
    output_cost_per_mtok: float | None = None
    cached_cost_per_mtok: float | None = None
    notes: str = ""

    def to_dict(self) -> dict:
        d = asdict(self)
        d["api_key"] = "from_env:" + self.api_key_env
        return d


def subq_config() -> ProviderConfig:
    # Documented at docs.subq.ai (retrieved 2026-12-05): Chat Completions
    # supports function tools, JSON-schema response_format and base64 image
    # input; temperature is fixed at 1; max_tokens should be omitted or >16k.
    return ProviderConfig(name="subq", base_url="https://api.subq.ai/v1",
                          api_key_env="SUBQ_API_KEY", model="subq-savant-1.4",
                          supports_vision=True,
                          input_cost_per_mtok=0.10, output_cost_per_mtok=0.50,
                          cached_cost_per_mtok=0.01,
                          notes="temperature omitted (fixed at 1); max_tokens omitted by default")


def openrouter_config() -> ProviderConfig:
    # Tinsel Alpha is an optional worker; modalities are not assumed.
    return ProviderConfig(name="openrouter", base_url="https://openrouter.ai/api/v1",
                          api_key_env="OPENROUTER_API_KEY", model="stealth/tinsel-alpha",
                          notes="capabilities not verified; vision disabled until documented")


def nvidia_config() -> ProviderConfig:
    # NVIDIA NIM OpenAI-compatible endpoint (docs.api.nvidia.com, 2026-12-05).
    # Model IDs come from the NVIDIA API Catalog and must be selected
    # explicitly: NVIDIA_MODEL, e.g. "meta/llama-3.3-70b-instruct".
    return ProviderConfig(name="nvidia", base_url="https://integrate.api.nvidia.com/v1",
                          api_key_env="NVIDIA_API_KEY",
                          model=os.environ.get("NVIDIA_MODEL", ""),
                          supports_tools=True,
                          supports_vision=os.environ.get("NVIDIA_VISION", "0") == "1",
                          notes="select a catalog model via NVIDIA_MODEL; tools depend on that model")


def provider_config(name: str) -> ProviderConfig:
    if name == "subq":
        return subq_config()
    if name == "openrouter":
        return openrouter_config()
    if name == "nvidia":
        return nvidia_config()
    raise ValueError(f"unknown provider: {name}")


def api_key(cfg: ProviderConfig) -> str | None:
    return os.environ.get(cfg.api_key_env) or None


def available(cfg: ProviderConfig) -> bool:
    return bool(api_key(cfg))


def ready(cfg: ProviderConfig) -> bool:
    """A provider is usable only when its key AND a model ID are configured."""
    return available(cfg) and bool(cfg.model)


def redact(text: str, cfg: ProviderConfig | None = None) -> str:
    key = api_key(cfg) if cfg else None
    if key:
        text = text.replace(key, "[REDACTED]")
    return text


@dataclass
class Usage:
    prompt_tokens: int = 0
    completion_tokens: int = 0
    total_tokens: int = 0
    cached_tokens: int = 0
    reasoning_tokens: int = 0
    cost_usd: float | None = None

    def add(self, other: "Usage") -> None:
        self.prompt_tokens += other.prompt_tokens
        self.completion_tokens += other.completion_tokens
        self.total_tokens += other.total_tokens
        self.cached_tokens += other.cached_tokens
        self.reasoning_tokens += other.reasoning_tokens
        if other.cost_usd is not None:
            self.cost_usd = (self.cost_usd or 0.0) + other.cost_usd

    def to_dict(self) -> dict:
        return asdict(self)


@dataclass
class ToolCall:
    id: str
    name: str
    arguments: dict


@dataclass
class ModelResponse:
    text: str = ""
    tool_calls: list[ToolCall] = field(default_factory=list)
    usage: Usage = field(default_factory=Usage)
    model: str = ""
    provider: str = ""
    latency_ms: int = 0
    finish_reason: str = "stop"
    raw: dict = field(default_factory=dict)


class ProviderError(RuntimeError):
    def __init__(self, message: str, status: int | None = None, retryable: bool = False):
        super().__init__(message)
        self.status = status
        self.retryable = retryable


class CancelToken:
    """Cooperative cancellation for long loops and retries."""

    def __init__(self) -> None:
        self.cancelled = False
        self.reason = ""

    def cancel(self, reason: str = "cancelled") -> None:
        self.cancelled = True
        self.reason = reason

    def raise_if_cancelled(self) -> None:
        if self.cancelled:
            raise ProviderError(f"cancelled: {self.reason}", retryable=False)


# transport(url, headers, payload, timeout) -> (status, body_bytes)
Transport = Callable[[str, dict, dict, float], tuple]


def urllib_transport(url: str, headers: dict, payload: dict, timeout: float) -> tuple:
    req = urllib.request.Request(url, data=json.dumps(payload).encode("utf-8"), headers=headers, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return resp.status, resp.read()
    except urllib.error.HTTPError as exc:
        return exc.code, exc.read() or b""


class ChatClient:
    """Minimal OpenAI-compatible /chat/completions client with retries and limits."""

    def __init__(self, cfg: ProviderConfig, cancel: CancelToken | None = None,
                 transport: Transport | None = None, sleep: Callable[[float], None] | None = None,
                 max_requests: int = 20):
        self.cfg = cfg
        self.cancel = cancel or CancelToken()
        self.transport = transport or urllib_transport
        self.sleep = sleep or time.sleep
        self.max_requests = max_requests
        self.requests_made = 0
        self.usage = Usage()

    # ------------------------------------------------------------------
    def _headers(self) -> dict:
        key = api_key(self.cfg)
        if not key:
            raise ProviderError(f"{self.cfg.api_key_env} is not set; cannot call {self.cfg.name}", retryable=False)
        return {"Authorization": f"Bearer {key}", "Content-Type": "application/json", "User-Agent": USER_AGENT}

    def _payload(self, messages: list[dict], tools: list[dict] | None,
                 temperature: float | None, response_format: dict | None,
                 max_tokens: int | None = None, reasoning_effort: str | None = None) -> dict:
        payload: dict[str, Any] = {"model": self.cfg.model, "messages": messages}
        # SubQ documents temperature as fixed at 1 and rejects other values, so
        # it is only sent when the caller explicitly provides one.
        if temperature is not None:
            payload["temperature"] = temperature
        mt = max_tokens if max_tokens is not None else self.cfg.max_output_tokens
        if mt is not None:
            payload["max_tokens"] = mt
        if reasoning_effort:
            payload["reasoning_effort"] = reasoning_effort
        if tools and self.cfg.supports_tools:
            payload["tools"] = tools
            payload["tool_choice"] = "auto"
        if response_format and self.cfg.supports_structured:
            payload["response_format"] = response_format
        return payload

    def generate(self, messages: list[dict], tools: list[dict] | None = None,
                 temperature: float | None = None, response_format: dict | None = None,
                 max_tokens: int | None = None, reasoning_effort: str | None = None) -> ModelResponse:
        self.cancel.raise_if_cancelled()
        if self.requests_made >= self.max_requests:
            raise ProviderError(f"request limit reached ({self.max_requests})", retryable=False)
        headers = self._headers()
        payload = self._payload(messages, tools, temperature, response_format, max_tokens, reasoning_effort)
        url = self.cfg.base_url.rstrip("/") + "/chat/completions"
        started = time.monotonic()
        last: ProviderError | None = None
        for attempt in range(self.cfg.max_retries + 1):
            self.cancel.raise_if_cancelled()
            self.requests_made += 1
            try:
                status, body = self.transport(url, headers, payload, self.cfg.timeout)
            except Exception as exc:  # noqa: BLE001 - network failures are retryable
                status, body = 0, f"{type(exc).__name__}: {exc}".encode()
            if status == 200:
                return self._parse(body, int((time.monotonic() - started) * 1000))
            detail = redact(body.decode("utf-8", "replace")[:300], self.cfg)
            retryable = status == 0 or status in (408, 409, 429) or 500 <= status < 600
            last = ProviderError(f"{self.cfg.name} HTTP {status}: {detail}", status=status, retryable=retryable)
            if not retryable or attempt >= self.cfg.max_retries:
                break
            self.sleep(self.cfg.backoff * (2 ** attempt))
        raise last or ProviderError("unknown provider failure")

    def _parse(self, body: bytes, latency_ms: int) -> ModelResponse:
        try:
            data = json.loads(body.decode("utf-8", "replace"))
        except json.JSONDecodeError as exc:
            raise ProviderError(f"invalid JSON from provider: {exc}") from exc
        if "error" in data and not data.get("choices"):
            raise ProviderError(redact(str(data["error"])[:300], self.cfg), retryable=False)
        choice = (data.get("choices") or [{}])[0]
        msg = choice.get("message") or {}
        calls = []
        for c in msg.get("tool_calls") or []:
            fn = c.get("function") or {}
            try:
                args = json.loads(fn.get("arguments") or "{}")
            except json.JSONDecodeError:
                args = {"_raw": fn.get("arguments")}
            calls.append(ToolCall(id=c.get("id") or f"call_{len(calls)}", name=fn.get("name") or "", arguments=args))
        u = data.get("usage") or {}
        cached = (u.get("prompt_tokens_details") or {}).get("cached_tokens", 0) or 0
        reasoning = (u.get("completion_tokens_details") or {}).get("reasoning_tokens", 0) or 0
        cost = None
        if self.cfg.input_cost_per_mtok is not None and self.cfg.output_cost_per_mtok is not None:
            cached_rate = self.cfg.cached_cost_per_mtok if self.cfg.cached_cost_per_mtok is not None else self.cfg.input_cost_per_mtok
            cost = ((u.get("prompt_tokens", 0) - cached) * self.cfg.input_cost_per_mtok
                    + cached * cached_rate
                    + u.get("completion_tokens", 0) * self.cfg.output_cost_per_mtok) / 1_000_000
        usage = Usage(prompt_tokens=u.get("prompt_tokens", 0), completion_tokens=u.get("completion_tokens", 0),
                      total_tokens=u.get("total_tokens", 0), cached_tokens=cached,
                      reasoning_tokens=reasoning, cost_usd=cost)
        self.usage.add(usage)
        return ModelResponse(text=msg.get("content") or "", tool_calls=calls, usage=usage,
                             model=data.get("model") or self.cfg.model, provider=self.cfg.name,
                             latency_ms=latency_ms, finish_reason=choice.get("finish_reason") or "stop")

    # ------------------------------------------------------------------
    def generate_structured(self, messages: list[dict], schema: dict) -> dict:
        resp = self.generate(messages, response_format={"type": "json_object"}, temperature=0)
        try:
            return json.loads(resp.text)
        except json.JSONDecodeError as exc:
            raise ProviderError(f"structured output was not valid JSON: {exc}") from exc

    def generate_with_image(self, prompt: str, image_bytes: bytes, mime: str = "image/png") -> ModelResponse:
        if not self.cfg.supports_vision:
            raise ProviderError(f"{self.cfg.name} is not configured as vision-capable; image analysis unavailable",
                                retryable=False)
        import base64
        b64 = base64.b64encode(image_bytes).decode("ascii")
        messages = [{"role": "user", "content": [
            {"type": "text", "text": prompt},
            {"type": "image_url", "image_url": {"url": f"data:{mime};base64,{b64}"}},
        ]}]
        return self.generate(messages)


class MockChatClient:
    """Scripted client implementing the same surface for tests and evaluation."""

    def __init__(self, responses: list[ModelResponse | Callable[[list[dict]], ModelResponse]]):
        self.responses = list(responses)
        self.calls: list[list[dict]] = []
        self.usage = Usage()

    def generate(self, messages: list[dict], tools: list[dict] | None = None, **kw) -> ModelResponse:
        self.calls.append([dict(m) for m in messages])
        if not self.responses:
            return ModelResponse(text="[mock exhausted]", provider="mock")
        r = self.responses.pop(0)
        resp = r(messages) if callable(r) else r
        self.usage.add(resp.usage)
        return resp
