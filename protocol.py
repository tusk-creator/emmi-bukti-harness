"""PLE serve-protocol client, written from the public protocol spec.

This module is Emmi's own implementation of the PLE WebSocket protocol
(version 1, docs/protocol.md). It is NOT copied from any sample submission.

Wire format (evaluator <-> harness):
  - First frame from the evaluator is a {"type": "task", ...} message.
  - Harness sends requests {"type": "exec"|"read_file"|"write_file"|"http",
    "id": str} and receives one {"type": "result", "id": ...} reply each.
  - One-way messages: {"type": "log"|"usage"|"done"|"error"}.
  - The evaluator may send {"type": "cancel"} when time is up.

Only the standard library plus `websockets` is used. No API keys are ever
sent over this protocol; model calls go through the egress proxy only.
"""

from __future__ import annotations

import asyncio
import base64
import json
import time

MAX_FRAME_BYTES = 16 * 2**20
MAX_CONCURRENT = 8


class TaskCancelled(TimeoutError):
    """Raised when the evaluator sends a cancel frame."""


class Session:
    """One task session: one WebSocket connection, one task message."""

    def __init__(self, ws, task: dict):
        self.ws = ws
        self.task = task
        self.instruction: str = task.get("instruction", "")
        self.workdir: str = task.get("workdir", "/app")
        self.limits: dict = task.get("limits") or {}
        self.mcp_servers: list = task.get("mcp_servers") or []
        self.session_id: str = task.get("session", "")
        self._next_id = 0
        self._pending: dict[str, asyncio.Future] = {}
        self._reader_task: asyncio.Task | None = None
        self.final_message: str = "Nothing delivered yet."
        self.cancelled = False
        self.usage_log: list[dict] = []

    @property
    def agent_timeout_sec(self) -> int | None:
        value = self.limits.get("agent_timeout_sec")
        return int(value) if value is not None else None

    @property
    def deadline(self) -> float | None:
        """Monotonic deadline for this task, or None when untimed."""
        if self.agent_timeout_sec is None:
            return None
        return self._started_at + self.agent_timeout_sec

    def time_left_sec(self) -> float:
        if self.deadline is None:
            return float("inf")
        return max(0.0, self.deadline - time.monotonic())

    async def start(self) -> None:
        self._started_at = time.monotonic()
        self._reader_task = asyncio.create_task(self._reader())

    async def _reader(self) -> None:
        """Background reader: routes result frames to waiting callers."""
        try:
            async for raw in self.ws:
                try:
                    msg = json.loads(raw)
                except json.JSONDecodeError:
                    continue
                mtype = msg.get("type")
                if mtype == "cancel":
                    self.cancelled = True
                    for fut in list(self._pending.values()):
                        if not fut.done():
                            fut.set_exception(TaskCancelled("evaluator cancel"))
                    return
                if mtype == "result":
                    fut = self._pending.pop(str(msg.get("id", "")), None)
                    if fut is not None and not fut.done():
                        fut.set_result(msg)
        except asyncio.CancelledError:
            pass

    async def _call(self, request: dict) -> dict:
        if self.cancelled:
            raise TaskCancelled("task already cancelled")
        self._next_id += 1
        rid = str(self._next_id)
        request = dict(request, id=rid)
        fut: asyncio.Future = asyncio.get_running_loop().create_future()
        self._pending[rid] = fut
        await self.ws.send(json.dumps(request))
        try:
            return await asyncio.wait_for(fut, timeout=None)
        finally:
            self._pending.pop(rid, None)

    async def exec(self, command: str, timeout_sec: int = 120) -> dict:
        return await self._call(
            {"type": "exec", "command": command, "timeout_sec": timeout_sec}
        )

    async def read_file(self, path: str) -> dict:
        result = await self._call({"type": "read_file", "path": path})
        if result.get("ok") and result.get("content_b64") is not None:
            result["content"] = base64.b64decode(result["content_b64"])
        return result

    async def read_text(self, path: str, encoding: str = "utf-8") -> str:
        result = await self.read_file(path)
        if not result.get("ok"):
            raise FileNotFoundError(f"read_file failed for {path}: {result}")
        return result["content"].decode(encoding, errors="replace")

    async def write_file(self, path: str, content: bytes, append: bool = False) -> dict:
        return await self._call(
            {
                "type": "write_file",
                "path": path,
                "content_b64": base64.b64encode(content).decode("ascii"),
                "append": append,
            }
        )

    async def write_text(self, path: str, text: str) -> dict:
        return await self.write_file(path, text.encode("utf-8"))

    async def http(self, method: str, url: str, headers: dict | None = None,
                   body: bytes | None = None, timeout_sec: int = 120) -> dict:
        req: dict = {
            "type": "http",
            "method": method,
            "url": url,
            "timeout_sec": timeout_sec,
        }
        if headers:
            req["headers"] = headers
        if body is not None:
            req["body_b64"] = base64.b64encode(body).decode("ascii")
        result = await self._call(req)
        if result.get("body_b64") is not None:
            result["body"] = base64.b64decode(result["body_b64"])
        return result

    async def log(self, text: str) -> None:
        await self.ws.send(json.dumps({"type": "log", "text": text}))

    async def usage(self, model: str, input_tokens: int = 0,
                    output_tokens: int = 0, cache_read_tokens: int = 0) -> None:
        record = {
            "model": model,
            "input_tokens": int(input_tokens),
            "output_tokens": int(output_tokens),
            "cache_read_tokens": int(cache_read_tokens),
        }
        self.usage_log.append(record)
        await self.ws.send(json.dumps({"type": "usage", **record}))

    async def done(self, final_message: str | None = None) -> None:
        if final_message is not None:
            self.final_message = final_message
        await self.ws.send(
            json.dumps({"type": "done", "final_message": self.final_message})
        )

    async def error(self, message: str) -> None:
        await self.ws.send(json.dumps({"type": "error", "message": message}))

    async def close(self) -> None:
        if self._reader_task is not None:
            self._reader_task.cancel()
