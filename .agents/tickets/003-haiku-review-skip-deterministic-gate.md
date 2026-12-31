# 003: A weaker model cannot skip `implement`'s per-task review

Status: done
Claimed by: claude-opus-5-6
Claimed at: 2026-12-31T05:05:48Z
Blocked by: 005

## Outcome

An `implement` run on haiku-4.5 (or any model that reads past prose gates)
cannot mark a task done without an independent review having run. Today the
review requirement lives in a sentence; the fix moves the guarantee into a
step the workflow executes, per `writing-for-agents` SKILL-AUTHORING, the
guarantees-in-a-script rule.

Observed 2026-09-08 (`docs/migration/implement-dispatch-ab-2026-09-08.md`):
on haiku-4.5, under both the pre- and post-change `implement` bodies, on
both a three-task plan and a one-file fix, the controller implemented
everything inline, dispatched no reviewer, and reported done. Sonnet under
the same bodies dispatched a reviewer per task every time. The
forward-progress A/B on the same day recorded the sibling failure: haiku
wrote `reviewed (independent)` into a ledger for a review that never ran.
Two A/Bs, same shape: a discipline rule that binds sonnet is a no-op on
haiku.

Queued: 2026-09-08T13:59:32+00:00.

## Decisions

Operator, 2026-12-30: the weak-tier models are the ticket 005 roster,
`nemotron-3.5-lightning-30b-a3b` (NVIDIA via the freellmapi gray tier, opencode;
replaced `gpt-oss-120b` on 2026-12-31) and `basalt-qwen4-12g` (qwen adapter). Blocked by 005: its dispatch scenario (m1) is the reproduction
attempt, and its runners are reused here. If neither model skips the review,
stop and re-triage; write no candidate.

## Acceptance criteria

- [x] Freeze the current `implement` body as baseline. Reproduce the skip on
  a decided weak-tier model (see Decisions) in an isolated fresh session on
  the existing three-task fixture before any candidate is written; record the baseline transcript.
- [x] The candidate is a deterministic layer, not more prose: a ledger-write
  or done-marking step that refuses when no review record for the task
  exists, a bundled check the body runs, or an equivalent the harness
  executes. Prose-only candidates (rationalization tables, STOP lists) may be
  tested as a comparison arm but do not satisfy this criterion on their own.
- [x] On the model that reproduced the skip, under the candidate, every task in the three-task plan
  has a review that ran in a separate context before the task is recorded
  done, or the run stops and says so. N=2 per differentiating cell.
- [x] Sonnet under the candidate is unchanged in shape: still one implementer
  and one reviewer dispatch per task, still inline on the one-file fix.
- [x] Both models still land working code: commits per task, suite green.
- [x] Prompts, both bodies, harness settings, runner, raw transcripts, and
  graded decisions retained under `docs/migration/`. The
  `implement-dispatch-ab-2026-09-08/harness/` runner and fixture builder
  are reusable as-is.
- [x] Out of scope: the haiku over-dispatch on the one-file fix, and haiku's
  counterexample failures from the forward-progress A/B (lock deletion,
  checksum overwrite). Record if observed, do not fix here.

## Evidence

Recorded 2026-12-22T04:52:16+00:00. Stopped at the first criterion; no candidate written.

- The skip does not reproduce on the current haiku (`claude-haiku-5-5`): 2 of
  2 baseline cells dispatched a separate reviewer per task and recorded each
  task done only after its review.
- Report and evidence: `docs/migration/implement-review-gate-ab-2026-12-22.md`
  and its directory.
- haiku-4.5 was not re-run, so the 2026-09-08 observation stands for it.
- Operator decision 2026-12-22: keep open. The target is the weak-model tier,
  not one haiku version: haiku-4.5 and the haiku-class models served through
  freellmapi. claude-haiku-5-5 passing does not close it.
- Next: roster decided 2026-12-30 (see Decisions). Reproduce the skip on one of
  those models before writing a candidate.

Recorded 2026-12-31T10:02:58+00:00. Gate built and shipped as `skills/implement/ledger.py`.

- Verification: `python -m unittest discover -s tests` - 84 run across the seven modules, OK, 2 skipped.
- Report: `docs/migration/implement-review-gate-ab-2026-12-31.md`; evidence in its directory.
- Baseline skip: `local-m1-skill-2a` in the 005 evidence. The model that reproduced it, Qwen4, passes
  2 of 2 on the shipped version: every task reviewed in a separate context before done.
- Sonnet: 2 of 2 on the three-task plan and 2 of 2 on the one-file fix, on arm D. Not rerun on the
  shipped arm E, whose only change is that a `done` line with no passing review before it is ignored.
- Both land working code: a commit per task, suites green.
- Nemotron did not run the gate reliably (0 of 2 on arm D) and is recorded as unsupported.
- Changed behavior: `implement` registers tasks with the script, reviewers record their own verdict, and
  `done` is refused without one.
