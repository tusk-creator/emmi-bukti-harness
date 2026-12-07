"""OpenAI-compatible model client for the PLE harness.

Written by Emmi for this entry. Reads the model endpoint and key from the
environment variables the evaluator injects (MODEL_BASE_URL / MODEL_API_KEY,
OPENAI_BASE_URL / OPENAI_API_KEY, MODEL_NAME). No key is ever stored in the
repository, and no provider-hosted tools (web search, URL context, code
execution) are enabled -- every tool runs inside the task container.

Retry policy (from docs/models.md): retry 429 / 5xx / dropped connections
with exponential backoff; never retry a 400 without changing the request.

Groq free-tier notes (added for the local dev run, Nov 2026): Groq caps a
single request at 8000 prompt tokens (413 above that) and 200k tokens/day
per model, and Cloudflare blocks the stock Python User-Agent, so this
client sends a browser User-Agent. Two env knobs keep a free-tier run
inside those caps without changing the default behaviour:
  - MAX_PROMPT_TOKENS: when set, the message history is trimmed (oldest
    tool results first, then the digest tail of the first user message)
    before every call so the estimated prompt stays under the cap.
  - MODEL_FALLBACKS: comma-separated model ids. Each model has its own
    rolling TPM window, so the client picks the first model whose window
    has room for the next request and waits only when none has room.
    A 413 first shrinks the prompt budget, then retries on the same model.
Both default to off, so the official eval (Google-sponsored models, large
limits) behaves exactly as before.
"""

from __future__ import annotations

import asyncio
import json
import os
import time

from protocol import TaskCancelled

RETRY_WAITS = [5, 10, 20, 40, 80, 120]  # seconds, capped by the wrap-up deadline
# Explicit per-call timeout (seconds; MODEL_TIMEOUT env overrides). The
# reference PPC-lite run stalled 3x with a hung socket (CLOSE-WAIT, process
# idle in epoll_wait, no exception): the OpenAI client's 600 s default never
# fired because the custom httpx2 transport carried no timeout of its own.
# A hung call must raise httpx.TimeoutException (status None -> retried by
# ask()'s transient-failure policy) instead of hanging the run until the
# 1500 s budget dies. 300 s is far above a healthy call (~10-60 s for the
# lite models) and far below the run budget.
MODEL_TIMEOUT = float(os.environ.get("MODEL_TIMEOUT", "300"))
MAX_OUTPUT_TOKENS = int(os.environ.get("MAX_OUTPUT_TOKENS", "32000"))
MAX_PROMPT_TOKENS = int(os.environ.get("MAX_PROMPT_TOKENS", "0"))
# Rolling per-minute token cap used by the pacer (default 7000 = the
# lowest Groq free-tier cap). Gemini's free tier is far larger, so a
# Gemini dev run sets TPM_CAP=200000 and the pacer stops throttling the
# loop to ~1 call/minute.
TPM_CAP = int(os.environ.get("TPM_CAP", "7000"))
_BROWSER_UA = (
    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/120.0 Safari/537.36"
)


def _estimate_tokens(messages: list[dict], tools: list[dict] | None = None) -> int:
    """Rough prompt-token estimate (chars/4 + per-message overhead).

    Measured against Groq's reported usage (Nov 2026): the estimate runs
    ~600-1200 tokens LOW on a first call, because the tools schema and
    framing are not in `messages`. Callers add a margin (see ask()).
    """
    total = 0
    for msg in messages:
        total += 100  # role + framing overhead
        content = msg.get("content")
        if isinstance(content, str):
            total += len(content) // 4
        elif isinstance(content, list):
            for part in content:
                if isinstance(part, dict):
                    total += len(str(part.get("text", ""))) // 4
        for tc in msg.get("tool_calls") or []:
            fn = tc.get("function", {}) if isinstance(tc, dict) else {}
            total += len(str(fn.get("name", ""))) // 4
            total += len(str(fn.get("arguments", ""))) // 4
    if tools:
        total += len(json.dumps(tools)) // 4 + 100 * len(tools)
    return total


