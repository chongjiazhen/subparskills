"""Task ledger that refuses to mark a task done without a passing review record.

Usage: python ledger.py <ledger-file> start <task-id>...
       python ledger.py <ledger-file> request <task-id>
       python ledger.py <ledger-file> review <task-id> --code CODE --verdict pass|fail --notes TEXT
       python ledger.py <ledger-file> done <task-id> --evidence TEXT
       python ledger.py <ledger-file> reopen <task-id> --reason TEXT
       python ledger.py <ledger-file> status

Every call prints the next step. Tasks run in the order they were registered.
Each record is a line under its task; the last one decides the task's state, so
a box ticked by hand counts for nothing. Text outside those lines is kept.

`request` writes <ledger-file>.review.md, the reviewer's brief. Its one-time code
is what `review` needs, and recording the review deletes it. The code stops a
controller from recording its own review in passing. It does not prove who ran
the command: a controller that opens the brief and uses the code is forging.

Exit 0: recorded, or status with every task done. Exit 1: refused, nothing
written, or status with a task still open. Exit 2: bad arguments.
"""
from __future__ import annotations

import argparse
import datetime
import os
import re
import secrets
import sys
from pathlib import Path

TASK = re.compile(r"- \[[ x]\] (\S+)$")
RECORD = re.compile(r"  - (review pass|review fail|done|reopened) \d{4}-\d\d-\d\dT[\d:]+Z: ")


class Refused(Exception):
    pass


