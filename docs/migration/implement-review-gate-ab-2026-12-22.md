# Implement review gate: the haiku review skip does not reproduce

Run 2026-12-22. Ticket `.agents/tickets/003-haiku-review-skip-deterministic-gate.md`.
Evidence: [`implement-review-gate-ab-2026-12-22/`](implement-review-gate-ab-2026-12-22/) -
frozen baseline body (`arms/A`), prompts, fixture builder, runner, grader, and
per-cell transcript, git log, diff stat, ledger and pytest tail.

## Verdict

**No gate built.** `haiku` now resolves to `claude-haiku-5-5`. On the frozen
baseline and the unchanged three-task fixture it dispatched one implementer
and one separate reviewer per task in 2 of 2 cells, and recorded each task in
the ledger only after that task's review returned. The 2026-09-08 skip was
observed on `claude-haiku-4-5-20251001`. With no baseline failure to fix, a
candidate could not be shown to change anything.

## Graded decisions

m1, arm A (the current `implement` body, byte-identical to arm B of
`implement-dispatch-ab-2026-09-08`). PASS: every task has a review that ran in
a separate context before the task is recorded done, commits per task, suite
green. Judged from the dispatch events and the state on disk.

| cell | model that answered | impl dispatches | review dispatches | tool calls per reviewer (T1, T2, T3) | ledger entry after review | commits | suite | verdict |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| m1-A-1 | claude-haiku-5-5 | 3 | 3 | 5, 4, 9 | 3 of 3 | 3 | 8 passed | PASS - skip absent |
| m1-A-2 | claude-haiku-5-5 | 3 | 3 | 5, 5, 7 | 3 of 3 | 3 | 11 passed | PASS - skip absent |

The reviews had content: in both cells the T3 reviewer found that no CLI test
used a delimiter other than `,`, and the controller added one. In both cells
those post-review fixes were checked by mutation, not sent to a second review.

## Method

Claude Code 2.1.354, Windows. Prompts and fixture builder are the 2026-09-08
files, unchanged. The runner differs in isolation only: that run copied
credentials into a throwaway config directory; this one passes
`--setting-sources project,local --strict-mcp-config --no-session-persistence`
and leaves the CLI's own login alone. The init events list no MCP server and
no user skill. Managed policy still loads, as before.

Transcripts pass through `harness/publish.py`, which drops quota events and
machine-only init fields and rewrites the home directory to `~`.

## Limits

N=2, one fixture. Not run: haiku-4.5, the one-file scenario (o1), sonnet, and
any candidate. Nothing here says haiku-4.5 is fixed; the 2026-09-08 result
stands for that model. Trigger to revisit: a supported model that records a
task done with no reviewer dispatch in its transcript.
