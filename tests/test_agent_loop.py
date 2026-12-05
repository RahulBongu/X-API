#!/usr/bin/env python3
"""Tests for the tool-using agent loop, tool safety and build integration."""
from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import agent  # noqa: E402
import agent_loop  # noqa: E402
from model_layer import MockChatClient, ModelResponse, ToolCall  # noqa: E402

SANDBOX = ROOT / "sandbox" / "citation_checker"


class TestToolRuntime(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self.tmp.name)
        self.proj = self.dir / "proj"
        self.proj.mkdir()
        self.rt = agent_loop.ToolRuntime(workspace=ROOT, project_root=self.proj)

    def tearDown(self):
        self.tmp.cleanup()

    def test_specs_only_real_tools(self):
        names = {s["function"]["name"] for s in self.rt.specs()}
        for n in names:
            self.assertTrue(callable(getattr(self.rt, n, None)), n)
        self.assertNotIn("web_search", names)  # not available, so not exposed
        self.assertIn("kb_search", names)

    def test_kb_search_returns_real_records(self):
        res = self.rt.call("kb_search", {"query": "Bregman projection", "limit": 3})
        ids = [r["id"] for r in res["results"]]
        self.assertTrue(ids)
        self.assertIn("R0039", ids)
        self.assertTrue(all(r["canonical_url"].startswith("https://") for r in res["results"]))

    def test_file_read_restricted_to_workspace(self):
        ok = self.rt.call("file_read", {"path": "README.md"})
        self.assertIn("text", ok)
        esc = self.rt.call("file_read", {"path": "../outside.txt"})
        self.assertIn("error", esc)

    def test_write_file_restricted_to_project(self):
        w = self.rt.call("write_file", {"path": "new.txt", "content": "hello"})
        self.assertEqual(w["written"], "new.txt")
        bad = self.rt.call("write_file", {"path": "../escape.txt", "content": "x"})
        self.assertIn("error", bad)
        self.assertFalse((self.dir / "escape.txt").exists())

    def test_run_tests_command_allowlist(self):
        bad = self.rt.call("run_tests", {"command": ["cmd", "/c", "del", "*"]})
        self.assertIn("error", bad)

    def test_fetch_blocked_by_default(self):
        res = self.rt.call("fetch_page", {"url": "https://arxiv.org/abs/2508.03474"})
        self.assertIn("disabled", res["error"])

    def test_fetch_x_host_blocked_even_with_network(self):
        rt = agent_loop.ToolRuntime(allow_network=True)
        for url in ("https://x.com/RohOnChain", "https://twitter.com/i/web/status/1", "https://t.co/x"):
            self.assertIn("blocked", rt.call("fetch_page", {"url": url})["error"])

    def test_unknown_tool_is_error(self):
        self.assertIn("unknown", self.rt.call("rm_rf", {})["error"])


