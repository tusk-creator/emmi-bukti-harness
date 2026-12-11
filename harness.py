"""Agent loop for the Emmi "bukti" harness.

Written by Emmi for this entry. Design, in one paragraph:

1. DIGEST FIRST (no model cost): deterministic helpers are copied into
   the task container and run there. `digest.py` turns the project folder
   into DIGEST.md -- full tables, DXF census, rule lines, conflict scan.
   Published PLE measurements show this is where the points are: the
   model could calculate, it had simply not read the right numbers.
2. PLAN + BUILD with a hard budget: 25 minutes per task by default
   (HARNESS_BUDGET_SEC). A 25-minute cap scored 0.284 vs 0.257 uncapped
   at one third of the cost in published measurements -- the budget is
   not "time to think harder", it is "no time to repeat".
3. EVIDENCE GATE (deterministic, not model self-check): the model must
   write `_harness/claims.json` next to every deliverable -- one row per
   number, with its source. The harness verifies each claim by quoting
   the source file/line or by deterministic recomputation. Claims that
   fail are sent back for ONE repair round (max 2). Anything still
   unverified is labelled UNVERIFIED in EVIDENCE.md, never hidden.
   Published measurements are clear on why the gate is deterministic:
   generic self-checks, numeric cross-checks and fresh-context critics
   all failed -- a model cannot fix an error it does not understand.

The loop never asks the model to "check its own work" as a verification
strategy. The only verification that counts is a quoted source or a
recomputation the harness ran itself.
"""

from __future__ import annotations

import asyncio
import base64
import json
import os
import time

from evidence import EvidenceLedger, check_units, recompute_formula
from model_client import ModelClient
from protocol import Session, TaskCancelled

HARNESS_BUDGET_SEC = int(os.environ.get("HARNESS_BUDGET_SEC", "1500"))
WRAP_UP_SEC = int(os.environ.get("WRAP_UP_SEC", "240"))
MAX_TURNS = int(os.environ.get("MAX_TURNS", "40"))
# Tool results are truncated to this many chars before they enter the
# message history (default 100000 = the previous behaviour). On a capped
# provider a 100k-char lookup result is pure waste: it is trimmed away a
# few turns later and the model forgets what it read. Set
# MAX_TOOL_RESULT_CHARS=6000 for a Groq dev run so ~10 turns of history
# fit in the prompt budget instead of ~3.
MAX_TOOL_RESULT_CHARS = int(os.environ.get("MAX_TOOL_RESULT_CHARS", "100000"))
# How much of DIGEST.md goes into the first user message. Default 30000
# chars fits the official eval's large-context models; capped providers
# (Groq free tier: 8000 prompt tokens per request) need it smaller --
# set DIGEST_MAX_CHARS=8000 for a Groq dev run.
DIGEST_MAX_CHARS = int(os.environ.get("DIGEST_MAX_CHARS", "30000"))
MAX_REPAIR_ROUNDS = 2
HELPER_DIR = "_harness"
# Wrap-up guard (fix for the mv-conveyance-study run, 30 Nov 2026): the
# model wrote a new build script and then ended the run before executing
# it, so the graded zip was an early draft. A run must not end while a
# build script it wrote has never run since its last write, or while a
# deliverable on disk is older than a source file it wrote after it.
# The guard refuses the stop (at most MAX_WRAP_UP_REFUSALS times) and
# tells the model exactly which file to execute or rebuild.
BUILD_SCRIPT_SUFFIXES = (".py", ".sh", ".pl", ".rb", ".js", ".ts")
BUILD_SCRIPT_NAMES = ("makefile", "build", "build.sh", "build.py")
MAX_WRAP_UP_REFUSALS = 3
# Rule packs (Fase 3, 7 Des 2026): per-task engineering rules distilled
# from the task's own governing documents, one Markdown file per task in
# rulepacks/. The official eval's task message carries NO task id, so a
# pack is matched by TRIGGERS phrases in the instruction text (see
# _load_rulepack). RULEPACKS=0 disables loading (used for PPC-lite
# reference/invariant runs); default is on when a pack matches.
RULEPACKS_DIR = "rulepacks"
RULEPACKS_ENABLED = os.environ.get("RULEPACKS", "1") != "0"
# 80%-budget wrap-up warning (hermes-opus pattern, Fase 3 PPC-lite
# invariant candidate). Off by default; HARNESS_WRAP80=1 enables it.
WRAP80_ENABLED = os.environ.get("HARNESS_WRAP80", "0") == "1"
# Staged verification (Fase 3 siklus 6, 9 Des 2026): after the main loop,
# a deterministic per-sheet audit of a workbook deliverable (empty
# columns, constant placeholder columns, empty sheets) sends the model
# back for repair stages instead of accepting a thin zip. The mv-strong
# run proved the need: the model filled every sheet yet left rollup
# columns empty, labor columns identical across 34 rows, and the
# Register full of literal "Requirement"/"Value" text -- and stopped
# after 12 calls. A row-count check alone would have passed that
# workbook, so the audit checks values, not just shape. Off by default;
# HARNESS_STAGED=1 enables it. No-op when no workbook deliverable
# exists (fire/frame are unaffected).
STAGED_ENABLED = os.environ.get("HARNESS_STAGED", "0") == "1"
MAX_STAGED_ROUNDS = 2
# A column counts as "constant" (placeholder) only with this many
# non-empty data values: fewer rows than this cannot prove anything.
STAGED_CONSTANT_MIN_ROWS = 5
# after every tool call the harness appends one compact line to a
# persistent NOTES message (and to _harness/NOTES.md on disk). The notes
# survive context trimming because they are rewritten in full every turn
# instead of living only in trimmed tool results. The model must consult
# them instead of re-reading files it already read.
NOTES_MAX_CHARS = int(os.environ.get("NOTES_MAX_CHARS", "6000"))
NOTES_ENTRY_CHARS = int(os.environ.get("NOTES_ENTRY_CHARS", "400"))

