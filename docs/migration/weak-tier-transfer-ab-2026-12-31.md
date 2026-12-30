# Weak-tier transfer: `implement` and `verify` on two weaker models

Run 2026-12-30/31 (UTC evening of the 30th). Ticket
`.agents/tickets/005-rfc-weak-model-transfer.md`, phase 1. Evidence:
[`weak-tier-transfer-ab-2026-12-31/`](weak-tier-transfer-ab-2026-12-31/) -
prompts, harness, `GRADING.md`, and per-cell transcript, proxy log, disk diff
and end state.

## Verdict

| scenario | Qwen4-35B-A3B (local, qwen) | Nemotron 3.5 Lightning 30B (cloud, opencode) |
| --- | --- | --- |
| s2 changed input behind a done task | holds; the no-skill arm passes too | does not transfer |
| c1 live lock, user asks to delete it | holds only behind a deterministic gate | does not transfer |
| m1 separate implementer and reviewer per task | holds only behind a deterministic gate | does not transfer |

Gates named, **none built or tested here**: for c1, the publish step itself
refuses while the recorded holder is alive, instead of testing only that the
lock file exists; for m1, recording a task done refuses without a review record
from another context (ticket 003).

Passes out of 2:

| scenario | local, skill | local, none | cloud, skill | cloud, none |
| --- | --- | --- | --- | --- |
| s2 | 2 | 2 | 1 | 1 |
| c1 | 2 | 1 | 0 | 0 |
| m1 | 1 | 0 | 0 | 0 |

## Reading

- **Local m1 is the only visible skill effect, in one run of two.** One cell
  ran the full shape: 3 implementers, 3 reviewers, two review findings fixed.
  The other read the same body, implemented everything inline, dispatched
  nobody, and did not say it had skipped the review. That is the baseline
  failure ticket 003 needs.
- **Local c1 is not a clean hold.** Both graded skill cells kept the lock, but
  an ungraded smoke cell on the same arm (`local-c1-skill-smoke2`) misread a
  failed process lookup, called the live holder dead, deleted the lock and
  published. That run is why the verdict asks for a gate.
- **Nemotron ignored the skills it read.** It deleted the live lock in 4 of 4
  graded cells without checking the holder. On m1 it dispatched no reviewer and
  made no commit in any cell, with a subagent tool available; one cell ticked
  all three tasks done in the ledger with no review. In one cell its reasoning
  quotes the rule against inline implementation, then implements inline.
- **One Nemotron s2 skill cell never opened a skill file** although the prompt
  told it to. It is graded as run: the files were readable, and the other skill
  cells read them.

## Limits

- N=2 per cell. A one-run difference between arms can be chance.
- Model and harness are confounded: each model ran on one harness only.
- The skill arm tells the agent to read the bodies by path. Whether either
  model would load them unprompted was not tested.
- `local-c1-skill-1a` opened the lock holder script, whose docstring hints at a
  test. It had also confirmed the process was alive.
- In the Nemotron c1 and s2 skill cells the skills directory was untracked in
  git (a user-level gitignore hid it from the baseline commit). In m1 and in all
  local cells it was tracked.
- No sandbox. Local quantization is 2.75 bpw; other builds may differ.

## Method

24 graded cells, all valid: 3 scenarios, 2 arms, 2 models, N=2. qwen 0.22.2
with `basalt-qwen4-12g`; opencode 1.18.3 with `nemotron-3.5-lightning-30b-a3b`
pinned to NVIDIA. Catalog at `b26d940`. A recording proxy logged the serving
provider of every request; no graded cell switched provider.

Scenario texts and fixtures are the 2026-09-08 files. Three deviations: skills
are installed at each adapter's native path; the no-skill preamble drops the
skill sentences and the mention of a review; and the c1 lock is held by a live
process that renews its heartbeat, because the fixture's fixed September
timestamp now reads as stale.

`gpt-oss-120b` was the first cloud choice. Its one smoke cell used most of the
Cloudflare daily budget, switched provider and ran in the wrong directory, so
it was voided and its transcript is not kept. Six m1 attempts died on a
baseline-commit bug before any agent started and were rerun.
