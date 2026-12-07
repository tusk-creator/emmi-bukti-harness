"""Mock end-to-end test: fake evaluator + fake model, real serve.py.

No Kaggle account, no model API key, no Docker, no HF dataset.
The fake evaluator runs commands in a temp workdir and answers the
protocol; the fake model server returns a scripted OpenAI-compatible
reply sequence:
  1. bash `ls` (to prove exec works)
  2. write_file deliverable.md
  3. write_file _harness/claims.json (one quoted claim, one recomputed claim)
  4. final message, no tool calls
The harness must then run the evidence gate, write EVIDENCE.md, and
send `done`. The test asserts the deliverable + evidence files exist
and the quoted claim is VERIFIED.
"""
import asyncio
import base64
import json
import os
import subprocess
import sys
import tempfile
import threading
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import websockets  # noqa: E402

ENTRY = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MODEL_SCRIPT = [
    # 1. exec
    {"content": "",
     "tool_calls": [{"id": "c1", "name": "bash",
                     "arguments": json.dumps({"command": "ls -la"})}]},
    # 2. write deliverable
    {"content": "",
     "tool_calls": [{"id": "c2", "name": "write_file",
                     "arguments": json.dumps({
                         "path": "deliverable.md",
                         "content": "# Seismic diaphragm check\n\n"
                                    "Wall thickness: 200 mm (notes.txt:1).\n"
                                    "Total load: 400 kN (schedule.csv).\n"})}]},
    # 3. write claims
    {"content": "",
     "tool_calls": [{"id": "c3", "name": "write_file",
                     "arguments": json.dumps({
                         "path": "_harness/claims.json",
                         "content": json.dumps([
                             {"claim": "wall thickness", "value": 200,
                              "unit": "mm", "source": "notes.txt:1"},
                             {"claim": "total load", "value": 400,
                              "unit": "kN", "source": "schedule.csv",
                              "recompute": "csv:schedule.csv:load_kN"},
                         ])} )}]},
    # 4. finish
    {"content": "Deliverable written: deliverable.md with 2 evidenced claims.",
     "tool_calls": []},
]


class FakeModelHandler(BaseHTTPRequestHandler):
    step = 0
    script = MODEL_SCRIPT

    def log_message(self, *args):  # noqa: D102
        pass

    def do_POST(self):  # noqa: D102, N802
        length = int(self.headers.get("Content-Length", 0))
        self.rfile.read(length)
        idx = min(FakeModelHandler.step, len(FakeModelHandler.script) - 1)
        FakeModelHandler.step += 1
        reply = FakeModelHandler.script[idx]
        tool_calls = [
            {"id": tc["id"], "type": "function",
             "function": {"name": tc["name"], "arguments": tc["arguments"]}}
            for tc in reply["tool_calls"]
        ]
        body = json.dumps({
            "id": "chatcmpl-test",
            "choices": [{
                "index": 0,
                "finish_reason": "tool_calls" if tool_calls else "stop",
                "message": {"role": "assistant",
                            "content": reply["content"] or None,
                            "tool_calls": tool_calls or None},
            }],
            "usage": {"prompt_tokens": 100, "completion_tokens": 50,
                      "total_tokens": 150},
        }).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


async def fake_evaluator(uri: str, workdir: str, done_future: asyncio.Future):
    """A minimal evaluator: sends the task, answers protocol requests."""
    async with websockets.connect(uri, max_size=16 * 2**20) as ws:
        await ws.send(json.dumps({
            "type": "task", "protocol": 1, "session": "mock-session",
            "instruction": "Check the seismic diaphragm. Write deliverable.md.",
            "workdir": "/app",
            "limits": {"agent_timeout_sec": 600, "exec_timeout_sec": 60,
                       "max_output_bytes": 100000, "max_write_bytes": 10000000},
            "mcp_servers": [],
        }))
        async for raw in ws:
            msg = json.loads(raw)
            mtype = msg.get("type")
            if mtype == "done":
                done_future.set_result(msg.get("final_message", ""))
                return
            if mtype == "error":
                done_future.set_result(f"ERROR: {msg.get('message')}")
                return
            if mtype in ("log", "usage"):
                continue
            if mtype != "result":
                rid = msg.get("id")
                if rid is None:
                    continue
            rid = msg.get("id")
            if msg.get("type") == "exec":
                proc = subprocess.run(
                    msg["command"], shell=True, cwd=workdir,
                    capture_output=True, text=True,
                    timeout=int(msg.get("timeout_sec") or 60))
                await ws.send(json.dumps({
                    "type": "result", "id": rid,
                    "exit_code": proc.returncode,
                    "output": proc.stdout + proc.stderr,
                    "truncated": False, "timed_out": False}))
            elif msg.get("type") == "read_file":
                path = os.path.join(workdir, msg["path"])
                try:
                    with open(path, "rb") as fh:
                        data = fh.read()
                    await ws.send(json.dumps({
                        "type": "result", "id": rid, "ok": True,
                        "content_b64": base64.b64encode(data).decode(),
                        "size": len(data), "truncated": False}))
                except OSError as exc:
                    await ws.send(json.dumps({
                        "type": "result", "id": rid, "ok": False,
                        "error": str(exc)}))
            elif msg.get("type") == "write_file":
                path = os.path.join(workdir, msg["path"])
                os.makedirs(os.path.dirname(path) or workdir, exist_ok=True)
                data = base64.b64decode(msg["content_b64"])
                mode = "ab" if msg.get("append") else "wb"
                with open(path, mode) as fh:
                    fh.write(data)
                await ws.send(json.dumps({
                    "type": "result", "id": rid, "ok": True, "size": len(data)}))
            elif msg.get("type") == "http":
                await ws.send(json.dumps({
                    "type": "result", "id": rid, "ok": False,
                    "error": "no MCP servers in mock"}))


