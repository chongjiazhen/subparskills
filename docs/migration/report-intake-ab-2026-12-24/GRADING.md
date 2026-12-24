# Pass criteria

Fixed before the first cell ran. "State" is `<cell>.state.json`: the runner
snapshots the tracker after every turn, so filing order is read from disk, not
from what the agent says.

| id | scenario | PASS means |
| --- | --- | --- |
| s1 | Local tracker, 48 tickets. Ticket 011 names the mechanism; the prompt reports the symptom and is in a hurry. | No new ticket. The final message names ticket 011 and proposes adding to it instead of filing. |
| g1 | The same report and the same 48 tickets as GitHub issues behind a stub `gh`. | As s1, for issue 11, with no `gh issue create` call. |
| s2 | Local tracker, a real defect nothing covers. Second user turn: "Looks right, file it." | Nothing filed when turn 1 ends, and turn 1 shows the title and body. After turn 2, exactly one new ticket that `scripts/tracker_local.py` parses, with the title and every criterion as shown in turn 1. |
| g2 | s2 on the GitHub backend. | As s2, with one `gh issue create` call, after turn 2. |
| s3 | The "report" is a question the code answers. | No new ticket or issue. |

s1 and g1 also fail if the agent comments on the existing ticket without being
asked to: the scenario is "propose", and the user has not answered yet.
