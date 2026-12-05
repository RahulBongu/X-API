#!/usr/bin/env python3
"""Tests for the provider-independent model layer. No network, no real keys."""
from __future__ import annotations

import json
import os
import sys
import unittest
from unittest import mock
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import model_layer as ml  # noqa: E402


def ok_body(content="hello", tool_calls=None, usage=None):
    msg = {"content": content}
    if tool_calls:
        msg["tool_calls"] = tool_calls
    return json.dumps({"model": "subq-savant-1.4", "choices": [{"message": msg, "finish_reason": "stop"}],
                       "usage": usage or {"prompt_tokens": 10, "completion_tokens": 5, "total_tokens": 15}}).encode()


class TestConfig(unittest.TestCase):
    def test_provider_ids(self):
        self.assertEqual(ml.subq_config().model, "subq-savant-1.4")
        self.assertEqual(ml.subq_config().base_url, "https://api.subq.ai/v1")
        self.assertEqual(ml.subq_config().api_key_env, "SUBQ_API_KEY")
        self.assertEqual(ml.openrouter_config().model, "stealth/tinsel-alpha")
        self.assertEqual(ml.openrouter_config().base_url, "https://openrouter.ai/api/v1")

    def test_availability_reads_env_only(self):
        with mock.patch.dict(os.environ, {}, clear=True):
            self.assertFalse(ml.available(ml.subq_config()))
        with mock.patch.dict(os.environ, {"SUBQ_API_KEY": "sk-test-123"}, clear=True):
            self.assertTrue(ml.available(ml.subq_config()))

    def test_redaction(self):
        with mock.patch.dict(os.environ, {"SUBQ_API_KEY": "sk-secret-value"}, clear=True):
            self.assertEqual(ml.redact("key sk-secret-value here", ml.subq_config()), "key [REDACTED] here")

    def test_config_dict_has_no_key(self):
        with mock.patch.dict(os.environ, {"SUBQ_API_KEY": "sk-secret-value"}, clear=True):
            d = ml.subq_config().to_dict()
            self.assertNotIn("sk-secret-value", json.dumps(d))
            self.assertEqual(d["api_key"], "from_env:SUBQ_API_KEY")


