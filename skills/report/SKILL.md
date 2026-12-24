---
name: report
description: Use when one observation should reach the tracker - the user says "file a ticket", "log this", or "one for the tracker", or you hit a defect mid-task that is outside the current work.
license: MIT
compatibility: Any Agent Skills-compatible harness.
metadata: { pack: tracker, source: merge }
---

# Report

One observation becomes one new ticket, or a comment on the ticket that already
covers it. Write nothing to the tracker until the user has seen the exact text
and said yes. "File a ticket" and "keep it quick" are the request, not that yes.

## Procedure

1. Read `.agents/tracker.md` and the selected guide in
   `../tracker/backends/` before any backend operation. If configuration is
   absent, use every default in the local backend guide. Follow any filing
   rules `.agents/tracker.md` adds, such as a title form or an audience.
2. Gather the observation from the user's words, this session's failing output,
   or the commit they name. If there is no observable symptom, ask one question.
3. Pick one type (bug, feature, performance, decision) and a short scope. A
   question is none of these: answer it from the code or docs, say that nothing
   was filed, and stop.
4. Read the code behind the symptom until you can name a suspected cause. Then
   search all tickets, open and closed, once on each axis:
   - symptom: what the user saw (`blank page`, `slow`)
   - mechanism: the suspected cause (`expired token`, `missing index`)
   - identifier: a literal name from the code (function, column, error text)

   Whoever filed first may have written only the cause, so a clean symptom
   search proves nothing. The search is done when all three have run.
5. On a near-match, open it. If it plausibly covers the report, show its number
   and title, why it matches, and the comment you would add. Then stop and let
   the user choose between the comment and a separate ticket.
6. With no match, draft one ticket from `../tracker/ticket-schema.md`: status
   `needs-triage`, a title such as `bug(login): expired link shows a blank
   page`, a specific outcome, and observable acceptance criteria. Mark an
   unconfirmed cause as unconfirmed. Show the full title and body with the
   three searches you ran, then stop and wait.
7. After the yes, write exactly what was shown through the configured backend
   and return the ticket's path or URL. If the user changes the draft, show the
   new version first.
