# Ticket schema

Every tracker ticket has a title and these metadata fields immediately after its
heading. For the local backend, store it at `.agents/tickets/NNN-slug.md`.

```markdown
# 014: Outcome title

Status: ready-for-agent
Claimed by: —
Claimed at: —
Blocked by: None

## Outcome

End-to-end behavior visible to user or verifier.

## Acceptance criteria

- [ ] Observable criterion

## Evidence
```

`Status` is the current triage or execution state. `Claimed by` and `Claimed
at` are either both populated or both unclaimed markers (`—`, `-`, or empty).
`Claimed at` uses an ISO-8601 UTC timestamp ending in `Z`. `Blocked by` is
`None` when there are no dependencies, otherwise a comma-separated list of
ticket numbers. `Outcome` states the delivered behavior, acceptance criteria
make it observable, and evidence records how completion was verified. Write
outcomes and criteria against interfaces and behavior, never file paths or line
numbers - those go stale before the ticket is claimed. Say what, not how, and
list what is out of scope when gold-plating is a risk. A ticket
with `Status: done` is invalid when the `## Evidence` section is absent, empty,
or contains only whitespace. Leave the section empty in a new ticket, with no
placeholder text. Before `Status: done`, fill it with the command, observed
result, and changed behavior.
