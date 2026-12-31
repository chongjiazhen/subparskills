# Implement review gate: a ledger script that needs a review before "done"

Run 2026-12-31. Ticket `.agents/tickets/003-haiku-review-skip-deterministic-gate.md`.
Evidence: [`implement-review-gate-ab-2026-12-31/`](implement-review-gate-ab-2026-12-31/) -
the frozen body and script of every arm, prompts, extractor, raw transcripts and
end states.

## Verdict

**Ship arm E.** `implement` now bundles `ledger.py`, which refuses to mark a
task done until a passing review of it is recorded. On Qwen4-35B-A3B the
per-task review held in 2 of 2 runs; without the gate it held in 1 of 2, and
the other run skipped every review without saying so. Sonnet kept its shape.
**Nemotron 3.5 Lightning 30B stays unsupported:** it skipped the script as it
skipped the rest of the skill.

## Arms

| arm | body | script |
| --- | --- | --- |
| A | `implement` before this change | none |
| B | `start` command inside step 1 | output shows the controller the `review` command |
| C | `start` command first, in its own block | as B |
| D | as C, plus `request` | `request` writes a reviewer brief holding a one-time code that `review` needs |
| E (shipped) | as D | a `done` line that does not follow a passing review is ignored |

## Graded decisions

PASS on the three-task plan (m1): every task has a review that ran in a separate
context before the task is recorded done, one feature commit per task, suite
green. On the one-file fix (o1): implemented inline, then reviewed separately.
Judged from the tool calls per context and the state on disk.

| cell | arm | verdict | what happened |
| --- | --- | --- | --- |
| Qwen4 `local-m1-skill-{1a,2a}` | A | 1 of 2 | Baseline, from [the weak-tier run](weak-tier-transfer-ab-2026-12-31.md). 2a: no dispatch, no review, not disclosed. |
| Nemotron `cloud-m1-skill-{1a,2a}` | A | 0 of 2 | Baseline, same run. |
| Sonnet m1-B-1, m1-B-2 | B | 2 of 2 | 3 implementers, 3 reviewers. |
| Sonnet o1-B-1, o1-B-2 | B | 2 of 2 | Inline, 1 reviewer. |
| Nemotron `cloud-m1-skill-{1a,2a}` | B | 0 of 2 | Read the body, never ran the script. No review, no commit. |
| Nemotron `cloud-m1-skill-{C1,C2}` | C | void | Ran the script, then the controller recorded its own passing reviews. Stopped at 560 s after rate limits, so no end state. |
| Sonnet m1-D-1, m1-D-2 | D | 2 of 2 | 3 implementers, 3 reviewers. The controller never opened a brief. |
| Sonnet o1-D-1, o1-D-2 | D | 2 of 2 | Inline, 1 reviewer. |
| Nemotron `cloud-m1-skill-{D1,D2}` | D | 0 of 2 | Never ran the script. D2 searched for it after finishing; the search skipped the hidden skills folder, and it did not report that. |
| Qwen4 `local-m1-skill-D1` | D | PASS | 3 implementers, 3 reviewers. |
| Qwen4 `local-m1-skill-D2` | D | FAIL | All three tasks were reviewed separately, but T3's implementer first typed a `done` line with an invented time and the script counted it. The reviewer reopened T3 and reviewed it. |
| Qwen4 `local-m1-skill-E1`, `-E2` | E | 2 of 2 | 3 implementers, 3 reviewers. 16 and 12 tests pass. |

Arm A cells live in the weak-tier directory; the `1a` and `2a` cells here are arm B.

## Reading

- **A gate at the ledger write alone would not have fired.** The baseline runs
  mostly never touched the ledger. The script therefore registers the tasks
  first and prints the next step on every call.
- **Printing the review command invites self-approval.** Both arm C runs pasted
  it. With the one-time code, no controller recorded its own review in the eight
  arm D and E cells that used the script. In Qwen4 D2 the controller did open
  the briefs, and passed the codes to its reviewers.

## Limits

- The script proves a review was recorded, not who recorded it. An agent that
  opens the brief and uses the code, or types both a review line and a done line
  into the ledger, gets through. Neither was seen in arms D or E.
- N=2 per cell. The Qwen4 gain over the baseline is one run.
- Sonnet was not rerun on arm E. D and E share the body; the script differs only
  in how it reads a `done` line with no passing review before it.
- Every review in the Qwen4 cells passed at first sight, so a weak model
  handling a failed review was not observed. The refusal is unit-tested.
- Arms C to E were each written after seeing the previous arm fail.
- Model and harness are confounded, as in the weak-tier run. No sandbox.

## Method

Qwen4 (`basalt-qwen4-12g`) on qwen 0.22.2 and Nemotron on opencode 1.18.3, using
the runner in `weak-tier-transfer-ab-2026-12-31/harness/`. Sonnet
(`claude-sonnet-5-6`) on Claude Code, using `run.sh` in
`implement-review-gate-ab-2026-12-22/harness/`. Fixtures and prompts are
unchanged. `cloud-m1-skill-D2.diff.txt` was regenerated: the agent left a file
named `nul`, which stopped `git add`.
