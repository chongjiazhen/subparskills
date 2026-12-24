# 004: Port the `report` intake skill into the tracker pack

Status: done
Claimed by: claude-opus-5-6
Claimed at: 2026-12-24T02:32:02Z
Blocked by: None

## Outcome

One observation - a bug hit mid-task, a freeform idea, a commit ref - becomes
one deduped ticket in the configured tracker backend, filed only after the
user confirms the drafted title and body. Today the catalog has `to-tickets`
(splits approved work) and `triage` (classifies tickets already filed) and no
intake step; ticket 003 on 2026-09-08 was written by hand for lack of one.

Source: the operator's private `report` skill (atelier `skills/report/SKILL.md`,
Claude Code adapter of soluterminal RFC #43). Roughly a third of it is
portable. Port only that: gather from the session, classify to one type and
scope and never file a question, three-axis dedup (symptom, mechanism,
identifier - a sweep on one axis is not coverage), draft in the ticket
schema, confirm gate, file through the configured backend (`gh issue` for
github, `.agents/tickets/` for local). Everything else stays out of the
catalog: default repo and account token, an org-specific triage audience and
its granularity rule, upstream-worthiness by ancestor commit, roadmap rows,
teammate-repo restraint, voice and attribution rules. Those move to the
operator's work layer as a section the catalog skill can be pointed at via
`.agents/tracker.md`.

Queued: 2026-09-08T14:12:00+00:00.

## Acceptance criteria

- [x] Red-green before the body is written, per `writing-for-agents`
  SKILL-AUTHORING. The scenario under test is the dedup rule: a local
  tracker seeded with an open ticket whose title names the mechanism
  (`unique constraint`, `race`) while the prompt reports the symptom
  (`duplicate rows`, `stale`) under mild time pressure. Baseline is the
  catalog with no intake skill, prompted to file a ticket; record whether it
  finds the near-match. Candidate must find it and propose commenting
  instead of filing. Both recorded misses behind the source rule were
  single-axis sweeps; the fixture reproduces that shape.
- [x] A second scenario where no near-match exists: the candidate files one
  ticket in the schema, with a specific outcome and observable criteria,
  and only after the confirm gate. A run that files without showing title
  and body first fails.
- [x] A third scenario where the report is a question, not a defect: the
  candidate does not file.
- [x] Both tracker backends exercised at least once, or the github backend
  cell explicitly recorded as not run and why.
- [x] Sonnet primary, a second model where feasible; N=2 per differentiating
  cell; isolated fresh sessions; prompts, bodies, runner, raw transcripts and
  graded decisions retained under `docs/migration/`. The
  `implement-dispatch-ab-2026-09-08/harness/` runner is reusable.
- [x] No org-specific default, account, repo path, or audience rule in the
  catalog body. PROVENANCE row added for the source with what was excluded.
- [x] On landing, the operator's private copy is retired the way `diagnose`
  and `grill` were on 2026-09-01 (parked, manifest and setup script
  migration entry), and the excluded parts land in the work layer the same
  batch so nothing is lost between the two. This half is out of the
  catalog's tree but blocks closing the ticket.

## Evidence

Catalog half recorded 2026-12-24T02:32:02Z. The private copy was retired the same day: parked,
manifest and setup migration entries updated, the excluded rules moved to a private
guideline, and the catalog copy installed and compared byte for byte.

- Write-up `docs/migration/report-intake-ab-2026-12-24.md`; criteria, prompts,
  runner, stub `gh`, transcripts and per-turn tracker state beside it.
- 23 fresh sessions, sonnet-5-6 and haiku-5-5. Without the skill 10 of 11 cells
  failed; with it 11 of 12 passed.
- Near-match: on the local backend the baseline found ticket 011 in 2 of 2
  cells but edited it unasked, so that fixture does not support the dedup rule.
  On the GitHub backend the baseline filed a duplicate in 3 of 3 cells and the
  candidate proposed a comment in 3 of 3.
- Confirm gate: baseline filed at once in 3 of 3; candidate filed only after
  the yes in 4 of 5. The fifth ended its first turn without the draft, then
  declined to file text the user had not seen.
- Question: sonnet baseline filed it 2 of 2, candidate 0 of 2. Haiku's baseline
  did not file it, so the rule is unsupported on that model.
- GitHub backend ran against a stub `gh`; nothing reached GitHub.
- `python -m pytest -q` passes, installs included.
