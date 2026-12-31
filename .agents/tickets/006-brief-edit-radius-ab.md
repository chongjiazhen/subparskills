# 006: A/B - does an edit-radius cap in the brief contract reduce over-editing

Status: done
Claimed by: claude-opus-5-6
Claimed at: 2026-12-31T08:13:23Z
Blocked by: None

## Outcome

A verdict on whether naming the in-scope files and an "unrelated style stays
as found" line in the `parallel-execution` brief contract measurably shrinks a
worker's diff on code it did not write, without costing correctness.

The prior is arXiv 2609.03894 (Crocodil): four open-weight models edited their
own implementations up to 14% less than each other's, on 14 of 16 pairings.
The paper's mitigation is post-training (GRPO + LoRA on Olmo3 7B) and does not
transfer to a catalog of prose skills. The open question is whether the prose
half of the same idea - a scope cap in the brief - buys any of it.

The effect did NOT hold for the one closed model tested: Haiku 4.5's minimum
edit distance fell on GPT-OSS 20B's code, not its own. The authors flag this
as unexplained and note GPT-5 and Claude Opus were not evaluated. So the cell
that matters here is the local-transport worker, not a Claude subagent, and a
null result on sonnet is not evidence of absence on qwen.

The atelier private half of this line already shipped 2026-09-09 in
`guidelines/delegation.md` §2 - that surface is operator-register and owes no
A/B. This ticket covers only the portable half, which would change a skill
body every harness loads.

Queued: 2026-09-09T15:40:48+00:00.

## Decisions

Operator, 2026-12-30:

- A null result on Claude models does not drop the line. Claude is the
  control; the local-transport result decides.
- The cap applies only to briefs for workers that write production code, not
  to every brief.
- The local model is `basalt-qwen4-12g` through the qwen adapter, as in ticket
  005. Arming it needs the operator's go-ahead.

## Acceptance criteria

- [x] A fixture where the implementation under edit was written by a
      DIFFERENT model than the editor - that cross-model pairing is the whole
      effect, and a same-model fixture cannot measure it. Generate the
      implementation arm-blind, before either brief body is chosen.
- [x] Two arms: current `parallel-execution` body, and that body plus the
      edit-radius clause, scoped to production-code workers. N=2 per differentiating cell, isolated fresh
      sessions, same fixture copy per cell.
- [x] `basalt-qwen4-12g` through the qwen adapter, since local transport
      is the measured cell. A Claude arm is a control, not the result.
- [x] Primary metric is diff size against the pre-edit tree, graded from disk
      (`git diff --stat`), never from the worker's own summary. Secondary
      metric is the fixture's test suite - a smaller diff that breaks tests is
      a fail, not a win.
- [x] Report the correctness metric even when the diff metric wins. A scope
      cap that buys a smaller diff by skipping required work is the failure
      mode this ticket is most likely to produce.
- [x] Raw transcripts, per-cell disk state and graded decisions retained under
      `docs/migration/`.
- [x] Out of scope: changing any skill body on a null result, per-model prompt
      tuning, and the post-training half of the paper.

## Evidence

Verified 2026-12-31. Report: `docs/migration/edit-radius-ab-2026-12-31.md`; raw
transcripts, diffs and grades in `transcripts/` in its directory.

- Command: `harness/run.py <work-dir> local <arm> <rep>`, four cells, all valid, all PASS.
- Verdict on `basalt-qwen4-12g`: null. 76 and 69 production lines without the clause, 73
  and 77 with it. Both clause cells still stripped unrelated trailing spaces.
- Sonnet control: null, 45 and 47 against 44 and 44.
- Changed behavior: none. No skill body changed.
- Fixture written by `nemotron-3.5-lightning-30b-a3b`, committed before either brief.
