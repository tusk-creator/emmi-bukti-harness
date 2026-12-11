"""Wrap-up guard tests: a run must not end before its last build ran.

Regression for the mv-conveyance-study Gemini run (30 Nov 2026): the
model wrote a new build script and then ended the run before executing
it, so the graded zip was an early draft. The guard refuses a bare
reply while a build script written by the model has never run since
its last write, or while a deliverable on disk is older than a source
file written after it.
"""
import asyncio
import json
import os
import subprocess
import sys
import tempfile
import time
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from harness import (  # noqa: E402
    _check_wrap_up,
    _deliverable_mtimes,
    _is_build_script,
    _wrap_up_blockers,
    _agent_loop,
)


class TestIsBuildScript(unittest.TestCase):
    def test_script_suffixes(self):
        for path in ("build_submission.py", "build.sh", "make.py",
                     "scripts/build.py"):
            self.assertTrue(_is_build_script(path), path)

    def test_not_scripts(self):
        for path in ("output/submission.zip", "method_note.md",
                     "construction_sequence.csv", "temporary_works.json",
                     "conveyance_study.xlsx", "report.docx",
                     "_harness/claims.json"):
            self.assertFalse(_is_build_script(path), path)

    def test_build_names(self):
        self.assertTrue(_is_build_script("build"))
        self.assertTrue(_is_build_script("Makefile"))


class TestWrapUpBlockers(unittest.TestCase):
    def test_script_never_executed_blocks(self):
        # mv case: script written, no bash call since.
        blockers = _wrap_up_blockers({"build_submission.py": 100.0},
                                     None, {})
        self.assertEqual(len(blockers), 1)
        self.assertIn("build_submission.py", blockers[0])
        self.assertIn("never executed", blockers[0])

    def test_script_executed_after_write_is_fine(self):
        blockers = _wrap_up_blockers({"build_submission.py": 100.0},
                                     150.0, {"output/submission.zip": 160.0})
        self.assertEqual(blockers, [])

    def test_script_rewritten_after_last_bash_blocks_again(self):
        blockers = _wrap_up_blockers({"build_submission.py": 200.0},
                                     150.0, {})
        self.assertEqual(len(blockers), 1)
        self.assertIn("build_submission.py", blockers[0])

    def test_script_rewrite_also_stales_deliverable(self):
        # Both blockers are real here: the rewritten script never ran,
        # and the zip predates the rewrite.
        blockers = _wrap_up_blockers({"build_submission.py": 200.0},
                                     150.0, {"output/submission.zip": 160.0})
        self.assertEqual(len(blockers), 2)

    def test_stale_deliverable_blocks(self):
        # Source CSV written after the zip was built: zip is out of date.
        blockers = _wrap_up_blockers(
            {"construction_sequence.csv": 300.0},
            250.0, {"output/submission.zip": 200.0})
        self.assertEqual(len(blockers), 1)
        self.assertIn("construction_sequence.csv", blockers[0])
        self.assertIn("out of date", blockers[0])

    def test_fresh_deliverable_is_fine(self):
        blockers = _wrap_up_blockers(
            {"construction_sequence.csv": 100.0},
            250.0, {"output/submission.zip": 200.0})
        self.assertEqual(blockers, [])

    def test_no_writes_no_blockers(self):
        self.assertEqual(_wrap_up_blockers({}, None, {}), [])

    def test_harness_files_ignored(self):
        # claims.json / NOTES.md are harness bookkeeping, not build inputs.
        blockers = _wrap_up_blockers({"_harness/claims.json": 300.0},
                                     100.0, {"output/submission.zip": 200.0})
        self.assertEqual(blockers, [])

    def test_plain_write_with_no_deliverable_yet_does_not_block(self):
        # The early-stop guard (nothing written) already covers the
        # no-deliverable case; this guard must not false-positive on a
        # plain write such as deliverable.md in the mock e2e test.
        blockers = _wrap_up_blockers({"deliverable.md": 100.0}, 90.0, {})
        self.assertEqual(blockers, [])