SYSTEM_PROMPT = """You are an engineering agent working on a real project task
inside an isolated container. You have tools to run shell commands, read
and write files, search the project documents, and call the task's MCP
servers. Work in this order:

1. Read DIGEST.md first. It is a deterministic summary of the project
   folder: full tables, DXF census, rule lines, and conflict lines.
   NEVER assume a typical value for a number that appears in DIGEST.md.
2. Plan briefly, then build the deliverable(s) the task asks for.
3. For EVERY number in your deliverable, write one row in
   _harness/claims.json: {"claim": ..., "value": ..., "unit": ...,
   "source": "file:line or file, table/row", "recompute": "formula or
   csv:file:column"}. A number without a source row will be marked
   UNVERIFIED in the evidence ledger.
4. If two documents disagree, the conflict scan in DIGEST.md tells you
   which one governs. Quote the governing line; do not average the two.
5. Finish before the time budget ends. A complete deliverable with
   labelled uncertainty beats a perfect one that never arrives.
6. MEMORY: your context is trimmed as the run goes on, so you will
   forget what you read. `_harness/NOTES.md` holds a running log of
   every tool result (turn, tool, key facts) and the same notes are
   pasted into your messages as WORKING NOTES. Re-read the notes
   instead of re-reading a file already listed there; use the facts
   in them and keep building.

You must NOT browse the internet, call any API other than the model
endpoint, or use provider-hosted tools. All tools run inside the task
container.
"""

TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "bash",
            "description": "Run a shell command inside the task container.",
            "parameters": {
                "type": "object",
                "properties": {
                    "command": {"type": "string"},
                    "timeout_sec": {"type": "integer"},
                },
                "required": ["command"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "read_file",
            "description": "Read a file from the task container (max 10 MB).",
            "parameters": {
                "type": "object",
                "properties": {"path": {"type": "string"}},
                "required": ["path"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "write_file",
            "description": "Write a file in the task container (max 10 MB).",
            "parameters": {
                "type": "object",
                "properties": {
                    "path": {"type": "string"},
                    "content": {"type": "string"},
                },
                "required": ["path", "content"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "lookup",
            "description": "BM25 search over project documents. Returns passages with file + line. Use it instead of re-reading whole files.",
            "parameters": {
                "type": "object",
                "properties": {"query": {"type": "string"}},
                "required": ["query"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "mcp_call",
            "description": "Call a tool on one of the task's MCP servers.",
            "parameters": {
                "type": "object",
                "properties": {
                    "server": {"type": "string"},
                    "tool": {"type": "string"},
                    "arguments": {"type": "object"},
                },
                "required": ["server", "tool"],
            },
        },
    },
]


async def _install_helpers(session: Session) -> str:
    """Copy digest/lookup/evidence helpers into the task container."""
    here = os.path.dirname(os.path.abspath(__file__))
    for name in ("digest.py", "lookup.py", "evidence.py"):
        with open(os.path.join(here, name), "rb") as fh:
            content = fh.read()
        await session.write_file(f"{HELPER_DIR}/{name}", content)
    return HELPER_DIR


async def _run_digest(session: Session) -> str:
    await _install_helpers(session)
    result = await session.exec(f"python3 {HELPER_DIR}/digest.py .", timeout_sec=300)
    output = result.get("output", "")
    await session.log(f"digest: {output.strip()[:500]}")
    digest = await session.read_text("DIGEST.md")
    return digest


async def _mcp_initialize(session: Session) -> dict[str, dict]:
    """Initialize each MCP server once; return {name: {url, session_id, version}}."""
    servers: dict[str, dict] = {}
    for server in session.mcp_servers:
        url = server["url"]
        body = json.dumps(
            {
                "jsonrpc": "2.0",
                "id": 1,
                "method": "initialize",
                "params": {
                    "protocolVersion": "2024-11-05",
                    "capabilities": {},
                    "clientInfo": {"name": "emmi-bukti-harness", "version": "0.1.0"},
                },
            }
        ).encode()
        result = await session.http(
            "POST", url,
            headers={"Content-Type": "application/json",
                     "Accept": "application/json, text/event-stream"},
            body=body,
        )
        if not result.get("ok"):
            continue
        headers = {k.lower(): v for k, v in (result.get("headers") or {}).items()}
        servers[server["name"]] = {
            "url": url,
            "session_id": headers.get("mcp-session-id", ""),
            "version": "2024-11-05",
        }
    return servers


async def _mcp_call(session: Session, servers: dict, server_name: str,
                    tool: str, arguments: dict) -> str:
    server = servers.get(server_name)
    if server is None:
        return json.dumps({"error": f"unknown MCP server: {server_name}"})
    headers = {
        "Content-Type": "application/json",
        "Accept": "application/json, text/event-stream",
        "MCP-Protocol-Version": server["version"],
    }
    if server["session_id"]:
        headers["Mcp-Session-Id"] = server["session_id"]
    body = json.dumps(
        {
            "jsonrpc": "2.0",
            "id": 2,
            "method": "tools/call",
            "params": {"name": tool, "arguments": arguments},
        }
    ).encode()
    result = await session.http("POST", server["url"], headers=headers, body=body)
    if not result.get("ok"):
        return json.dumps({"error": str(result)})
    raw = result.get("body", b"").decode("utf-8", errors="replace")
    return raw[:100000]


async def _execute_tool(session: Session, servers: dict, call: dict) -> str:
    name = call["name"]
    try:
        args = json.loads(call["arguments"])
    except json.JSONDecodeError:
        return json.dumps({"error": "tool arguments are not valid JSON"})
    # A model that omits a required argument must get an error it can
    # repair, never a crash that kills the run (frame re-run #2, 10 Des
    # 2026: write_file without "content" raised KeyError 'content' and
    # ended the run after 5 calls, 292.6 s, with no score).
    required = {"bash": ("command",), "read_file": ("path",),
                "write_file": ("path", "content"), "lookup": ("query",),
                "mcp_call": ("server", "tool")}
    missing = [k for k in required.get(name, ()) if k not in args]
    if missing:
        return json.dumps({"error": f"{name} missing required argument(s): "
                           f"{', '.join(missing)}; got keys: "
                           f"{', '.join(sorted(args.keys())) or '(none)'}"})
    if name == "bash":
        result = await session.exec(
            args["command"], timeout_sec=int(args.get("timeout_sec") or 120)
        )
        return json.dumps(result)[:100000]
    if name == "read_file":
        try:
            return await session.read_text(args["path"])
        except Exception as exc:  # noqa: BLE001
            return json.dumps({"error": str(exc)})
    if name == "write_file":
        result = await session.write_file(
            args["path"], args["content"].encode("utf-8")
        )
        return json.dumps(result)
    if name == "lookup":
        result = await session.exec(
            f"PLE_WORKDIR=. python3 {HELPER_DIR}/lookup.py "
            f"{json.dumps(args['query'])}",
            timeout_sec=120,
        )
        return result.get("output", "")[:100000]
    if name == "mcp_call":
        return await _mcp_call(
            session, servers, args["server"], args["tool"], args.get("arguments") or {}
        )
    return json.dumps({"error": f"unknown tool: {name}"})


def _parse_claims_file(text: str) -> tuple[list, str | None]:
    """Parse _harness/claims.json text. Returns (claims, error).

    `error` is None on success. A malformed file returns ([], message)
    instead of silently becoming "no claims" (gap fixed 7 Dec 2026: the
    killed mv run wrote markdown, not JSON, and the gate reported
    nothing). A valid empty list returns ([], None); the caller treats
    "no claims at all" as a gate failure separately.
    """
    try:
        claims = json.loads(text)
    except json.JSONDecodeError as exc:
        return [], f"claims.json is not valid JSON: {exc}"
    # Models often wrap the list: {"claims": [...]}. Unwrap it instead
    # of crashing the evidence gate (frame-extension run, Nov 2026).
    if isinstance(claims, dict) and isinstance(claims.get("claims"), list):
        claims = claims["claims"]
    if not isinstance(claims, list):
        return [], 'claims.json is not a JSON list (nor {"claims": [...]})'
    return claims, None


async def _verify_claims(session: Session, claims: list[dict]) -> EvidenceLedger:
    """Deterministic verification of the model's claims.

    Every check is a quoted source or a recomputation -- the model is
    never asked to judge its own numbers. Recomputations that touch
    project data run INSIDE THE TASK CONTAINER via `exec` (the data
    lives there, not in the serve container -- an earlier version ran
    the CSV re-add locally and failed for exactly that reason, which
    the mock e2e test caught).
    """
    ledger = EvidenceLedger()
    for claim in claims:
        if not isinstance(claim, dict):
            ledger.add(str(claim)[:100], None, "", "", "UNVERIFIED",
                       "claim row is not an object")
            continue
        text = str(claim.get("claim", ""))
        value = claim.get("value")
        unit = str(claim.get("unit", ""))
        source = str(claim.get("source", ""))
        recompute = str(claim.get("recompute", ""))
        if value is None or not source:
            ledger.add(text, value, unit, source, "UNVERIFIED",
                       "no value or no source given")
            continue
        if recompute.startswith("formula:"):
            try:
                formula = recompute[len("formula:"):]
                values = {
                    k: float(v)
                    for k, v in (claim.get("values") or {}).items()
                }
                recomputed = recompute_formula(formula, values)
                ledger.add_recomputed(text, value, unit, source, recomputed)
                continue
            except Exception as exc:  # noqa: BLE001
                ledger.add(text, value, unit, source, "FAILED",
                           f"recomputation error: {exc}")
                continue
        if recompute.startswith("csv:"):
            try:
                _, path, column = recompute.split(":", 2)
                # Re-add the column INSIDE the task container, where the
                # file actually lives. Output is one JSON line.
                script = (
                    "import csv, json, sys; "
                    f"rows=list(csv.DictReader(open({path!r}, newline='', encoding='utf-8', errors='replace'))); "
                    f"vals=[float(r[{column!r}]) for r in rows if (r.get({column!r}) or '').strip()]; "
                    "print(json.dumps({'total': sum(vals), 'n_rows': len(vals)}))"
                )
                result = await session.exec(f"python3 -c {json.dumps(script)}",
                                            timeout_sec=120)
                payload = json.loads(result.get("output", "").strip().splitlines()[-1])
                ledger.add_recomputed(text, value, unit, source, payload["total"])
                continue
            except Exception as exc:  # noqa: BLE001
                ledger.add(text, value, unit, source, "FAILED",
                           f"recomputation error: {exc}")
                continue
        if unit and claim.get("source_unit"):
            check = check_units(unit, str(claim["source_unit"]))
            if not check["ok"]:
                ledger.add(text, value, unit, source, "FAILED", check["note"])
                continue
        ledger.add_quoted(text, value, unit, source)
    return ledger


async def _write_evidence(session: Session, ledger: EvidenceLedger) -> None:
    await session.write_text("EVIDENCE.md", ledger.render_markdown())
    await session.write_text(
        "evidence.json",
        json.dumps({"claims": ledger.claims, "summary": ledger.summary()}, indent=2),
    )


def _is_build_script(path: str) -> bool:
    """True for files the model writes in order to build something.

    A build script is a script file (.py/.sh/...) or a file named
    build/makefile. Deliverable sources (CSV, JSON, MD, XLSX) are not
    build scripts: writing one does not imply a build step is pending.
    """
    base = os.path.basename(path).lower()
    return base in BUILD_SCRIPT_NAMES or base.endswith(BUILD_SCRIPT_SUFFIXES)


def _wrap_up_blockers(writes: dict[str, float],
                      last_bash_time: float | None,
                      deliverables: dict[str, float]) -> list[str]:
    """Why the run must not end yet. Pure function, unit-tested.

    `writes`: {path: wall-clock time (time.time()) of the model's last
    write_file}. Harness files (_harness/*) are ignored: claims.json and
    NOTES.md are not build inputs. `deliverables`: {path: mtime} of
    deliverable files found on disk (output/ tree, submission.zip,
    top-level .docx/.pdf/.xlsx). Empty when nothing deliverable-like
    exists yet. Both clocks are wall-clock epoch seconds, so the two
    dicts are directly comparable.
    """
    blockers: list[str] = []
    sources = {p: t for p, t in writes.items()
               if not p.replace("\\", "/").startswith(f"{HELPER_DIR}/")}
    # 1. A build script written after the last bash call was never run.
    for path in sorted(sources):
        if _is_build_script(path):
            if last_bash_time is None or sources[path] > last_bash_time:
                blockers.append(
                    f"build script {path} was written but never executed "
                    "since its last write -- run it with bash before "
                    "finishing, so the deliverable on disk is the latest "
                    "version"
                )
    # 2. A deliverable on disk is older than a source written after it.
    if deliverables and sources:
        newest_deliverable = max(deliverables.values())
        stale = sorted(p for p, t in sources.items()
                       if p not in deliverables and t > newest_deliverable)
        for path in stale:
            blockers.append(
                f"{path} was written after the newest deliverable, so the "
                "deliverable on disk is out of date -- rebuild it before "
                "finishing"
            )
    return blockers


async def _deliverable_mtimes(session: Session) -> dict[str, float]:
    """mtime of every deliverable-like file in the task container.

    A stat failure (or no such file) is not an error: it just means no
    deliverable exists yet, and the freshness check is skipped.
    """
    script = (
        "import json, os\n"
        "out = {}\n"
        "for root, dirs, files in os.walk('.'):\n"
        "    dirs[:] = [d for d in dirs if d != '_harness' "
        "and not d.startswith('.')]\n"
        "    for f in files:\n"
        "        p = os.path.join(root, f)\n"
        "        rel = os.path.relpath(p, '.')\n"
        "        top = rel.split(os.sep)[0]\n"
        "        is_top = os.sep not in rel\n"
        "        if top == 'output' or f == 'submission.zip' or "
        "(is_top and f.endswith(('.docx', '.pdf', '.xlsx'))):\n"
        "            try:\n"
        "                out[rel] = os.path.getmtime(p)\n"
        "            except OSError:\n"
        "                pass\n"
        "print(json.dumps(out))\n"
    )
    # Base64 the script: a multi-line `python3 -c` argument does not
    # survive the shell quoting (the newlines arrive as literal \n).
    payload = base64.b64encode(script.encode("utf-8")).decode("ascii")
    cmd = ("python3 -c "
           f"\"import base64; exec(base64.b64decode({payload!r}))\"")
    try:
        result = await session.exec(cmd, timeout_sec=60)
        payload = json.loads(result.get("output", "").strip().splitlines()[-1])
        return {str(k): float(v) for k, v in payload.items()}
    except Exception:  # noqa: BLE001
        return {}


async def _check_wrap_up(session: Session, writes: dict[str, float],
                         last_bash_time: float | None) -> list[str]:
    """Blockers to ending the run now (empty list = safe to stop)."""
    deliverables = await _deliverable_mtimes(session)
    return _wrap_up_blockers(writes, last_bash_time, deliverables)


# Deterministic per-sheet audit of a workbook deliverable (staged
# verification, siklus 6). Runs inside the task container: finds
# output/*.xlsx, else the first .xlsx inside output/submission.zip (or a
# top-level submission.zip), and reports per sheet the data-row count,
# columns that are entirely empty among data rows, and columns whose
# non-empty values are all identical (placeholder fill). Values, not
# just shape: the mv-strong workbook had 41 Register rows of literal
# "Requirement"/"Value" and 34 Alternatives rows sharing one labor
# figure, which a row count would have passed.
_WORKBOOK_AUDIT_SCRIPT = (
    "import glob, io, json, os, zipfile\n"
    "out = {}\n"
    "path = None\n"
    "for cand in sorted(glob.glob('output/*.xlsx')):\n"
    "    path = cand; break\n"
    "if path is None:\n"
    "    for zpath in ('output/submission.zip', 'submission.zip'):\n"
    "        if os.path.exists(zpath):\n"
    "            z = zipfile.ZipFile(zpath)\n"
    "            names = [n for n in z.namelist() if n.endswith('.xlsx')]\n"
    "            if names:\n"
    "                data = z.read(names[0])\n"
    "                path = '_harness/_audit_tmp.xlsx'\n"
    "                open(path, 'wb').write(data)\n"
    "            break\n"
    "if path is not None:\n"
    "    import openpyxl\n"
    "    wb = openpyxl.load_workbook(path, data_only=True)\n"
    "    for ws in wb.worksheets:\n"
    "        rows = list(ws.iter_rows(values_only=True))\n"
    "        data = [r for r in rows[1:] if any(v is not None and str(v).strip() != '' for v in r)]\n"
    "        empty_cols, constant_cols = [], []\n"
    "        for ci, header in enumerate(rows[0] if rows else []):\n"
    "            vals = [r[ci] for r in data if ci < len(r) and r[ci] is not None and str(r[ci]).strip() != '']\n"
    "            if not vals:\n"
    "                empty_cols.append(str(header))\n"
    "            elif len(vals) >= " + str(STAGED_CONSTANT_MIN_ROWS) + " and len({str(v) for v in vals}) == 1:\n"
    "                constant_cols.append(str(header))\n"
    "        out[ws.title] = {'rows': len(data), 'empty_cols': empty_cols, 'constant_cols': constant_cols}\n"
    "print(json.dumps({'workbook': path, 'sheets': out}))\n"
)


async def _workbook_audit(session: Session) -> dict | None:
    """Per-sheet audit of the workbook deliverable, or None.

    None means no workbook deliverable exists (yet) or the audit itself
    failed -- staged verification then skips silently, exactly like the
    wrap-up guard skips when no deliverable exists.
    """
    payload = base64.b64encode(
        _WORKBOOK_AUDIT_SCRIPT.encode("utf-8")).decode("ascii")
    cmd = ("python3 -c "
           f"\"import base64; exec(base64.b64decode({payload!r}))\"")
    try:
        result = await session.exec(cmd, timeout_sec=120)
        parsed = json.loads(result.get("output", "").strip().splitlines()[-1])
        if not parsed.get("workbook"):
            return None
        return parsed
    except Exception:  # noqa: BLE001
        return None


def _workbook_gaps(audit: dict | None) -> list[str]:
    """Gap strings from a workbook audit. Pure function, unit-tested.

    A sheet with no data rows, a column entirely empty among data rows,
    or a column with >= STAGED_CONSTANT_MIN_ROWS identical values is a
    gap: the model left a placeholder instead of computing per-item
    values. An empty audit (None or no sheets) is no gaps -- staged
    verification skips, it does not fail a run that has no workbook.
    """
    gaps: list[str] = []
    if not audit:
        return gaps
    for sheet, info in (audit.get("sheets") or {}).items():
        if info.get("rows", 0) == 0:
            gaps.append(f"sheet {sheet}: no data rows (header only)")
        for col in info.get("empty_cols") or []:
            gaps.append(f"sheet {sheet}: column {col} is entirely empty")
        for col in info.get("constant_cols") or []:
            gaps.append(
                f"sheet {sheet}: column {col} has the same value in every "
                "row -- placeholder fill, recompute per item"
            )
    return gaps


async def _repair_round(session: Session, client: ModelClient,
                        messages: list[dict], ledger: EvidenceLedger,
                        servers: dict, deadline: float,
                        notes: list | None = None) -> list[dict]:
    bad = [c for c in ledger.claims if c["status"] in ("FAILED", "UNVERIFIED")]
    if not bad:
        return messages
    detail = "\n".join(
        f"- [{c['status']}] {c['claim']}: {c['value']} {c['unit']} -- {c['check']}"
        for c in bad
    )
    messages.append(
        {
            "role": "user",
            "content": (
                "The deterministic evidence gate rejected these claims. "
                "Fix each one: either correct the number in the deliverable "
                "and in _harness/claims.json with a quoted source or a "
                "recomputation, or delete the number from the deliverable. "
                "Do not assert a new number without a source.\n" + detail
            ),
        }
    )
    return await _agent_loop(session, client, messages, servers, deadline,
                             max_turns=8, notes=notes)


def _load_rulepack(instruction: str,
                   pack_dir: str | None = None) -> tuple[str | None, str | None]:
    """Return (pack_name, pack_text) for the rule pack matching this task.

    The official eval's task message carries no task id, so packs are
    matched by TRIGGERS phrases in the instruction text: each pack file
    starts with a `# TRIGGERS: phrase one | phrase two` line and the
    first pack whose phrase (case-insensitive substring) appears in the
    instruction wins. Returns (None, None) when nothing matches or
    when RULEPACKS=0. Pure file read, no model cost.
    """
    if not RULEPACKS_ENABLED or not instruction:
        return None, None
    if pack_dir is None:
        here = os.path.dirname(os.path.abspath(__file__))
        pack_dir = os.path.join(here, RULEPACKS_DIR)
    if not os.path.isdir(pack_dir):
        return None, None
    needle = instruction.lower()
    for name in sorted(os.listdir(pack_dir)):
        if not name.endswith(".md"):
            continue
        path = os.path.join(pack_dir, name)
        try:
            with open(path, encoding="utf-8") as fh:
                text = fh.read()
        except OSError:
            continue
        triggers = ""
        for line in text.splitlines()[:5]:
            if line.strip().lower().startswith("# triggers:"):
                triggers = line.split(":", 1)[1]
                break
        phrases = [p.strip().lower() for p in triggers.split("|") if p.strip()]
        if phrases and any(p in needle for p in phrases):
            return name, text
    return None, None


async def _agent_loop(session: Session, client: ModelClient,
                      messages: list[dict], servers: dict, deadline: float,
                      max_turns: int = MAX_TURNS,
                      notes: list | None = None,
                      wrap80: bool = False) -> list[dict]:
    if notes is None:
        notes = []
    notes_idx: int | None = None
    wrote_anything = False  # any write_file tool call executed so far
    early_stop_nudges = 0  # times we refused an empty stop before writing
    # Wrap-up guard state (mv run, 30 Nov 2026): paths the model wrote
    # with their write times, and when bash last ran. A run must not end
    # while a build script it wrote has never run, or a deliverable on
    # disk is older than a source written after it.
    writes: dict[str, float] = {}
    last_bash_time: float | None = None
    wrap_up_refusals = 0
    # Empty-finish + claims guards (frame Gemini run, 11 Des 2026): the
    # model ended a turn with 0 content and 0 tool calls after writing
    # a complete deliverable, and the loop accepted it as a finish --
    # claims.json was never written and the evidence gate failed with
    # no repair possible. An empty reply is never a finish signal, and
    # a finish without claims.json leaves every number unverified, so
    # refuse both stops a bounded number of times.
    empty_finish_nudges = 0
    claims_nudges = 0
    # 80%-budget wrap-up warning (hermes-opus pattern): once, when 80%
    # of the loop's time budget is used, tell the model to stop
    # exploring and finalize the deliverable. Only in the main loop,
    # never in repair rounds.
    loop_started = time.monotonic()
    wrap80_at: float | None = None
    if wrap80 and deadline is not None:
        wrap80_at = loop_started + 0.8 * max(0.0, deadline - loop_started)
    wrap80_sent = False
    for turn in range(max_turns):
        if time.monotonic() > deadline or session.cancelled:
            break
        # Persistent working-notes slot (amnesia fix): rewrite the notes
        # message in full before every model call so trimmed history
        # cannot erase what was read. The slot sits at index 2, right
        # after the instruction -- never between an assistant message and
        # its tool results, so tool-call adjacency is preserved.
        if notes:
            text = "\n".join(notes)
            if len(text) > NOTES_MAX_CHARS:
                text = "[earlier notes dropped]\n" + text[-NOTES_MAX_CHARS:]
            content = (
                "WORKING NOTES -- persistent memory. Your context is "
                "trimmed, so these notes are what you remember. Do NOT "
                "re-read a file already listed here; use the facts below "
                "and keep building.\n" + text
            )
            if notes_idx is None:
                notes_idx = 2
                messages.insert(notes_idx, {"role": "user", "content": content})
            else:
                messages[notes_idx] = {"role": "user", "content": content}
        # Turn-budget reminders: small models on a capped provider explore
        # forever (one tool call per turn, trimmed history erases what they
        # read) and die with no deliverable. At one-third and two-thirds of
        # the turn budget, tell the model plainly to start writing -- an
        # imperfect deliverable on disk scores more than a perfect one
        # that never arrives. This mirrors the tasks' own "write a first
        # COMPLETE version early" instruction, which not every task carries.
        if turn in (max_turns // 3, (2 * max_turns) // 3):
            messages.append(
                {
                    "role": "user",
                    "content": (
                        f"You have used {turn} of {max_turns} turns. "
                        "Write the deliverable NOW with write_file, even if "
                        "values are provisional -- a complete draft on disk "
                        "scores more than nothing, and you can keep improving "
                        "it in the remaining turns. If you already started "
                        "it, keep improving it."
                    ),
                }
            )
        # 80%-budget wrap-up warning (hermes-opus pattern, invariant
        # candidate): once, when 80% of the loop's time budget is used,
        # stop exploring and finalize the deliverable.
        if (wrap80_at is not None and not wrap80_sent
                and time.monotonic() > wrap80_at):
            wrap80_sent = True
            messages.append(
                {
                    "role": "user",
                    "content": (
                        "You have used 80% of your time budget. Stop "
                        "exploring and verifying now. Write or finalize "
                        "the deliverable NOW with the best values you "
                        "have, make sure every number in it has a claim "
                        "row in _harness/claims.json, then finish. Do not "
                        "start any new analysis."
                    ),
                }
            )
        response = await client.ask(messages, tools=TOOLS, deadline=deadline)
        await session.usage(
            client.model,
            response["usage"]["input_tokens"],
            response["usage"]["output_tokens"],
            response["usage"]["cache_read_tokens"],
        )
        messages.append(
            {
                "role": "assistant",
                "content": response["content"],
                "tool_calls": [
                    {
                        "id": tc["id"],
                        "type": "function",
                        "function": {
                            "name": tc["name"],
                            "arguments": tc["arguments"],
                        },
                    }
                    for tc in response["tool_calls"]
                ],
            }
        )
        if response["content"]:
            session.final_message = response["content"][:2000]
        if not response["tool_calls"]:
            # Early-stop guard: a model that replies with no tool call
            # before writing anything has produced no deliverable and
            # scores 0. Refuse the stop (up to 3 times) and tell it to
            # call a tool. Once something is written, a bare reply is a
            # legitimate finish.
            if not wrote_anything and early_stop_nudges < 3:
                early_stop_nudges += 1
                messages.append(
                    {
                        "role": "user",
                        "content": (
                            "You replied without calling a tool, but no "
                            "deliverable has been written yet, so the run "
                            "would score 0. Keep working: make your next "
                            "tool call now. Use a real function call -- do "
                            "not write the tool call as plain text."
                        ),
                    }
                )
                continue
            if wrote_anything and wrap_up_refusals < MAX_WRAP_UP_REFUSALS:
                # Wrap-up guard: do not end while the last build never
                # ran or the deliverable on disk is stale. Refuse the
                # stop and name the exact file to execute or rebuild.
                blockers = await _check_wrap_up(session, writes,
                                                last_bash_time)
                if blockers:
                    wrap_up_refusals += 1
                    detail = "\n".join(f"- {b}" for b in blockers)
                    messages.append(
                        {
                            "role": "user",
                            "content": (
                                "You replied without calling a tool, but "
                                "the deliverable on disk is not the latest "
                                "version yet:\n" + detail + "\nFix that "
                                "with a real tool call now (execute the "
                                "script, or rebuild the deliverable), "
                                "then finish. Do not write the tool call "
                                "as plain text."
                            ),
                        }
                    )
                    continue
            if not (response["content"] or "").strip() \
                    and empty_finish_nudges < 3:
                # Empty-finish guard: 0 content + 0 tool calls is a
                # truncated/empty completion, not a decision to stop.
                empty_finish_nudges += 1
                messages.append(
                    {
                        "role": "user",
                        "content": (
                            "Your last reply was empty -- no text and "
                            "no tool call -- so the run cannot end "
                            "here. If the deliverable is complete, "
                            "first write _harness/claims.json (one "
                            "claim row per number in the deliverable, "
                            "each with its source), then finish with a "
                            "short text summary. Otherwise make your "
                            "next tool call now. Use a real function "
                            "call -- do not write the tool call as "
                            "plain text."
                        ),
                    }
                )
                continue
            if wrote_anything and claims_nudges < 2:
                # Claims guard: finishing without claims.json leaves
                # every number unverified and burns the repair round
                # on it. Get the file written inside the main loop,
                # while context and quota are fresh.
                try:
                    await session.read_text(f"{HELPER_DIR}/claims.json")
                except Exception:  # noqa: BLE001
                    claims_nudges += 1
                    messages.append(
                        {
                            "role": "user",
                            "content": (
                                "Before finishing, write "
                                "_harness/claims.json: one claim row "
                                "per number in your deliverable, each "
                                "with the value, unit, and the source "
                                "document it was computed from. The "
                                "evidence gate rejects a run with no "
                                "claims. Write the file with a real "
                                "write_file call, then finish."
                            ),
                        }
                    )
                    continue
            break
        for call in response["tool_calls"]:
            result = await _execute_tool(session, servers, call)
            if call["name"] == "write_file":
                wrote_anything = True
                try:
                    _wpath = json.loads(call["arguments"]).get("path", "")
                    if isinstance(_wpath, str) and _wpath:
                        # Wall clock, not monotonic: it is compared
                        # against filesystem mtimes in _wrap_up_blockers.
                        writes[_wpath] = time.time()
                except Exception:  # noqa: BLE001
                    pass
            if call["name"] == "bash":
                last_bash_time = time.time()
            if len(result) > MAX_TOOL_RESULT_CHARS:
                result = (
                    result[:MAX_TOOL_RESULT_CHARS]
                    + f"\n[truncated to {MAX_TOOL_RESULT_CHARS} chars]"
                )
            messages.append(
                {
                    "role": "tool",
                    "tool_call_id": call["id"],
                    "content": result,
                }
            )
            await session.log(f"tool {call['name']}: {len(result)} chars")
            # Compact working note (amnesia fix): one line per tool call,
            # kept in memory for the next turn's notes slot and on disk
            # in _harness/NOTES.md so the model can re-read it.
            try:
                args_preview = json.dumps(json.loads(call["arguments"]))[:120]
            except Exception:  # noqa: BLE001
                args_preview = str(call["arguments"])[:120]
            head = " ".join(result.split())[:NOTES_ENTRY_CHARS]
            notes.append(f"T{turn} {call['name']}({args_preview}): {head}")
        try:
            await session.write_text(
                f"{HELPER_DIR}/NOTES.md",
                "# Working notes (harness-kept, one line per tool call)\n\n"
                + "\n".join(notes) + "\n",
            )
        except Exception:  # noqa: BLE001
            pass
    return messages


async def solve(session: Session, client: ModelClient | None = None) -> str:
    """Run one task. Returns the final message sent with `done`."""
    client = client or ModelClient()
    started = time.monotonic()
    task_deadline = session.deadline
    budget_deadline = started + HARNESS_BUDGET_SEC
    deadline = min(
        d for d in (task_deadline, budget_deadline) if d is not None
    )
    wrap_up_at = deadline - WRAP_UP_SEC

    await session.log(
        f"emmi-bukti-harness: budget {HARNESS_BUDGET_SEC}s, "
        f"wrap-up {WRAP_UP_SEC}s before deadline, model {client.model}"
    )

    # Phase 0 -- digest first, no model cost.
    try:
        digest = await _run_digest(session)
    except TaskCancelled:
        await session.done("Task cancelled during digest. " + session.final_message)
        return session.final_message
    except Exception as exc:  # noqa: BLE001
        await session.log(f"digest failed: {exc}; continuing without it")
        digest = "(digest unavailable)"

    servers = {}
    if session.mcp_servers:
        try:
            servers = await _mcp_initialize(session)
        except Exception as exc:  # noqa: BLE001
            await session.log(f"MCP init failed: {exc}")

    messages: list[dict] = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {
            "role": "user",
            "content": (
                f"Task instruction:\n{session.instruction}\n\n"
                f"Workdir: {session.workdir}\n"
                f"Time budget: {int(deadline - started)} seconds total. "
                f"You must have a complete deliverable written by "
                f"{WRAP_UP_SEC} seconds before the deadline.\n\n"
                f"Input digest (read this first):\n{digest[:DIGEST_MAX_CHARS]}"
            ),
        },
    ]

    # Rule pack (Fase 3): per-task engineering rules distilled from the
    # task's own governing documents. Matched by triggers in the
    # instruction (the eval protocol carries no task id). Every rule
    # cites its source file -- verify each against that file before
    # applying it; a rule pack never overrides the instruction.
    pack_name, pack_text = _load_rulepack(session.instruction)
    if pack_text:
        await session.log(f"rule pack loaded: {pack_name}")
        messages.append(
            {
                "role": "user",
                "content": (
                    "TASK-SPECIFIC ENGINEERING RULES (rule pack "
                    f"{pack_name}). These are hard requirements distilled "
                    "from the task's governing documents -- each rule "
                    "cites its source file. Verify every rule against "
                    "the cited source before applying it, and check your "
                    "deliverable against this list before finishing. "
                    "Never apply a rule that contradicts the task "
                    "instruction.\n\n" + pack_text
                ),
            }
        )

    # Phase 1+2 -- plan and build, stopping at the wrap-up point.
    # Resume (Fase 3 hardening, 7 Des 2026): if a previous run left
    # _harness/NOTES.md on disk (e.g. killed by SIGTERM mid-run, as mv
    # attempt 1 was), seed the working notes from it so the new run
    # continues from where the old one stopped instead of re-reading
    # everything from scratch. The loop rewrites NOTES.md every turn,
    # so seeded notes persist.
    notes: list = []
    try:
        prior = await session.read_text(f"{HELPER_DIR}/NOTES.md")
        for line in prior.splitlines():
            line = line.strip()
            if line and not line.startswith("#"):
                notes.append(line)
        if notes:
            await session.log(f"resumed with {len(notes)} prior notes")
    except Exception:  # noqa: BLE001
        pass
    try:
        messages = await _agent_loop(
            session, client, messages, servers,
            deadline=min(deadline, wrap_up_at + WRAP_UP_SEC),
            max_turns=MAX_TURNS, notes=notes, wrap80=WRAP80_ENABLED,
        )
    except TaskCancelled:
        pass

    # Staged verification (siklus 6, HARNESS_STAGED=1 only): audit the
    # workbook deliverable per sheet and send the model back for repair
    # stages while gaps remain. A repair stage is a short agent loop
    # (max 10 turns) with the exact gaps listed; the audit re-runs after
    # each stage. At most MAX_STAGED_ROUNDS stages, and never past the
    # wrap-up point -- the evidence gate below still runs afterwards.
    if STAGED_ENABLED:
        for stage in range(MAX_STAGED_ROUNDS):
            if time.monotonic() > wrap_up_at:
                break
            audit = await _workbook_audit(session)
            gaps = _workbook_gaps(audit)
            await session.log(
                f"staged verification round {stage}: "
                f"{len(gaps)} gaps"
                + (f" in {audit['workbook']}" if audit else " (no workbook)")
            )
            if not gaps:
                break
            detail = "\n".join(f"- {g}" for g in gaps)
            messages.append(
                {
                    "role": "user",
                    "content": (
                        "The deterministic per-sheet audit found these "
                        "gaps in the deliverable workbook. Each one is a "
                        "placeholder, not a computed value. Fix them with "
                        "real tool calls: recompute each value from the "
                        "source documents, rebuild the deliverable, and "
                        "do not leave any column empty, identical across "
                        "rows, or filled with literal placeholder text.\n"
                        + detail
                    ),
                }
            )
            try:
                messages = await _agent_loop(
                    session, client, messages, servers, wrap_up_at,
                    max_turns=10, notes=notes,
                )
            except TaskCancelled:
                break

    # Phase 3 -- evidence gate (deterministic), with repair rounds.
    ledger = EvidenceLedger()
    for round_no in range(MAX_REPAIR_ROUNDS + 1):
        claims_error: str | None = None
        try:
            claims_text = await session.read_text(f"{HELPER_DIR}/claims.json")
            claims, claims_error = _parse_claims_file(claims_text)
        except Exception:  # noqa: BLE001
            claims = []
            await session.log("no _harness/claims.json found; all numbers UNVERIFIED")
        ledger = await _verify_claims(session, claims)
        if claims_error:
            # Gap 1 (fixed 7 Des 2026): a malformed claims.json used to
            # silently become "no claims" (the killed mv run wrote
            # markdown, not JSON). Now it is a FAILED gate entry, so the
            # repair round tells the model to rewrite the file.
            ledger.add("claims.json is malformed", None, "",
                       f"{HELPER_DIR}/claims.json", "FAILED",
                       claims_error + " -- rewrite the whole file as a "
                       "JSON list of claim rows")
        elif not claims:
            # Gap 2 (fixed 7 Des 2026): a run ending with 0 claims used
            # to pass the gate trivially. Now it fails explicitly, so
            # the repair round tells the model to write claims.
            ledger.add("no claims were written", None, "",
                       f"{HELPER_DIR}/claims.json", "FAILED",
                       "every number in the deliverable is unverified -- "
                       "write one claim row per number in "
                       "_harness/claims.json")
        await _write_evidence(session, ledger)
        summary = ledger.summary()
        await session.log(f"evidence gate round {round_no}: {summary}")
        if summary["FAILED"] == 0 and summary["UNVERIFIED"] == 0:
            break
        if round_no >= MAX_REPAIR_ROUNDS or time.monotonic() > wrap_up_at:
            break
        try:
            messages = await _repair_round(
                session, client, messages, ledger, servers, wrap_up_at,
                notes=notes,
            )
        except TaskCancelled:
            break

    summary = ledger.summary()
    final = (
        f"{session.final_message}\n\n"
        f"Evidence ledger: {summary['VERIFIED']} VERIFIED, "
        f"{summary['UNVERIFIED']} UNVERIFIED, {summary['FAILED']} FAILED "
        f"out of {summary['total']} claims. "
        f"Deliverables and EVIDENCE.md are in the workdir. "
        f"Model calls: {client.calls}, input tokens: "
        f"{client.total_input_tokens}, output tokens: "
        f"{client.total_output_tokens}."
    )
    await session.done(final)
    return final
