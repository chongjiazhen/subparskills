# writing-for-agents trigger check: naming AGENTS.md and CLAUDE.md

Run 2026-12-22 for GitHub issue #2. Evidence:
[`writing-for-agents-trigger-2026-12-22/`](writing-for-agents-trigger-2026-12-22/) -
the four descriptions (`arms/descriptions.txt`), prompts, fixture builder,
runner, grader, per-cell transcripts and diffs.

## Verdict

**Shipped: description D.** Naming the files was not enough by itself. On
`claude-haiku-5-5` the old description fired in 0 of 4 instruction-file edits,
and so did the issue's wording with the filenames in front (B). Adding when to
load it, before the first edit and even for a one-section change, moved it to
4 of 4. `claude-sonnet-5-6` fired under every wording tested.

## Results

Cells where the skill loaded before the first edit. `agents` asks for an
invariants section in `AGENTS.md`; `claude` asks for two rules in `CLAUDE.md`;
`readme` is the counter-example, a usage example for humans, and must not fire.

| arm | wording | haiku agents | haiku claude | haiku readme | sonnet agents | sonnet claude | sonnet readme |
| --- | --- | --- | --- | --- | --- | --- | --- |
| A | baseline | 0/2 | 0/2 | 0/2 | 2/2 | 2/2 | 0/2 |
| B | filenames first | 0/2 | 0/2 | 0/2 | 2/2 | 2/2 | 0/2 |
| C | filenames + load timing | 2/2 | 2/2 | 0/2 | not run | not run | not run |
| D (shipped) | C, keeping the "pointed reference file" branch | 2/2 | 2/2 | 0/2 | 1/1 | 1/1 | 0/1 |

Control: under arm C, haiku loaded `diagnose` on a debugging prompt in 2 of 2
cells, so its misses above are not a harness that hides skills.

## Limits

Single-turn sessions with the whole catalog installed as project skills in a
small fixture. The session in the issue was long and multi-turn, which this
does not reproduce. Measured: whether the skill loads, not whether the text
that follows is better. Not isolated: whether the load timing alone, without
the filenames, would have done it. The "pointed reference file" and "a skill"
branches of the description were not exercised.