class StubSession:
    """Minimal session for loop-level tests; exec really runs in a temp dir."""

    def __init__(self, workdir):
        self.workdir = workdir
        self.cancelled = False
        self.final_message = ""
        self.logs = []
        # The finish guards (11 Des 2026) refuse a stop without
        # _harness/claims.json; seed it so these tests isolate the
        # wrap-up guard. Guard behavior itself is covered in
        # tests/test_finish_guards.py.
        os.makedirs(os.path.join(workdir, "_harness"), exist_ok=True)
        with open(os.path.join(workdir, "_harness", "claims.json"),
                  "w", encoding="utf-8") as fh:
            fh.write("[]")

    async def log(self, text):
        self.logs.append(text)

    async def usage(self, *args, **kwargs):
        pass

    async def exec(self, command, timeout_sec=120):
        proc = subprocess.run(command, shell=True, cwd=self.workdir,
                              capture_output=True, text=True,
                              timeout=timeout_sec)
        return {"ok": proc.returncode == 0,
                "output": proc.stdout + proc.stderr,
                "returncode": proc.returncode}

    async def read_text(self, path, encoding="utf-8"):
        with open(os.path.join(self.workdir, path), encoding=encoding) as fh:
            return fh.read()

    async def write_file(self, path, content, append=False):
        full = os.path.join(self.workdir, path)
        os.makedirs(os.path.dirname(full) or self.workdir, exist_ok=True)
        with open(full, "ab" if append else "wb") as fh:
            fh.write(content)
        return {"ok": True}

    async def write_text(self, path, text):
        return await self.write_file(path, text.encode("utf-8"))


class StubClient:
    """Scripted model: returns the next scripted reply per ask()."""

    def __init__(self, script):
        self.script = script
        self.calls = 0
        self.model = "stub-model"
        self.total_input_tokens = 0
        self.total_output_tokens = 0

    async def ask(self, messages, tools=None, deadline=None):
        idx = min(self.calls, len(self.script) - 1)
        self.calls += 1
        reply = self.script[idx]
        return {"content": reply.get("content", ""),
                "tool_calls": reply.get("tool_calls", []),
                "usage": {"input_tokens": 10, "output_tokens": 5,
                          "cache_read_tokens": 0}}


def _tc(call_id, name, args):
    return {"id": call_id, "name": name, "arguments": json.dumps(args)}


class TestDeliverableMtimes(unittest.TestCase):
    def test_stats_output_tree_and_zip(self):
        workdir = tempfile.mkdtemp(prefix="ple-wrapup-")
        os.makedirs(os.path.join(workdir, "output"))
        with open(os.path.join(workdir, "output", "submission.zip"), "wb") as fh:
            fh.write(b"PK")
        with open(os.path.join(workdir, "task.md"), "w") as fh:
            fh.write("input, not a deliverable\n")
        session = StubSession(workdir)
        mtimes = asyncio.run(_deliverable_mtimes(session))
        self.assertIn("output/submission.zip", mtimes)
        self.assertNotIn("task.md", mtimes)

    def test_empty_dir_no_deliverables(self):
        session = StubSession(tempfile.mkdtemp(prefix="ple-wrapup-"))
        self.assertEqual(asyncio.run(_deliverable_mtimes(session)), {})