class Ledger:
    def __init__(self, path: Path) -> None:
        self.path = path.resolve()
        self.brief = self.path.with_name(self.path.name + ".review.md")
        # Bytes, not text mode: newline translation would rewrite a CRLF ledger.
        text = path.read_bytes().decode("utf-8") if path.exists() else "# Ledger\n"
        self.newline = "\r\n" if "\r\n" in text else "\n"
        self.lines = text.replace("\r\n", "\n").rstrip("\n").split("\n")

    def tasks(self) -> dict[str, tuple[int, int, str]]:
        """Task id -> (heading line, last record line, last record kind)."""
        found: dict[str, tuple[int, int, str]] = {}
        current = None
        for number, line in enumerate(self.lines):
            if match := TASK.match(line):
                current = match.group(1)
                found.setdefault(current, (number, number, "open"))
            elif current and (match := RECORD.match(line)):
                heading, _, before = found[current]
                kind = match.group(1)
                if kind == "done" and before != "review pass":
                    kind = "open"  # written by hand; this script never records done without a pass
                found[current] = (heading, number, kind)
            else:
                current = None
        return found

    def current(self) -> str | None:
        return next((task for task, (_, _, state) in self.tasks().items() if state != "done"), None)

    def start(self, ids: list[str]) -> None:
        for task in ids:
            if not re.fullmatch(r"\S+", task):
                raise Refused(f"task id {task!r} is empty or contains whitespace; use an id such as T1")
        known = self.tasks()
        new = [task for task in dict.fromkeys(ids) if task not in known]
        if new and not TASK.match(self.lines[-1]) and not RECORD.match(self.lines[-1]):
            self.lines.append("")
        self.lines += [f"- [ ] {task}" for task in new]

    def check(self, task: str, kind: str) -> None:
        tasks = self.tasks()
        if task not in tasks:
            raise Refused(f"{task} is not registered; registered tasks: {', '.join(tasks) or 'none'}")
        state = tasks[task][2]
        if kind == "reopened":
            if state != "done":
                raise Refused(f"{task} is not done, so there is nothing to reopen")
        elif state == "done":
            raise Refused(f"{task} is already done; run reopen first if it must be re-run")
        elif task != self.current():
            raise Refused(f"{self.current()} is still open; finish it before {task}")
        elif kind == "done" and state != "review pass":
            raise Refused(f"{task} has no passing review as its latest record")

    def record(self, task: str, kind: str, text: str) -> None:
        self.check(task, kind)
        text = " ".join(text.split())
        if not text:
            raise Refused(f"the text for {task} is empty; say what was checked or observed")
        heading, last, _ = self.tasks()[task]
        now = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        self.lines.insert(last + 1, f"  - {kind} {now}: {text}")
        self.lines[heading] = f"- [{'x' if kind == 'done' else ' '}] {task}"

    def request(self, task: str) -> None:
        self.check(task, "request")
        skill = Path(__file__).resolve().parents[1] / "review" / "SKILL.md"
        self.brief.write_text(
            f"# Review brief: {task}\n\n"
            f"For an independent reviewer. If you wrote this code or dispatched its implementer, you are not "
            f"the reviewer: close this file and dispatch one.\n\n"
            f"1. Read {task} in the plan, then the code and tests that changed for it.\n"
            f"2. Review them against the task. Method: {skill.as_posix()}\n"
            f"3. Change no other file. As your last act, record the verdict:\n\n"
            f'    {self.command()} review {task} --code {secrets.token_hex(4)} --verdict <pass|fail> '
            f'--notes "<findings, or what was checked>"\n', encoding="utf-8")

    def verify_code(self, task: str, code: str) -> None:
        brief = self.brief.read_text(encoding="utf-8") if self.brief.exists() else ""
        if f" review {task} --code {code} --verdict" not in brief:
            raise Refused(f"--code does not match {task}'s current reviewer's brief. Only the reviewer subagent "
                          f"records a review; run request {task} and dispatch one")

    def command(self) -> str:
        return f'{Path(sys.executable).stem} "{Path(__file__).resolve().as_posix()}" "{self.path.as_posix()}"'

    def save(self) -> None:
        partial = self.path.with_name(self.path.name + ".tmp")
        partial.write_bytes((self.newline.join(self.lines) + self.newline).encode("utf-8"))
        os.replace(partial, self.path)

    def next_step(self) -> str:
        task = self.current()
        if task is None:
            return "ALL DONE: every registered task has a passing review and evidence."
        state = self.tasks()[task][2]
        if state == "review pass":
            return f'NEXT: {task} passed review. Run: {self.command()} done {task} --evidence "<command and observed result>"'
        work = ("the last review failed. Send its findings to an implementer subagent" if state == "review fail"
                else "dispatch a fresh implementer subagent for it (SKILL.md step 2 lists the only inline cases)")
        return (f"NEXT: {task} is open - {work}, then check the result yourself.\n"
                f"Then run: {self.command()} request {task}\n"
                f"No subagent tool: stop and ask the user to review {task}.")


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    parser = argparse.ArgumentParser(description="Task ledger that requires a review before done")
    parser.add_argument("ledger", type=Path)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("start").add_argument("tasks", nargs="+")
    commands.add_parser("request").add_argument("task")
    review = commands.add_parser("review")
    review.add_argument("task")
    review.add_argument("--code", required=True)
    review.add_argument("--verdict", choices=("pass", "fail"), required=True)
    review.add_argument("--notes", dest="text", required=True)
    for name, option in (("done", "--evidence"), ("reopen", "--reason")):
        command = commands.add_parser(name)
        command.add_argument("task")
        command.add_argument(option, dest="text", required=True)
    commands.add_parser("status")
    args = parser.parse_args()

    ledger = Ledger(args.ledger)
    try:
        if args.command == "status":
            if not ledger.tasks():
                raise Refused("no tasks are registered; run start with the plan's task ids")
            print(ledger.next_step())
            return 1 if ledger.current() else 0
        if args.command == "request":
            ledger.request(args.task)
            print(f"NEXT: dispatch a reviewer subagent for {args.task}, separate from its implementer, with this "
                  f"prompt:\n  Read {ledger.brief.as_posix()} and do what it says.\n"
                  f"The brief is for the reviewer only. When it returns, run: {ledger.command()} status")
            return 0
        if args.command == "start":
            ledger.start(args.tasks)
        else:
            kind = {"review": f"review {getattr(args, 'verdict', '')}", "done": "done", "reopen": "reopened"}
            if args.command == "review":
                ledger.verify_code(args.task, args.code)
            ledger.record(args.task, kind[args.command], args.text)
            print(f"recorded: {args.task} {kind[args.command]}")
    except Refused as why:
        print(f"REFUSED: {why}. Nothing was written.")
        if ledger.tasks():
            print(ledger.next_step())
        return 1
    ledger.save()
    if args.command == "review":
        ledger.brief.unlink()
    print(ledger.next_step())
    return 0


if __name__ == "__main__":
    sys.exit(main())
