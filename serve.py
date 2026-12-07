"""WebSocket entrypoint for the Emmi "bukti" harness.

Starts a WebSocket server on 0.0.0.0:$PORT (protocol v1). For each
connection the evaluator sends one task message; this server runs
harness.solve() for that task and then closes the connection.

Contract (kit/README.md):
  - Accept a WebSocket connection within 120 seconds of starting.
  - No keepalive pings (ping_interval=None).
  - Frames up to 16 MiB.
"""

from __future__ import annotations

import asyncio
import json
import os

import websockets

from harness import solve
from model_client import ModelClient
from protocol import Session, TaskCancelled


async def handle(ws) -> None:
    try:
        raw = await ws.recv()
    except Exception:
        return
    try:
        task = json.loads(raw)
    except json.JSONDecodeError:
        return
    if task.get("type") != "task":
        return
    session = Session(ws, task)
    await session.start()
    try:
        await solve(session, ModelClient())
    except TaskCancelled:
        try:
            await session.done(session.final_message)
        except Exception:
            pass
    except Exception as exc:  # noqa: BLE001 - never crash the server silently
        try:
            await session.error(f"harness error: {exc}")
        except Exception:
            pass
    finally:
        await session.close()


async def main() -> None:
    port = int(os.environ["PORT"])
    async with websockets.serve(
        handle, "0.0.0.0", port, max_size=16 * 2**20, ping_interval=None
    ):
        await asyncio.Future()


if __name__ == "__main__":
    asyncio.run(main())