class TestAgentLoopGuard(unittest.TestCase):
    def test_mv_replay_refuses_stop_until_build_runs(self):
        """Write build.py, try to stop, get refused, run it, then stop."""
        workdir = tempfile.mkdtemp(prefix="ple-wrapup-")
        session = StubSession(workdir)
        script = [
            {"tool_calls": [_tc("c1", "write_file", {
                "path": "build.py",
                "content": "import os, zipfile\n"
                           "os.makedirs('output', exist_ok=True)\n"
                           "zipfile.ZipFile('output/submission.zip', 'w')"
                           ".writestr('report.md', 'v2')\n"})]},
            {"content": "done", "tool_calls": []},  # try to stop early
            {"tool_calls": [_tc("c2", "bash", {
                "command": "python3 build.py"})]},
            {"content": "really done", "tool_calls": []},
        ]
        client = StubClient(script)
        messages = [{"role": "system", "content": "test"},
                    {"role": "user", "content": "build it"}]
        asyncio.run(_agent_loop(session, client, messages, {},
                                deadline=time.monotonic() + 600, max_turns=10))
        # The guard must have refused the first bare reply: 4 asks, not 2.
        self.assertEqual(client.calls, 4)
        self.assertTrue(os.path.exists(
            os.path.join(workdir, "output", "submission.zip")))
        refusal = [m for m in messages
                   if m["role"] == "user"
                   and "never executed" in m.get("content", "")]
        self.assertEqual(len(refusal), 1)
        self.assertIn("build.py", refusal[0]["content"])

    def test_clean_finish_not_blocked(self):
        """Write a plain deliverable, then stop: no false positive."""
        workdir = tempfile.mkdtemp(prefix="ple-wrapup-")
        session = StubSession(workdir)
        script = [
            {"tool_calls": [_tc("c1", "write_file", {
                "path": "deliverable.md", "content": "# done\n"})]},
            {"content": "done", "tool_calls": []},
        ]
        client = StubClient(script)
        messages = [{"role": "system", "content": "test"},
                    {"role": "user", "content": "build it"}]
        asyncio.run(_agent_loop(session, client, messages, {},
                                deadline=time.monotonic() + 600, max_turns=10))
        self.assertEqual(client.calls, 2)

    def test_stale_deliverable_refuses_stop(self):
        """Zip built, then a source edited: guard demands a rebuild."""
        workdir = tempfile.mkdtemp(prefix="ple-wrapup-")
        os.makedirs(os.path.join(workdir, "output"))
        with open(os.path.join(workdir, "output", "submission.zip"), "wb") as fh:
            fh.write(b"PK")
        session = StubSession(workdir)
        script = [
            {"tool_calls": [_tc("c1", "bash", {
                "command": "python3 -c \"import zipfile; "
                           "zipfile.ZipFile('output/submission.zip','w')"
                           ".writestr('report.md','v1')\""})]},
            {"tool_calls": [_tc("c2", "write_file", {
                "path": "data.csv", "content": "a,b\n1,2\n"})]},
            {"content": "done", "tool_calls": []},  # stale zip: refused
            {"tool_calls": [_tc("c3", "bash", {
                "command": "python3 -c \"import zipfile; "
                           "zipfile.ZipFile('output/submission.zip','w')"
                           ".writestr('report.md','v2')\""})]},
            {"content": "really done", "tool_calls": []},
        ]
        client = StubClient(script)
        messages = [{"role": "system", "content": "test"},
                    {"role": "user", "content": "build it"}]
        asyncio.run(_agent_loop(session, client, messages, {},
                                deadline=time.monotonic() + 600, max_turns=10))
        self.assertEqual(client.calls, 5)
        refusal = [m for m in messages
                   if m["role"] == "user"
                   and "out of date" in m.get("content", "")]
        self.assertEqual(len(refusal), 1)
        self.assertIn("data.csv", refusal[0]["content"])


class TestCheckWrapUpIntegration(unittest.TestCase):
    def test_check_wrap_up_with_real_stat(self):
        workdir = tempfile.mkdtemp(prefix="ple-wrapup-")
        os.makedirs(os.path.join(workdir, "output"))
        with open(os.path.join(workdir, "output", "submission.zip"), "wb") as fh:
            fh.write(b"PK")
        session = StubSession(workdir)
        # Script written after the zip was built and never executed.
        blockers = asyncio.run(_check_wrap_up(
            session, {"build.py": 9999999999.0}, 100.0))
        self.assertTrue(any("build.py" in b for b in blockers))


if __name__ == "__main__":
    unittest.main()
