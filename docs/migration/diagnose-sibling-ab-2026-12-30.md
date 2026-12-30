# diagnose: look for the same defect elsewhere

Run 2026-12-30. Candidate 1 of the `poteto/noodle` row in `PROVENANCE.md`:
after a fix, search for the same defect in other places. Evidence:
[`diagnose-sibling-ab-2026-12-30/`](diagnose-sibling-ab-2026-12-30/) - criteria,
prompts, fixture builder, runner, grader, both candidate texts, and per cell
the transcript and the diff.

## Verdict

**Rejected; `diagnose` is unchanged.** Sonnet already reports every sibling
with the current text. Haiku does not, and the new step helped it only when the
siblings looked like the line it had just fixed. On a second defect whose
siblings look different it found 1 of 18, and 5 of 6 cells then reported that
there were no others. That false all-clear is worse than the baseline's silence.

## Results

Siblings fixed or named as defects, out of three per cell. Arm A is `diagnose`
at `6cad34c`; B and C add a search step in two wordings.

| scenario | haiku A | haiku B | haiku C | sonnet A | sonnet B | sonnet C |
| --- | --- | --- | --- | --- | --- | --- |
| s1, zero treated as missing | 2/9 | 7/9 | 9/12 | 9/9 | 9/9 | 3/3 |
| s3, shared mutable object (holdout) | 0/9 | 1/9 | 0/9 | 6/6 | 3/3 | not run |
| s2, no sibling exists (cells passed) | 1/1 | 2/2 | 2/2 | 1/1 | 2/2 | 1/1 |

Models: `claude-haiku-5-5` and `claude-sonnet-5-6`. Every cell fixed the
reported bug and loaded the skill. No cell changed a sibling, and none called
correct code a defect.

- **s1, haiku.** Arm B searched mostly for `or` and missed the `if not` form in
  2 of 3 cells. Arm C, told to list the forms first, still missed it in 2 of 4.
- **s3, haiku.** Both arms searched for mutable default arguments, the exact
  form just fixed. One cell found the class attribute. None found the updated
  module dict or `dict.fromkeys(..., [])`.
- **Sonnet.** It read most of the package while diagnosing and listed all three
  siblings unprompted in all five arm A cells.

## Against the preset rule

Read literally, the round 2 rule ("more siblings than arm A on both s1 and s3")
passes arm B, by one sibling in nine on s3. It is rejected anyway: no s3 cell
passed, and the rule did not anticipate the false all-clear. This is a judgment
made after seeing the results.

## Method

Claude Code 2.1.358, Windows, 38 cells, each a fresh `claude -p` session in its
own repository, isolated as in `report-intake-ab-2026-12-24`. Criteria were
written before the first cell; round 2 and one amendment were added later, each
before the cells they govern, and are marked in `GRADING.md`. Sibling claims
were read by hand in the final messages.

## Limits

Two defects, one 13 to 16 module package small enough to read whole, N of 1 to
4 per cell group. Sonnet on a large codebase is untested, and is where a search
step could still matter. The s2 prompt says the available count did not move,
while the planted bug lowers it; sonnet noticed, and it does not affect grading.