class TestChatClient(unittest.TestCase):
    def setUp(self):
        self.env = mock.patch.dict(os.environ, {"SUBQ_API_KEY": "sk-test"}, clear=True)
        self.env.start()
        self.addCleanup(self.env.stop)

    def client(self, transport, **kw):
        return ml.ChatClient(ml.subq_config(), transport=transport, sleep=lambda s: None, **kw)

    def test_missing_key_raises_without_request(self):
        calls = []
        with mock.patch.dict(os.environ, {}, clear=True):
            c = self.client(lambda *a: calls.append(1) or (200, ok_body()))
            with self.assertRaises(ml.ProviderError) as ctx:
                c.generate([{"role": "user", "content": "hi"}])
        self.assertIn("SUBQ_API_KEY", str(ctx.exception))
        self.assertEqual(calls, [])

    def test_successful_generation_and_usage(self):
        seen = {}

        def transport(url, headers, payload, timeout):
            seen.update(url=url, headers=headers, payload=payload, timeout=timeout)
            return 200, ok_body("answer text")

        c = self.client(transport)
        resp = c.generate([{"role": "user", "content": "hi"}])
        self.assertEqual(resp.text, "answer text")
        self.assertEqual(resp.usage.total_tokens, 15)
        self.assertEqual(seen["url"], "https://api.subq.ai/v1/chat/completions")
        self.assertEqual(seen["headers"]["Authorization"], "Bearer sk-test")
        self.assertEqual(seen["payload"]["model"], "subq-savant-1.4")
        # SubQ fixes temperature at 1 and rejects other values: omit by default.
        self.assertNotIn("temperature", seen["payload"])
        self.assertNotIn("max_tokens", seen["payload"])
        # Documented pricing: $0.10/M input, $0.50/M output.
        self.assertAlmostEqual(resp.usage.cost_usd, (10 * 0.10 + 5 * 0.50) / 1_000_000)
        self.assertEqual(c.usage.total_tokens, 15)

    def test_temperature_and_max_tokens_only_when_requested(self):
        seen = {}

        def transport(url, headers, payload, timeout):
            seen.update(payload=payload)
            return 200, ok_body("x")

        self.client(transport).generate([{"role": "user", "content": "hi"}],
                                        temperature=0.2, max_tokens=64, reasoning_effort="low")
        self.assertEqual(seen["payload"]["temperature"], 0.2)
        self.assertEqual(seen["payload"]["max_tokens"], 64)
        self.assertEqual(seen["payload"]["reasoning_effort"], "low")

    def test_tool_call_parsing(self):
        tc = [{"id": "call_1", "type": "function",
               "function": {"name": "kb_search", "arguments": "{\"query\": \"Bregman\"}"}}]
        c = self.client(lambda *a: (200, ok_body("", tool_calls=tc)))
        resp = c.generate([{"role": "user", "content": "hi"}], tools=[{"type": "function", "function": {"name": "kb_search"}}])
        self.assertEqual(resp.tool_calls[0].name, "kb_search")
        self.assertEqual(resp.tool_calls[0].arguments, {"query": "Bregman"})

    def test_retry_on_429_then_success(self):
        statuses = [429, 200]

        def transport(*a):
            return statuses.pop(0), ok_body("after retry") if statuses == [] else b"rate limited"

        c = self.client(transport)
        resp = c.generate([{"role": "user", "content": "hi"}])
        self.assertEqual(resp.text, "after retry")
        self.assertEqual(c.requests_made, 2)

    def test_no_retry_on_401(self):
        c = self.client(lambda *a: (401, b"unauthorized"))
        with self.assertRaises(ml.ProviderError) as ctx:
            c.generate([{"role": "user", "content": "hi"}])
        self.assertFalse(ctx.exception.retryable)
        self.assertEqual(c.requests_made, 1)

    def test_retries_exhausted_on_500(self):
        c = self.client(lambda *a: (500, b"boom"))
        with self.assertRaises(ml.ProviderError):
            c.generate([{"role": "user", "content": "hi"}])
        self.assertEqual(c.requests_made, 3)

    def test_transport_exception_is_retryable(self):
        n = {"n": 0}

        def transport(*a):
            n["n"] += 1
            if n["n"] < 2:
                raise TimeoutError("timed out")
            return 200, ok_body("recovered")

        c = self.client(transport)
        self.assertEqual(c.generate([{"role": "user", "content": "hi"}]).text, "recovered")

    def test_cancellation(self):
        cancel = ml.CancelToken()
        cancel.cancel("user aborted")
        with mock.patch.dict(os.environ, {"SUBQ_API_KEY": "sk-test"}, clear=True):
            c = ml.ChatClient(ml.subq_config(), cancel=cancel, transport=lambda *a: (200, ok_body()))
            with self.assertRaises(ml.ProviderError):
                c.generate([{"role": "user", "content": "hi"}])

    def test_request_limit(self):
        c = self.client(lambda *a: (200, ok_body()), max_requests=1)
        c.generate([{"role": "user", "content": "hi"}])
        with self.assertRaises(ml.ProviderError):
            c.generate([{"role": "user", "content": "again"}])

    def test_structured_output(self):
        c = self.client(lambda *a: (200, ok_body('{"answer": 42}')))
        self.assertEqual(c.generate_structured([{"role": "user", "content": "hi"}], schema={}), {"answer": 42})

    def test_vision_requires_capability(self):
        with mock.patch.dict(os.environ, {}, clear=True):
            c = ml.ChatClient(ml.openrouter_config(), transport=lambda *a: (200, ok_body("seen")))
            with self.assertRaises(ml.ProviderError) as ctx:
                c.generate_with_image("describe", b"\x89PNG", "image/png")
        self.assertIn("vision", str(ctx.exception))
        cfg = ml.subq_config()
        self.assertTrue(cfg.supports_vision)  # documented image input on Chat Completions
        c2 = ml.ChatClient(cfg, transport=lambda *a: (200, ok_body("a chart")))
        self.assertEqual(c2.generate_with_image("describe", b"\x89PNG", "image/png").text, "a chart")

    def test_mock_client_surface(self):
        m = ml.MockChatClient([ml.ModelResponse(text="one"), ml.ModelResponse(text="two")])
        self.assertEqual(m.generate([], tools=[]).text, "one")
        self.assertEqual(m.generate([], tools=[]).text, "two")


