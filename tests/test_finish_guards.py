"""Finish guards: empty completion + missing claims.json (11 Des 2026).

The frame Gemini run ended with a model turn of 0 content + 0 tool
calls after a complete deliverable was written; the loop accepted it
as a finish, claims.json was never written, and the evidence gate
failed with no repair possible. These tests drive _agent_loop with a
scripted fake client: an empty reply must be nudged instead of
accepted as a finish, and a finish without _harness/claims.json must
be refused until the file exists. Both guards are bounded.
"""
import asyncio
import json
import os
import sys
import time
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import harness  # noqa: E402


class FakeSession:
    def __init__(self):
        self.files = {}
        self.final_message = "Nothing delivered yet."
        self.cancelled = False
        self.logs = []

    async def log(self, msg):
        self.logs.append(msg)

    async def usage(self, *args, **kwargs):
        pass

    async def exec(self, command, timeout_sec=120):
        return {"output": "{}", "exit_code": 0}

    async def read_text(self, path):
        if path not in self.files:
            raise FileNotFoundError(path)
        return self.files[path]

    async def write_file(self, path, data):
        self.files[path] = data.decode("utf-8")
        return {"ok": True, "path": path}


class FakeClient:
    model = "fake"

    def __init__(self, script):
        self.script = list(script)
        self.calls = 0

    async def ask(self, messages, tools=None, deadline=None):
        self.calls += 1
        idx = min(self.calls - 1, len(self.script) - 1)
        reply = dict(self.script[idx])
        reply.setdefault("content", "")
        reply.setdefault("usage", {"input_tokens": 0,
                                   "output_tokens": 0,
                                   "cache_read_tokens": 0})
        return reply


def _write(path, content):
    return {"content": "",
            "tool_calls": [{"id": "c", "name": "write_file",
                            "arguments": json.dumps(
                                {"path": path, "content": content})}]}


EMPTY = {"content": "", "tool_calls": []}
CLAIMS = json.dumps([{"claim": "load", "value": 400, "unit": "kN",
                      "source": "schedule.csv"}])


def _run(script):
    session = FakeSession()
    client = FakeClient(script)
    messages = [{"role": "user", "content": "task"}]
    out = asyncio.run(harness._agent_loop(
        session, client, messages, {}, time.monotonic() + 600))
    return session, client, out


class TestFinishGuards(unittest.TestCase):
    def test_empty_reply_is_nudged_not_a_finish(self):
        session, client, messages = _run([
            _write("deliverable.md", "# Report\nLoad: 400 kN.\n"),
            EMPTY,
            _write("_harness/claims.json", CLAIMS),
            {"content": "Done.", "tool_calls": []},
        ])
        self.assertEqual(client.calls, 4)
        self.assertIn("_harness/claims.json", session.files)
        nudges = [m["content"] for m in messages
                  if m["role"] == "user" and "empty" in m["content"]]
        self.assertEqual(len(nudges), 1)

    def test_finish_without_claims_is_refused(self):
        session, client, messages = _run([
            _write("deliverable.md", "# Report\nLoad: 400 kN.\n"),
            {"content": "All done!", "tool_calls": []},
            _write("_harness/claims.json", CLAIMS),
            {"content": "Done.", "tool_calls": []},
        ])
        self.assertEqual(client.calls, 4)
        self.assertIn("_harness/claims.json", session.files)
        nudges = [m["content"] for m in messages
                  if m["role"] == "user"
                  and "Before finishing" in m["content"]]
        self.assertEqual(len(nudges), 1)

    def test_guards_are_bounded(self):
        # Model writes once, then replies empty forever: 3 empty-finish
        # nudges + 2 claims nudges, then the loop must still end.
        session, client, _ = _run([
            _write("deliverable.md", "# Report\n"),
            EMPTY,
        ])
        self.assertEqual(client.calls, 1 + 3 + 2 + 1)
        self.assertNotIn("_harness/claims.json", session.files)


if __name__ == "__main__":
    unittest.main()
