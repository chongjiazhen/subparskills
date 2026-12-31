# Edit-radius clause in the brief contract: prepared, not run

Ticket `.agents/tickets/006-brief-edit-radius-ab.md`. State at 2026-12-31.
Directory: [`edit-radius-ab-2026-12-31/`](edit-radius-ab-2026-12-31/).

**There is no result.** The fixture's implementation must come from a model that is
neither Claude nor Qwen, and no route to one is approved today. The briefs are not
written, because they must come after the implementation. No cell has run.

## What is here

| path | what |
| --- | --- |
| `prompts/author.txt` | The authoring prompt. It does not mention the later change, the tests or this study. |
| `prompts/change-request.txt` | The change both arms will be asked for, the same text in each. It describes behavior and names no source files. |
| `suite/base.py` | 29 cases: behavior before the change. Copied into each cell as `tests/test_base.py`, visible to the worker. |
| `suite/change.py` | 21 cases: the change. Held out, never copied into a cell. |
| `harness/import_fixture.py` | Accepts or refuses the author's output. Never repairs it. |
| `harness/run.py` | One cell, for the sonnet control or the local qwen target. |
| `harness/grade.py` | Diff size from git, correctness from the suites. |
| `harness/selftest.py` | Hand-made cases that prove the grader. |

The suite was written by a Claude model from `author.txt`. It was checked against a
throwaway implementation, also Claude-written, which is not in the repository and
must not become the fixture: before the change 29 of 29 base and 0 of 21 change
cases pass, after it all 50 pass.

## Metrics

- Primary: lines added plus deleted under `stockroom/`, pre-edit commit against the
  working tree. Test files and other files are counted separately.
- Correctness: both suites, on a copy holding only the cell's package. The case
  count is pinned, so a suite that fails to load is a FAIL.
- A FAIL never counts as a smaller diff. Correctness is reported for every cell.
- The grade also gives the size ignoring line endings. A worker that rewrites a file
  with CRLF inflates the primary number, and the pair shows it.

## Steps left, in order

1. Operator picks an author route. For a GPT model through `gpt-claude`, from Git
   Bash, with the model id changed if the operator picks another:

   ```sh
   STUDY=/c/wt/subparskills-006/docs/migration/edit-radius-ab-2026-12-31
   A=$(mktemp -d) && O=$(mktemp -d) && cp "$STUDY/prompts/author.txt" "$A/" && cd "$A" &&
   gpt-claude --model 'claude-gpt-5.6-sol[1m]' --effort medium \
     --dangerously-skip-permissions -p "$(cat author.txt)" \
     --output-format json < /dev/null > "$O/author.json" 2> "$O/author.err"
   python "$STUDY/harness/import_fixture.py" "$A" "$O/author.json" gpt-claude
   ```

   If the import refuses, author again from scratch; do not edit the code.
2. Commit `fixture/` and `AUTHOR.json`.
3. Write `prompts/brief-current.txt` and `prompts/brief-radius.txt`: the
   `parallel-execution` brief contract around the change request, and the same plus
   the edit-radius clause. Commit them. `run.py` refuses if this order is not in the
   git history.
4. Sonnet control, 4 launches, at most 6 with retries. `<work-dir>` is an empty
   directory outside any tree carrying agent instructions:

   ```sh
   for rep in 1 2; do for arm in current radius; do
     python "$STUDY/harness/run.py" <work-dir> claude $arm $rep; done; done
   ```

5. The deciding cells, once the operator approves arming `basalt-qwen4-12g` on
   `127.0.0.1:8090`: the same loop with `local` in place of `claude`.
6. Copy `<work-dir>/results/` to `transcripts/`, check it for personal data, write
   the verdict. The control does not decide the ticket; the local cells do.

## Checked and not checked

- `selftest.py`: 8 of 8 cases graded as expected, among them a minimal correct diff
  (PASS, 4 lines), a bloated correct diff (PASS, 14) and a small diff that breaks
  tests (FAIL, 2).
- `run.py` was run for both targets with a stub in place of the model CLI, in a
  throwaway repository. It refused uncommitted inputs, a brief committed with the
  fixture and a fixture committed after the brief. Stub cells are always void.
- Not exercised: a real `claude` or `qwen` launch from this runner, and whether a
  real author passes the base suite.
