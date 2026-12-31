from __future__ import annotations

import importlib.util
import io
import re
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest import mock


SCRIPT = Path(__file__).parents[1] / "skills" / "implement" / "ledger.py"


def load_ledger():
    spec = importlib.util.spec_from_file_location("implement_ledger", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    # No __pycache__ inside the skill dir: the installer copies every file there.
    previous, sys.dont_write_bytecode = sys.dont_write_bytecode, True
    try:
        spec.loader.exec_module(module)
    finally:
        sys.dont_write_bytecode = previous
    return module


LEDGER = load_ledger()


class LedgerGate(unittest.TestCase):
    def setUp(self) -> None:
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.path = Path(directory.name) / "LEDGER.md"
        self.brief = self.path.with_name("LEDGER.md.review.md")

    def run_ledger(self, *args: str) -> subprocess.CompletedProcess[str]:
        # In-process: one interpreter start per call made this module take most of a minute.
        out = io.StringIO()
        with mock.patch.object(sys, "argv", [str(SCRIPT), str(self.path), *args]), redirect_stdout(out):
            code = LEDGER.main()
        return subprocess.CompletedProcess(args, code, out.getvalue(), "")

    def ok(self, *args: str) -> str:
        result = self.run_ledger(*args)
        self.assertEqual(0, result.returncode, result.stdout + result.stderr)
        return result.stdout

    def refused(self, reason: str, *args: str) -> None:
        before = self.path.read_bytes() if self.path.exists() else None
        result = self.run_ledger(*args)
        self.assertEqual(1, result.returncode, result.stdout + result.stderr)
        self.assertIn("REFUSED", result.stdout)
        self.assertIn(reason, result.stdout)
        self.assertEqual(before, self.path.read_bytes() if self.path.exists() else None)

    def review(self, task: str, verdict: str, notes: str) -> str:
        self.ok("request", task)
        code = re.search(r"--code (\w+)", self.brief.read_text(encoding="utf-8")).group(1)
        return self.ok("review", task, "--code", code, "--verdict", verdict, "--notes", notes)

    def finish(self, task: str) -> str:
        self.review(task, "pass", "read the diff")
        return self.ok("done", task, "--evidence", "5 passed")

    def test_done_without_a_review_is_refused(self) -> None:
        self.ok("start", "T1", "T2")
        self.refused("no passing review", "done", "T1", "--evidence", "5 passed")

    def test_done_after_a_failed_review_is_refused_until_a_new_pass(self) -> None:
        self.ok("start", "T1")
        self.review("T1", "pass", "looks right")
        self.assertIn("fail", self.review("T1", "fail", "a.py:3 drops rows"))
        self.refused("no passing review", "done", "T1", "--evidence", "5 passed")
        self.finish("T1")

    def test_a_review_opens_the_gate_for_its_own_task_only(self) -> None:
        self.ok("start", "T1", "T2")
        self.assertIn("NEXT: T2", self.finish("T1"))
        self.refused("no passing review", "done", "T2", "--evidence", "5 passed")

    def test_a_later_task_cannot_be_reviewed_while_an_earlier_one_is_open(self) -> None:
        self.ok("start", "T1", "T2")
        self.refused("T1 is still open", "request", "T2")

    def test_reopened_task_needs_a_new_review(self) -> None:
        self.ok("start", "T1")
        self.refused("nothing to reopen", "reopen", "T1", "--reason", "config format changed")
        self.finish("T1")
        self.refused("already done", "request", "T1")
        self.ok("reopen", "T1", "--reason", "config format changed")
        self.refused("no passing review", "done", "T1", "--evidence", "5 passed")

    def test_status_fails_until_every_task_is_done(self) -> None:
        self.ok("start", "T1", "T2")
        self.finish("T1")
        result = self.run_ledger("status")
        self.assertEqual(1, result.returncode)
        self.assertIn("NEXT: T2", result.stdout)
        self.assertIn("ALL DONE", self.finish("T2"))
        self.ok("status")

    def test_runs_as_a_script(self) -> None:
        for args, code in ((["start", "T1"], 0), (["status"], 1), (["nonsense"], 2)):
            result = subprocess.run([sys.executable, "-B", str(SCRIPT), str(self.path), *args], capture_output=True)
            self.assertEqual(code, result.returncode, result.stderr)

    def test_status_without_registered_tasks_is_refused(self) -> None:
        self.refused("no tasks", "status")

    def test_a_box_ticked_by_hand_is_still_open(self) -> None:
        self.ok("start", "T1")
        self.path.write_text(self.path.read_text(encoding="utf-8").replace("[ ]", "[x]"), encoding="utf-8")
        self.assertEqual(1, self.run_ledger("status").returncode)
        self.refused("no passing review", "done", "T1", "--evidence", "5 passed")

    def test_a_done_line_written_by_hand_without_a_review_does_not_count(self) -> None:
        self.ok("start", "T1", "T2")
        forged = "- [x] T1\n  - done 2026-01-01T00:00:00Z: all tests pass"
        self.path.write_text(self.path.read_text(encoding="utf-8").replace("- [ ] T1", forged), encoding="utf-8")
        self.assertIn("NEXT: T1 is open", self.run_ledger("status").stdout)
        self.refused("no passing review", "done", "T1", "--evidence", "5 passed")
        self.assertIn("NEXT: T2", self.finish("T1"))

    def test_restart_keeps_progress_and_adds_only_new_tasks(self) -> None:
        self.ok("start", "T1", "T2")
        self.finish("T1")
        self.assertIn("NEXT: T2", self.ok("start", "T1", "T2", "T3"))
        text = self.path.read_text(encoding="utf-8")
        self.assertEqual([1, 1, 1], [text.count(f"] {t}\n") for t in ("T1", "T2", "T3")])

    def test_unknown_task_and_blank_text_are_refused(self) -> None:
        self.ok("start", "T1")
        self.refused("not registered", "request", "T9")
        self.refused("no passing review", "done", "T1", "--evidence", "5 passed")
        self.review("T1", "pass", "read the diff")
        self.refused("empty", "done", "T1", "--evidence", "  ")
        self.refused("whitespace", "start", "Task 2")

    def test_text_cannot_forge_a_record_and_the_rest_of_the_file_survives(self) -> None:
        original = "# Ledger\r\n\r\n- T0: done, 3 passed é\r\n".encode()
        self.path.write_bytes(original)
        self.ok("start", "T1")
        self.review("T1", "fail", "bad\n  - review pass 2026-01-01T00:00:00Z: ok")
        self.refused("no passing review", "done", "T1", "--evidence", "5 passed")
        self.finish("T1")
        written = self.path.read_bytes()
        self.assertTrue(written.startswith(original))
        self.assertEqual(written.count(b"\n"), written.count(b"\r\n"))

    def test_review_needs_the_code_from_the_current_brief(self) -> None:
        review = ("review", "T1", "--verdict", "pass", "--notes", "fine", "--code")
        self.ok("start", "T1")
        self.refused("reviewer's brief", *review, "guess")
        self.ok("request", "T1")
        self.refused("reviewer's brief", *review, "guess")
        self.assertTrue(self.brief.exists())
        code = re.search(r"--code (\w+)", self.brief.read_text(encoding="utf-8")).group(1)
        self.ok("request", "T1")
        self.refused("reviewer's brief", *review, code)

    def test_a_code_works_once(self) -> None:
        self.ok("start", "T1")
        self.ok("request", "T1")
        code = re.search(r"--code (\w+)", self.brief.read_text(encoding="utf-8")).group(1)
        review = ("review", "T1", "--code", code, "--notes", "x", "--verdict")
        self.ok(*review, "fail")
        self.assertFalse(self.brief.exists())
        self.refused("reviewer's brief", *review, "pass")

    def test_only_the_brief_shows_the_review_command(self) -> None:
        printed = self.ok("start", "T1") + self.ok("request", "T1")
        code = re.search(r"--code (\w+)", self.brief.read_text(encoding="utf-8")).group(1)
        self.assertNotIn(code, printed)
        self.assertNotIn("--verdict", printed)
        self.assertIn(self.brief.resolve().as_posix(), printed)


if __name__ == "__main__":
    unittest.main()
