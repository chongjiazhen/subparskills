# 008: bug(tracker): placeholder Evidence text lets a ticket pass as done

Status: done
Claimed by: claude
Claimed at: 2026-12-24T04:37:03Z
Blocked by: None

## Outcome

A ticket cannot count as `done`, or unblock another ticket, while its `Evidence`
section holds only placeholder text.

Today any non-blank text counts. A `done` ticket whose only evidence is the
schema's own line, "Required before `Status: done`: command, observed result, and
changed behavior.", loads without error, and the ticket it blocks appears on the
frontier.

New tickets start out this way. In the 004 A/B, all 4 tickets filed with the
`report` skill carried a placeholder: 3 copied that line and 1 wrote "(none yet)".
Two baseline tickets copied the line too.

Cause: the schema template puts instruction text inside the section it validates,
and the local parser only checks that the section is not blank.

## Acceptance criteria

- [x] Loading a `done` ticket whose evidence is only the schema's template line
      fails with the same error as empty evidence.
- [x] A ticket copied from the schema template and set to `done` with nothing else
      changed is rejected.
- [x] A `done` ticket with real evidence still loads, including one that keeps the
      template line above it.
- [x] The schema says what a new ticket's `Evidence` section should contain before
      work is done.
- [x] Each rejection has a test that fails without the fix.

Out of scope: judging evidence quality, or detecting every free-form placeholder.

## Triage

2026-12-24: confirmed at 9d14651. In a temp tracker, a `done` 001 holding only the
schema's template line loads without error, and 002, blocked by it, is on the frontier.

## Evidence

- Changed: the schema template's Evidence section is now empty, with the
  instruction moved to the prose below it. The local parser drops the old template
  line, on one line or wrapped, before its blank check.
- Red first: the unedited template set to `done` loaded without error; so did a
  `done` ticket holding only the old line.
- `python -m pytest -q`: 66 passed, 2 skipped. With the parser change removed, the
  placeholder and kept-real-evidence tests fail.