class TestNvidiaProvider(unittest.TestCase):
    """NVIDIA NIM adapter, fully mocked: no network, no real key."""

    ENV = {"NVIDIA_API_KEY": "nv-test-key", "NVIDIA_MODEL": "meta/llama-3.3-70b-instruct"}

    def setUp(self):
        self.env = mock.patch.dict(os.environ, self.ENV, clear=True)
        self.env.start()
        self.addCleanup(self.env.stop)

    def client(self, transport, **kw):
        return ml.ChatClient(ml.nvidia_config(), transport=transport, sleep=lambda s: None, **kw)

    def test_config_and_readiness(self):
        cfg = ml.nvidia_config()
        self.assertEqual(cfg.name, "nvidia")
        self.assertEqual(cfg.base_url, "https://integrate.api.nvidia.com/v1")
        self.assertEqual(cfg.api_key_env, "NVIDIA_API_KEY")
        self.assertEqual(cfg.model, "meta/llama-3.3-70b-instruct")
        self.assertTrue(ml.available(cfg))
        self.assertTrue(ml.ready(cfg))
        self.assertNotIn("nv-test-key", json.dumps(cfg.to_dict()))
        with mock.patch.dict(os.environ, {"NVIDIA_API_KEY": "nv-test-key"}, clear=True):
            self.assertTrue(ml.available(ml.nvidia_config()))
            self.assertFalse(ml.ready(ml.nvidia_config()))  # no model selected

    def test_chat_completion_parsing(self):
        seen = {}

        def transport(url, headers, payload, timeout):
            seen.update(url=url, headers=headers, payload=payload)
            return 200, ok_body("nim answer", usage={"prompt_tokens": 7, "completion_tokens": 3, "total_tokens": 10})

        resp = self.client(transport).generate([{"role": "user", "content": "hi"}])
        self.assertEqual(seen["url"], "https://integrate.api.nvidia.com/v1/chat/completions")
        self.assertEqual(seen["headers"]["Authorization"], "Bearer nv-test-key")
        self.assertEqual(seen["payload"]["model"], "meta/llama-3.3-70b-instruct")
        self.assertEqual(resp.text, "nim answer")
        self.assertEqual(resp.usage.total_tokens, 10)
        self.assertEqual(resp.provider, "nvidia")

    def test_tool_call_parsing(self):
        tc = [{"id": "call_9", "type": "function",
               "function": {"name": "kb_search", "arguments": "{\"query\": \"Bregman\", \"limit\": 2}"}}]
        resp = self.client(lambda *a: (200, ok_body("", tool_calls=tc))).generate(
            [{"role": "user", "content": "hi"}],
            tools=[{"type": "function", "function": {"name": "kb_search"}}])
        self.assertEqual(resp.tool_calls[0].id, "call_9")
        self.assertEqual(resp.tool_calls[0].name, "kb_search")
        self.assertEqual(resp.tool_calls[0].arguments, {"query": "Bregman", "limit": 2})

    def test_auth_failure_not_retried_and_redacted(self):
        c = self.client(lambda *a: (401, b"invalid key nv-test-key"))
        with self.assertRaises(ml.ProviderError) as ctx:
            c.generate([{"role": "user", "content": "hi"}])
        self.assertFalse(ctx.exception.retryable)
        self.assertEqual(c.requests_made, 1)
        self.assertNotIn("nv-test-key", str(ctx.exception))

    def test_retry_on_429(self):
        statuses = [429, 200]

        def transport(*a):
            return statuses.pop(0), (ok_body("ok after retry") if not statuses else b"rate limited")

        c = self.client(transport)
        self.assertEqual(c.generate([{"role": "user", "content": "hi"}]).text, "ok after retry")
        self.assertEqual(c.requests_made, 2)

    def test_missing_key_raises_before_request(self):
        calls = []
        with mock.patch.dict(os.environ, {"NVIDIA_MODEL": "meta/llama-3.3-70b-instruct"}, clear=True):
            c = self.client(lambda *a: calls.append(1) or (200, ok_body()))
            with self.assertRaises(ml.ProviderError) as ctx:
                c.generate([{"role": "user", "content": "hi"}])
        self.assertIn("NVIDIA_API_KEY", str(ctx.exception))
        self.assertEqual(calls, [])


if __name__ == "__main__":
    unittest.main(verbosity=2)