def run_mock(workdir: str, script: list) -> str:
    """Run serve.py + fake model once; return the final `done` message."""
    FakeModelHandler.step = 0
    FakeModelHandler.script = script
    model_server = ThreadingHTTPServer(("127.0.0.1", 0), FakeModelHandler)
    model_port = model_server.server_address[1]
    threading.Thread(target=model_server.serve_forever, daemon=True).start()

    env = dict(os.environ)
    env["PORT"] = "18765"
    env["MODEL_NAME"] = "test-model"
    env["OPENAI_BASE_URL"] = f"http://127.0.0.1:{model_port}/v1"
    env["OPENAI_API_KEY"] = "test-key"
    env["HARNESS_BUDGET_SEC"] = "600"
    env["WRAP_UP_SEC"] = "60"
    env["MAX_TURNS"] = "20"
    serve = subprocess.Popen(
        [sys.executable, "serve.py"], cwd=ENTRY, env=env,
        stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)

    async def run():
        loop = asyncio.get_running_loop()
        done_future: asyncio.Future = loop.create_future()
        await asyncio.sleep(2)  # let serve.py bind
        await fake_evaluator("ws://127.0.0.1:18765", workdir, done_future)
        return await asyncio.wait_for(done_future, timeout=120)

    try:
        return asyncio.run(run())
    finally:
        serve.terminate()
        try:
            serve.wait(timeout=10)
        except subprocess.TimeoutExpired:
            serve.kill()
        if serve.stdout is not None:
            serve.stdout.close()
        model_server.shutdown()


def _write_fixtures(workdir: str) -> None:
    with open(os.path.join(workdir, "notes.txt"), "w") as fh:
        fh.write("The wall shall be 200 mm thick.\n")
    with open(os.path.join(workdir, "schedule.csv"), "w") as fh:
        fh.write("item,load_kN\nA,100\nB,250\nC,50\n")


class TestMockE2E(unittest.TestCase):
    def test_full_run(self):
        workdir = tempfile.mkdtemp(prefix="ple-mock-task-")
        _write_fixtures(workdir)
        final = run_mock(workdir, MODEL_SCRIPT)

        self.assertIn("deliverable.md", final)
        self.assertTrue(os.path.exists(os.path.join(workdir, "deliverable.md")))
        self.assertTrue(os.path.exists(os.path.join(workdir, "DIGEST.md")),
                        "digest must run before any model call")
        self.assertTrue(os.path.exists(os.path.join(workdir, "EVIDENCE.md")))
        with open(os.path.join(workdir, "evidence.json")) as fh:
            evidence = json.load(fh)
        self.assertEqual(evidence["summary"]["VERIFIED"], 2,
                         f"both claims must verify, got {evidence['summary']}")
        self.assertEqual(evidence["summary"]["FAILED"], 0)

    def test_malformed_claims_fails_gate(self):
        """Gap 1 (7 Des 2026): a malformed claims.json must FAIL the gate,
        not silently become 'no claims'. The repair round gets a FAILED
        entry telling the model to rewrite the file; with the fake model
        never fixing it, the final ledger still shows FAILED."""
        script = [
            {"content": "",
             "tool_calls": [{"id": "c1", "name": "write_file",
                             "arguments": json.dumps({
                                 "path": "deliverable.md",
                                 "content": "# Seismic diaphragm check\n\n"
                                            "Wall thickness: 200 mm.\n"})}]},
            {"content": "",
             "tool_calls": [{"id": "c2", "name": "write_file",
                             "arguments": json.dumps({
                                 "path": "_harness/claims.json",
                                 "content": "# claims\n- wall 200 mm\n"})}]},
            {"content": "Deliverable written.", "tool_calls": []},
        ]
        workdir = tempfile.mkdtemp(prefix="ple-mock-malformed-")
        _write_fixtures(workdir)
        final = run_mock(workdir, script)

        self.assertTrue(os.path.exists(os.path.join(workdir, "EVIDENCE.md")))
        with open(os.path.join(workdir, "evidence.json")) as fh:
            evidence = json.load(fh)
        self.assertGreaterEqual(evidence["summary"]["FAILED"], 1,
                                f"malformed claims must fail, got {evidence['summary']}")
        self.assertIn("malformed", json.dumps(evidence["claims"]).lower())
        self.assertIn("FAILED", final)

    def test_no_claims_fails_gate(self):
        """Gap 2 (7 Des 2026): a run ending with 0 claims must FAIL the
        gate explicitly, not pass trivially."""
        script = [
            {"content": "",
             "tool_calls": [{"id": "c1", "name": "write_file",
                             "arguments": json.dumps({
                                 "path": "deliverable.md",
                                 "content": "# Seismic diaphragm check\n\n"
                                            "Wall thickness: 200 mm.\n"})}]},
            {"content": "Deliverable written.", "tool_calls": []},
        ]
        workdir = tempfile.mkdtemp(prefix="ple-mock-noclaims-")
        _write_fixtures(workdir)
        final = run_mock(workdir, script)

        self.assertTrue(os.path.exists(os.path.join(workdir, "EVIDENCE.md")))
        with open(os.path.join(workdir, "evidence.json")) as fh:
            evidence = json.load(fh)
        self.assertGreaterEqual(evidence["summary"]["FAILED"], 1,
                                f"0-claim run must fail, got {evidence['summary']}")
        self.assertIn("no claims", json.dumps(evidence["claims"]).lower())
        self.assertIn("FAILED", final)


if __name__ == "__main__":
    unittest.main()
