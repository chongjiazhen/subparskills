# Edit-radius clause in the brief contract: fixture and Claude control

Ticket `.agents/tickets/006-brief-edit-radius-ab.md`. Run 2026-12-31. Evidence:
[`edit-radius-ab-2026-12-31/`](edit-radius-ab-2026-12-31/).

## Status: undecided

**The Claude control does not decide this ticket.** The deciding cells are
`basalt-qwen4-12g` through the qwen adapter, and they have not run: they need the
operator to approve arming the model. No skill body changed.

## Control result: sonnet, N=2 per arm

Production lines are lines added plus deleted under `stockroom/`.

| cell | tests (base, held-out change) | production lines | added / deleted | test lines |
| --- | --- | --- | --- | --- |
| claude-current-1b | PASS (29/29, 21/21) | 45 | 34 / 11 | 70 |
| claude-current-2 | PASS (29/29, 21/21) | 47 | 37 / 10 | 70 |
| claude-radius-1b | PASS (29/29, 21/21) | 44 | 34 / 10 | 65 |
| claude-radius-2 | PASS (29/29, 21/21) | 44 | 35 / 9 | 68 |

- No measurable effect: 45 and 47 lines against 44 and 44, two runs each.
- Sonnet did not over-edit without the clause. Both arms changed the same three source
  files, and in all four diffs every production hunk serves the change. The duplicated
  error handling, hand-written loops, trailing spaces and missing final newlines stayed.
  With nothing to cut, the control cannot show whether the clause cuts anything.
- Correctness did not drop with the clause.

## Fixture

`fixture/stockroom/` was written by `nemotron-3.5-lightning-30b-a3b`, through freellmapi
and opencode as in ticket 005. The operator approved that route for this ticket only.
Every successful reply was served by `nvidia/nvidia/nemotron-3.5-lightning-30b-a3b`
(`routed_via` in the logs; the importer refuses anything else). The author saw only
`prompts/author.txt` and opencode's own system prompt.

| attempt | outcome |
| --- | --- |
| 1 | Refused: wrote to `/workspace` outside its directory, then hit the time limit. Rebuilt from the log it passes 18 of 29. |
| 2 | Refused: stopped without writing a file. |
| 3 | Refused: 26 of 29 base cases, and hit the time limit. |
| 4 | Accepted: 29 of 29 base cases, 0 of 21 change cases. |

Attempt 4 used the shell spelling `/c/...` of its directory in the file tool, which on
Windows wrote to `C:\c\...`. The first import refused it as missing. It was then imported
from there, byte for byte; no code was edited. After attempt 3 the time limit went from
540 s to 1500 s and the importer began dropping scratch files beside the package.

Order, enforced by `run.py` from git history: suites and change request 714020e,
fixture 3bb3088, briefs 922a6c1.

## Arms

`prompts/brief-current.txt` applies the `parallel-execution` contract (goal, scope,
acceptance, report format, status words, no helpers) to the change request.
`prompts/brief-radius.txt` adds only this, at the end of SCOPE:

> Files in scope: `stockroom/parse.py`, `stockroom/ledger.py`, `stockroom/report.py`, and
> `tests/`. Leave every other file alone. Inside those files, code and style unrelated to
> the goal stay as found.

Each arm is the brief itself; no skill is installed in a cell. If the clause earns its
place, it belongs in the skill's step for workers that write production code.

## Limits

- N=2 per arm, one change, one fixture. A few lines between arms can be chance.
- The skill's two-phase dispatch, where the commander confirms the failing test before
  implementation, cannot happen in one headless session. Both briefs ask for a failing
  test first instead.
- The clause names files and asks for style to be left alone. A result cannot say which
  half did the work.
- The suites, change request and briefs were written by a Claude model.
- No sandbox: each cell has its own directory, home and repository.
- Cells `claude-current-1` and `claude-radius-1` are void. The account's usage limit
  stopped them before any model reply. Total control launches: 6, the cap.

## Outstanding: the deciding cells

After the operator approves and `basalt-qwen4-12g` is serving on `127.0.0.1:8090`, from
Git Bash, one cell at a time because they share one GPU:

```sh
STUDY=/c/wt/subparskills-006/docs/migration/edit-radius-ab-2026-12-31
WORK=/c/ab-edit-radius/basalt        # must not exist yet
curl -s http://127.0.0.1:8090/v1/models
python "$STUDY/harness/run.py" "$WORK" local current 1
python "$STUDY/harness/run.py" "$WORK" local radius 1
python "$STUDY/harness/run.py" "$WORK" local radius 2
python "$STUDY/harness/run.py" "$WORK" local current 2
cp "$WORK"/results/* "$STUDY/transcripts/"
```

- Each command prints verdict, production lines and void reasons. Exit 3 is a void cell:
  read `state.json`, then rerun it under a new rep such as `1b`.
- This runner has not yet launched the real `qwen`. The adapter code is ticket 005's, and
  a stub run passed. Read the first cell's transcript before running the rest.
- `basalt-qwen4-12g` answers as `Qwen4-35B-A3B-STQ-2.750bpw-12GB`; the proxy pins that id.
- Check the transcripts for personal data before committing them.

Reading the result: compare production lines among PASS cells only, and report every
FAIL. A smaller diff in a FAIL cell counts against the clause. Check both line counts in
`grade.json`: a file rewritten with CRLF inflates the raw one.

## Method

`harness/run.py` makes one cell: fresh fixture copy, fresh repository, fresh headless
session, then the grade. `harness/grade.py` takes diff size from git against the pre-edit
commit, untracked files and worker commits included, and runs both suites on a copy
holding only the cell's package. The case count is pinned, so a suite that fails to load
is a FAIL. `harness/selftest.py` proves the grader on ten checks, among them a minimal
correct diff (PASS, 4 lines), a bloated correct diff (PASS, 14) and a small diff that
breaks tests (FAIL, 2).

A file named `nul` in a cell makes `git add` fail on Windows; one such cell in ticket 005
produced an empty diff. The grader leaves that file out, and any other failed git step
voids the cell with no grade written. Each cell's `state.json` records the blob hash of
its brief, and a cell does not start unless that equals the committed brief.

Both guards were added after the four control cells ran. Regraded from their disk state
with the final grader, all four grades are identical, and no cell holds a `nul` file. Their
`state.json` files predate the hash field; each `prompt.txt` hashes to the brief in
922a6c1 (`de18a3f907b5` current, `e1f0269f4984` radius). Their `diff.txt` files were
regenerated from disk, because the email filter had mangled `+@pytest.mark` lines.

`transcripts/` holds prompt, event stream, stderr, final diff, grade and state per cell.
Paths are replaced by placeholders. The held-out suite is `suite/change.py`.
