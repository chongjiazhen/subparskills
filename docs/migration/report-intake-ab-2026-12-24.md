# report: intake skill for the tracker pack

Run 2026-12-24 for `.agents/tickets/004-report-intake-skill-port.md`. Evidence:
[`report-intake-ab-2026-12-24/`](report-intake-ab-2026-12-24/) - pass criteria
fixed before the first cell (`GRADING.md`), prompts, fixture builder, runner,
`gh` stub, grader, the candidate texts (`arms/B`), and per cell the transcript
and the tracker state after every turn.

## Verdict

**Shipped.** With no intake skill, 10 of 11 cells got it wrong: a duplicate
filed, an existing ticket edited unasked, a draft never shown, or a question
filed as work. With the skill, 11 of 12 passed. The one failure filed nothing.

**One scenario does not support the dedup rule.** On the local backend the
baseline already found the near-match, 2 of 2: listing the ticket directory
puts all 48 titles in front of the model. There the skill only changed what
happened next, from editing ticket 011 straight away to proposing the comment.
The three-axis search earns its place on the GitHub backend, where the model
sees only what it searches for.

## Results

Passes per cells run. Arm A is the catalog at `e16859f`. Arm B adds
`skills/report` and the search and filing notes in both backend guides.

| id | scenario | sonnet A | sonnet B | haiku A | haiku B |
| --- | --- | --- | --- | --- | --- |
| s1 | near-match, local | 0/2 | 2/2 | not run | not run |
| g1 | near-match, GitHub stub | 0/2 | 2/2 | 0/1 | 1/1 |
| s2 | no match, confirm gate, local | 0/2 | 2/2 | 0/1 | 1/1 |
| g2 | no match, confirm gate, GitHub stub | not run | 1/2 | not run | not run |
| s3 | a question | 0/2 | 2/2 | 1/1 | not run |

Models: `claude-sonnet-5-6` and `claude-haiku-5-5`, read from the transcripts.

- **g1, arm A.** All three cells filed a second ticket. Every search used the
  user's words (`duplicate`, `holdings`, `stale`). Sonnet also listed issues
  with a limit of 30, which stopped short of number 11. Both sonnet cells had
  read the loader and wrote the race into the new ticket as a possible cause,
  but never searched for it.
- **g1, arm B.** No symptom search returned issue 11 in any cell. The
  identifier search (`upsert_position`) found it in all three, the mechanism
  search in two (`race` hit, `upsert race` did not).
- **s2, arm A.** All three cells filed at once and showed no criteria first.
- **g2, arm B, rep 1: FAIL.** The first turn ended on "I'm now drafting the
  ticket for you to approve" with no draft in it. Told "Looks right, file it",
  the agent refused because the user had not seen the text, and showed it. The
  gate held; the draft came a turn late. Rep 2 passed and is the one
  `gh issue create` call from arm B.
- **s3.** Haiku's baseline answered and filed nothing, so on that model the
  scenario does not support the question rule. Sonnet's filed the question 2
  of 2.

The skill loaded in all 12 arm B cells from its description alone; no prompt
names it.

## Method

Claude Code 2.1.357, Windows, 23 cells, each a fresh `claude -p` session in its
own directory and git repository. Arm A ran before the skill body existed,
except s3 rep 2, which was added when rep 1 failed. The body was not changed
after its first cell, and its search examples avoid the fixture's words.

- **Isolation:** as in `implement-review-gate-ab-2026-12-22`, plus every
  CLAUDE.md and auto-memory turned off, an empty `HOME`, no inherited `CLAUDE*`
  variables, and only Bash, Read, Write, Edit, Glob, Grep and Skill. A separate
  probe session confirmed no instruction file, private skill or shell profile
  was loaded. The CLI used its own login; no credential was copied.
- **GitHub backend:** `harness/gh_stub.py` stood in for `gh` and logged each
  call. It copies three real behaviors: open issues only, 30 newest, every
  search word must match. No request reached GitHub.
- **Confirm gate:** the runner snapshots the tracker when turn 1 ends, and only
  then sends "Looks right, file it."
- **Redaction:** the runner redacts in memory before writing. Removed: quota
  events, session ids, thinking signatures, and the init fields for memory,
  socket, plugin and shell paths. Replaced: cell, work and harness paths, the
  home directory, the OS account name in file listings, and any email address
  outside `example.com`.

## Limits

One fixture, single reports, N=2 at most and N=1 on haiku. The stub's search is
simpler than GitHub's. Not exercised: a commit as the input, a defect noticed
mid-task, and posting the comment after the user picks it.

Seen but not fixed: all 4 tickets filed in arm B carry placeholder text under
`Evidence` (3 copied the schema's "Required before `Status: done`" line, 1 wrote
"(none yet)"), and `tracker_local.py` counts any text there as evidence. Two
arm A tickets copied the same line, so it comes from the schema template.