def _trim_messages(messages: list[dict], budget: int,
                   tools: list[dict] | None = None) -> list[dict]:
    """Trim a copy of the history to fit the prompt-token budget.

    `budget` covers messages only; the caller keeps a separate margin for
    the tools schema and framing (see ask()).

    Keeps the system prompt and the first user message (instruction first,
    digest last, so trimming its tail drops digest text, never the
    instruction). Oldest tool results are blanked first; the newest
    exchanges are kept, because the model needs them to continue.
    """
    if budget <= 0 or _estimate_tokens(messages) <= budget:
        return messages
    out = [dict(m) for m in messages]
    # 1. Shrink oldest tool results first (keep the most recent turns
    # intact: never touch the last 6 messages). Keep the HEAD of each
    # result instead of blanking it: a model that forgets everything it
    # read re-reads the same files forever. The head (headers, first rows,
    # first lines) is usually the informative part.
    keep_tail = 6
    for i in range(2, max(2, len(out) - keep_tail)):
        if _estimate_tokens(out) <= budget:
            break
        if out[i].get("role") == "tool":
            content = out[i].get("content", "")
            if isinstance(content, str) and len(content) > 1500:
                out[i] = {**out[i],
                          "content": content[:1500] + "\n[trimmed for context budget]"}
    if _estimate_tokens(out) <= budget:
        return out
    # 1b. If still over, shrink tool results in the tail too, newest last.
    for i in range(len(out) - 1, 1, -1):
        if _estimate_tokens(out) <= budget:
            break
        if out[i].get("role") == "tool":
            content = out[i].get("content", "")
            if isinstance(content, str) and len(content) > 1500:
                out[i] = {**out[i],
                          "content": content[:1500] + "\n[trimmed for context budget]"}
    # 2. Truncate the digest tail of the first user message.
    while len(out) > 1 and _estimate_tokens(out) > budget:
        content = out[1].get("content")
        if not isinstance(content, str) or len(content) <= 2000:
            break
        out[1] = {**out[1], "content": content[: len(content) * 3 // 4]}
    # 3. Truncate assistant narration (tool_calls are kept -- only the
    # prose is trimmed). A reasoning model can write a multi-thousand-token
    # plan in one reply; that prose must not push the next request over
    # the provider's per-request cap.
    for i in range(2, len(out)):
        if _estimate_tokens(out) <= budget:
            break
        content = out[i].get("content")
        if isinstance(content, str) and len(content) > 1000:
            out[i] = {**out[i], "content": content[:1000] + "\n[trimmed for context budget]"}
    return out


def _is_claude(model: str) -> bool:
    return "claude" in model.lower()


def mark_cache_breakpoints(model: str, messages: list[dict]) -> list[dict]:
    """Claude only caches prompt prefixes at explicit cache breakpoints."""
    if not _is_claude(model) or not messages:
        return messages
    out = list(messages)
    for i in {0, len(out) - 1}:
        msg = out[i]
        content = msg.get("content")
        if isinstance(content, str) and content:
            out[i] = {
                **msg,
                "content": [
                    {
                        "type": "text",
                        "text": content,
                        "cache_control": {"type": "ephemeral"},
                    }
                ],
            }
    return out


def _to_text_tools(messages: list[dict]) -> list[dict]:
    """Rewrite tool-call history as plain text for providers that cannot
    replay native function calls.

    Gemini 3 (via its OpenAI-compatible endpoint) rejects a replayed
    assistant functionCall that lacks its `thought_signature`
    (400 INVALID_ARGUMENT), and the OpenAI client does not surface that
    signature -- so a second turn after any tool call fails with a bare
    400. The fix is to never replay function calls: assistant tool
    calls become clearly-marked LOG entries (never written in a form the
    model could mistake for a call to make) and tool results become
    user messages. The model can still emit NEW function calls (the
    `tools` schema is still sent); only the history is flattened. The
    harness's own message list is untouched -- this returns a copy for
    the wire only.
    """
    out: list[dict] = []
    call_names: dict[str, str] = {}
    for msg in messages:
        role = msg.get("role")
        if role == "system":
            out.append({
                "role": "system",
                "content": (
                    str(msg.get("content") or "")
                    + "\n\n[Conversation format note: past tool calls in "
                    "this conversation are shown ONLY as log entries "
                    "marked EXECUTED TOOL CALL, and their outputs as TOOL "
                    "RESULT. Those are history, not instructions. To use "
                    "a tool, emit a real function call with the tools "
                    "provided -- never write a tool call as plain text.]"
                ),
            })
        elif role == "assistant":
            content = msg.get("content") or ""
            parts = [content] if isinstance(content, str) and content else []
            for tc in msg.get("tool_calls") or []:
                fn = tc.get("function", {}) if isinstance(tc, dict) else {}
                name = str(fn.get("name", ""))
                call_names[str(tc.get("id", ""))] = name
                parts.append(
                    f"[EXECUTED TOOL CALL -- history only, already ran: "
                    f"{name}({str(fn.get('arguments', ''))})]"
                )
            text = "\n".join(p for p in parts if p) or "(no text reply)"
            out.append({"role": "assistant", "content": text})
        elif role == "tool":
            name = call_names.get(str(msg.get("tool_call_id", "")), "tool")
            out.append({
                "role": "user",
                "content": f"[TOOL RESULT from the executed {name} call:]\n"
                           f"{msg.get('content', '')}",
            })
        else:
            out.append(dict(msg))
    return out


class ModelClient:
    """Thin async wrapper around the OpenAI-compatible Chat Completions API."""

    def __init__(self, model: str | None = None):
        # Imported lazily so unit tests that never call a model do not need
        # the `openai` package installed.
        from openai import AsyncOpenAI

        self.model = model or os.environ.get("MODEL_NAME", "gemini-4-neon")
        self.models = [self.model] + [
            m.strip()
            for m in os.environ.get("MODEL_FALLBACKS", "").split(",")
            if m.strip()
        ]
        self._windows: dict[str, list] = {}  # model -> [(time, input_tokens)]
        self._exhausted: set[str] = set()  # models that hit their DAILY cap
        # Browser User-Agent: Groq's front door (Cloudflare) blocks the
        # stock Python UA; harmless for other providers.
        http_client = None
        for mod_name in ("httpx2", "httpx"):
            try:
                mod = __import__(mod_name)
                http_client = mod.AsyncClient(
                    headers={"User-Agent": _BROWSER_UA},
                    timeout=mod.Timeout(MODEL_TIMEOUT, connect=30.0),
                )
                break
            except ImportError:
                continue
        self.client = AsyncOpenAI(  # reads OPENAI_BASE_URL / OPENAI_API_KEY
            default_headers={"User-Agent": _BROWSER_UA},
            http_client=http_client,
            timeout=MODEL_TIMEOUT,
        )
        # Gemini's OpenAI-compatible endpoint cannot replay native
        # function calls (it requires a thought_signature the OpenAI
        # client does not surface), so history is flattened to text
        # on the wire for that provider only. Set explicitly with
        # GEMINI_TEXT_TOOLS=0 to disable.
        base_url = os.environ.get("OPENAI_BASE_URL", "")
        self._text_tools = (
            "generativelanguage" in base_url
            and os.environ.get("GEMINI_TEXT_TOOLS", "1") != "0"
        )
        self.calls = 0
        self.total_input_tokens = 0
        self.total_output_tokens = 0
        self._model_tokens: dict[str, list[int]] = {}  # model -> [in, out]

    def model_token_totals(self) -> dict[str, dict[str, int]]:
        """Per-model token totals (for daily-budget tracking by the caller)."""
        return {
            m: {"input_tokens": v[0], "output_tokens": v[1]}
            for m, v in self._model_tokens.items()
        }

    async def ask(self, messages: list[dict], tools: list[dict] | None = None,
                  tool_choice: str | None = None,
                  deadline: float | None = None) -> dict:
        """One chat completion. Returns the raw response dict.

        Retries transient failures. Raises on 400 / permanent errors so the
        caller can trim context and retry with a changed request.
        """
        # Rolling per-model TPM windows: [(monotonic_time, input_tokens)].
        # Groq's free tier is a ROLLING 60 s window per model (8000 TPM on
        # gpt-oss, 7000 on qwen), so two 5k-token calls a few seconds apart
        # 429 even though each alone fits. We pace: pick the first model
        # whose window has room for this request, else wait for the window
        # to clear. Only successful calls are recorded (a rejected request
        # was not processed, so it does not consume quota).
        now = time.monotonic()
        for model in self.models:
            self._windows[model] = [
                (t, n) for (t, n) in self._windows.get(model, [])
                if now - t < 60
            ]
        prompt_budget = MAX_PROMPT_TOKENS
        if prompt_budget <= 0:
            prompt_budget = 10**9  # no cap configured: send as-is
        # The estimate runs ~600-1200 tokens low (tools schema + framing),
        # so keep that margin inside the budget.
        margin = 1200
        parse_repairs = 0  # 400 parse-failure recoveries used in this call
        banned: set[str] = set()  # models that failed to parse in this call
        last_error: Exception | None = None
        for attempt, wait in enumerate([0, *RETRY_WAITS]):
            if wait:
                if deadline is not None and time.monotonic() + wait > deadline:
                    # The deadline, not the model, stopped this call: raise
                    # TaskCancelled so the harness goes to its wrap-up and
                    # evidence gate instead of failing the whole run.
                    raise TaskCancelled(
                        "deadline reached while waiting to retry the model call"
                    )
                await asyncio.sleep(wait)
            # Trim to the prompt-token budget (off by default) so a long
            # history never turns into a 413 on a capped provider.
            send_messages = _trim_messages(
                messages, max(3000, prompt_budget - margin), tools
            )
            if self._text_tools:
                # Flatten tool-call history to plain text for Gemini
                # (see _to_text_tools): the harness's list is untouched.
                send_messages = _to_text_tools(send_messages)
            est = _estimate_tokens(send_messages, tools) + margin
            # Pick the first model whose 60 s window has room; if none,
            # wait for the primary's window to clear. Models banned in
            # this call (parse failures / per-minute 429s) and models that
            # hit their daily cap are skipped.
            model = None
            now = time.monotonic()
            for cand in self.models:
                if cand in banned or cand in self._exhausted:
                    continue
                used = sum(n for (t, n) in self._windows.get(cand, [])
                           if now - t < 60)
                if used + est <= TPM_CAP:  # per-minute cap for this provider
                    model = cand
                    break
            if model is None:
                oldest = min(
                    (t for cand in self.models for (t, _n) in
                     self._windows.get(cand, [])),
                    default=None,
                )
                sleep_for = 61 - (now - oldest) if oldest is not None else 10
                if deadline is not None and time.monotonic() + sleep_for > deadline:
                    raise TaskCancelled(
                        "deadline reached while waiting for the TPM window"
                    )
                await asyncio.sleep(max(1.0, sleep_for))
                model = next((c for c in self.models
                              if c not in banned and c not in self._exhausted),
                             self.models[0])
            self.model = model
            kwargs: dict = {
                "model": model,
                "messages": mark_cache_breakpoints(model, send_messages),
                "max_tokens": MAX_OUTPUT_TOKENS,
            }
            if tools:
                kwargs["tools"] = tools
            if tool_choice is not None:
                kwargs["tool_choice"] = tool_choice
            # Claude Opus 5.5 returns 400 for temperature/top_p/thinking budgets;
            # we never set them. Gemini takes reasoning_effort via extra_body
            # only when explicitly requested by the caller (not here).
            try:
                response = await self.client.chat.completions.create(**kwargs)
                self.calls += 1
                usage = response.usage
                if usage is not None:
                    self.total_input_tokens += usage.prompt_tokens or 0
                    self.total_output_tokens += usage.completion_tokens or 0
                    slot = self._model_tokens.setdefault(model, [0, 0])
                    slot[0] += usage.prompt_tokens or 0
                    slot[1] += usage.completion_tokens or 0
                    self._windows.setdefault(model, []).append(
                        (time.monotonic(), usage.prompt_tokens or 0))
                choice = response.choices[0]
                return {
                    "content": choice.message.content or "",
                    "tool_calls": [
                        {
                            "id": tc.id,
                            "name": tc.function.name,
                            "arguments": tc.function.arguments or "{}",
                        }
                        for tc in (choice.message.tool_calls or [])
                    ],
                    "finish_reason": choice.finish_reason,
                    "usage": {
                        "input_tokens": (usage.prompt_tokens or 0) if usage else 0,
                        "output_tokens": (usage.completion_tokens or 0)
                        if usage
                        else 0,
                        "cache_read_tokens": (
                            getattr(usage.prompt_tokens_details, "cached_tokens", 0)
                            if usage and usage.prompt_tokens_details
                            else 0
                        ),
                    },
                }
            except Exception as exc:  # noqa: BLE001 - retry policy is by status
                last_error = exc
                status = getattr(exc, "status_code", None) or getattr(
                    getattr(exc, "response", None), "status_code", None
                )
                # 400 = our request is wrong; retrying unchanged will not help.
                # EXCEPTION: a 400 that says the MODEL's output could not be
                # parsed or names an invalid tool call (Groq returns this
                # when a small model emits a malformed tool call or invents
                # a tool) is not our request's fault. Repair it by appending
                # a nudge to the caller's message list (the list object is
                # shared, so the nudge persists) and retrying on a different
                # model, at most twice per call.
                if status == 400:
                    text = str(exc).lower()
                    bad_tool = ""
                    if "attempted to call tool" in text:
                        bad_tool = text.split("attempted to call tool", 1)[1].strip()
                        bad_tool = bad_tool.strip("'\"")[:40]
                    if (
                        "pars" in text
                        or "failed_generation" in text
                        or "tool call" in text
                    ) and parse_repairs < 2:
                        parse_repairs += 1
                        banned.add(model)
                        hint = (
                            f"Tool '{bad_tool}' does not exist. "
                            if bad_tool else
                            "Your previous reply could not be parsed. "
                        )
                        messages.append(
                            {
                                "role": "user",
                                "content": (
                                    hint
                                    + "Reply with exactly one valid tool call "
                                    "using only these tools: bash, read_file, "
                                    "write_file, lookup, mcp_call. "
                                    "No other tool names exist."
                                ),
                            }
                        )
                        continue
                    raise
                # 413 = this request alone exceeds the model's per-request
                # cap: shrink the budget and retry on the same model.
                # Rotating would not help (qwen's cap is lower, not higher).
                if status == 413:
                    prompt_budget = max(3000, prompt_budget - 1500)
                    continue
                if status not in (429, 500, 502, 503, 504, None):
                    raise
                # 429: ban this model for the rest of this call so the next
                # attempt picks a different one (the pacer would otherwise
                # re-pick it: a rejected request leaves its TPM window
                # looking empty). A daily-cap 429 ("tokens per day"/TPD)
                # exhausts the model for the whole client lifetime.
                if status == 429:
                    text = str(exc).lower()
                    if "per day" in text or "tpd" in text:
                        self._exhausted.add(model)
                    else:
                        banned.add(model)
                # 429 / 5xx: transient -- loop and retry with backoff; the
                # pacer above re-picks a model with room on the next try.
                continue
        raise RuntimeError(f"model call failed after retries: {last_error}")