class TestAgentLoop(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self._memory = agent.MEMORY
        agent.MEMORY = Path(self.tmp.name) / "memory.jsonl"
        self.rt = agent_loop.ToolRuntime(workspace=ROOT, project_root=SANDBOX)

    def tearDown(self):
        agent.MEMORY = self._memory
        self.tmp.cleanup()

    def test_tool_result_enters_next_step(self):
        client = MockChatClient([
            ModelResponse(tool_calls=[ToolCall(id="c1", name="kb_search", arguments={"query": "Bregman projection", "limit": 3})]),
            ModelResponse(text="Bregman projection is used for arbitrage removal [R0039] https://ar5iv.labs.arxiv.org/html/1606.02825"),
        ])
        out = agent_loop.AgentLoop(client, self.rt, memory=False).run("What about Bregman?")
        self.assertEqual(out["tool_calls"], 1)
        self.assertEqual(out["tools_used"], ["kb_search"])
        self.assertTrue(out["citation_check"]["valid"])
        # The second model call must contain the tool output.
        second = client.calls[1]
        tool_msgs = [m for m in second if m.get("role") == "tool"]
        self.assertTrue(tool_msgs)
        self.assertIn("R0039", tool_msgs[0]["content"])

    def test_unknown_citation_flagged(self):
        client = MockChatClient([
            ModelResponse(tool_calls=[ToolCall(id="c1", name="kb_search", arguments={"query": "Bregman", "limit": 3})]),
            ModelResponse(text="Claim [R9999] with no evidence."),
        ])
        out = agent_loop.AgentLoop(client, self.rt, memory=False).run("q")
        self.assertFalse(out["citation_check"]["valid"])
        self.assertIn("R9999", out["citation_check"]["unknown"])

    def test_tool_failure_reported(self):
        client = MockChatClient([
            ModelResponse(tool_calls=[ToolCall(id="c1", name="kb_get_record", arguments={"record_id": "R9999"})]),
            ModelResponse(text="The record was not found."),
        ])
        out = agent_loop.AgentLoop(client, self.rt, memory=False).run("q")
        self.assertEqual(out["tools_used"], ["kb_get_record"])
        joined = json.dumps(self.rt.calls, ensure_ascii=False)
        self.assertIn("false", joined.lower())

    def test_max_steps_and_tool_budget(self):
        always = lambda messages: ModelResponse(tool_calls=[ToolCall(id="c", name="kb_coverage", arguments={})])
        client = MockChatClient([always] * 10)
        out = agent_loop.AgentLoop(client, self.rt, max_steps=3, max_tool_calls=2, memory=False).run("q")
        self.assertEqual(out["steps"], 3)
        self.assertEqual(out["tool_calls"], 2)
        self.assertEqual(out["stopped"], "tool_limit")

    def test_offline_planner_end_to_end(self):
        client = agent_loop.OfflinePlannerClient()
        out = agent_loop.AgentLoop(client, self.rt, memory=False).run("What is the mutual exclusion constraint defect?")
        self.assertEqual(out["stopped"], "answer")
        self.assertIn("R0042", out["answer"])
        self.assertTrue(out["citation_check"]["valid"])

    def test_build_task_in_project(self):
        import shutil
        with tempfile.TemporaryDirectory() as d:
            proj = Path(d) / "proj"
            shutil.copytree(SANDBOX, proj)
            rt = agent_loop.ToolRuntime(workspace=ROOT, project_root=proj)
            client = MockChatClient([
                ModelResponse(tool_calls=[
                    ToolCall(id="w", name="write_file", arguments={"path": "generated_feature.py", "content": "def double(x):\n    return 2 * x\n"}),
                    ToolCall(id="t", name="run_tests", arguments={"command": [sys.executable or "py", "-m", "unittest", "discover", "-s", ".", "-v"]}),
                ]),
                ModelResponse(text="Implemented and tested."),
            ])
            out = agent_loop.AgentLoop(client, rt, memory=False).run("build a small feature")
            self.assertEqual(out["tools_used"], ["write_file", "run_tests"])
            self.assertTrue(rt.calls[0]["result"].get("written"))
            test_result = rt.calls[1]["result"]
            self.assertIn("tests_run", test_result)
            self.assertTrue(test_result["passed"])

    def test_guard_blocks_absent_period(self):
        client = MockChatClient([ModelResponse(text="should not be called")])
        out = agent_loop.AgentLoop(client, self.rt, memory=False,
                                   guard=self.rt.missing_reference).run("What did the author post in December 2026?")
        self.assertEqual(out["stopped"], "no_evidence")
        self.assertIn("NO EVIDENCE", out["answer"])
        self.assertEqual(out["tool_calls"], 0)
        self.assertEqual(client.calls, [])

    def test_cancellation_stops_loop(self):
        from model_layer import CancelToken, ProviderError
        cancel = CancelToken()
        cancel.cancel("test")
        client = MockChatClient([ModelResponse(text="never")])
        with self.assertRaises(ProviderError):
            agent_loop.AgentLoop(client, self.rt, cancel=cancel, memory=False).run("q")


if __name__ == "__main__":
    unittest.main(verbosity=2)
