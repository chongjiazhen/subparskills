---
name: diagnose
description: Use when the user says "debug this" or "diagnose", or reports something broken, throwing, failing, flaky, or slow with an unclear cause, or a fix attempt just failed - build the evidence loop before touching code.
license: MIT
compatibility: Any Agent Skills-compatible harness.
metadata: { pack: core, source: merge }
---

# Diagnose

Build a trustworthy evidence loop before fixing anything. The top-level procedure stays short; branch to the pointed references when the loop itself or the reproduction mode is the hard part.

Use [FEEDBACK-LOOPS.md](FEEDBACK-LOOPS.md) when the hard part is constructing or sharpening the repro loop. Use [INTERMITTENT-FAILURES.md](INTERMITTENT-FAILURES.md) when the bug is flaky or rate-based.

## Procedure

1. Build the smallest repeatable loop for the reported symptom. Make the signal specific enough to distinguish the real bug from nearby failures. The loop counts only once run: name the command and show output from a run you already did.
2. Run the loop until you can reproduce the exact reported behavior with enough confidence to debug against it. Shrink the repro one element at a time until everything left is load-bearing - cutting it flips the loop green.
3. Write 3-5 ranked falsifiable hypotheses. Each hypothesis must predict an observable change in the loop. Before ranking, diff against a working example or reference implementation where one exists - read it in full and list every difference, however small.
4. Probe one prediction at a time with debugger-first or targeted tagged instrumentation. An error surfacing deep in a call chain: trace backward to the originating call before fixing at the surfacing point. For performance work, measure baseline before changing code.
5. Turn the real repro into a regression test at the correct seam. Watch it fail, apply the smallest fix, then re-run the regression and the original loop.
6. Look for the confirmed cause in the rest of the codebase. First list the different ways code can express it - the line you fixed is one - then search for each. The report lists each other live instance by file and function, or says what was searched and that none was found. Fix those instances only when the request covers them.
7. Remove temporary probes, state the confirmed hypothesis, and record missing seam or architecture findings separately. Close by asking what would have prevented this bug; record the recommendation now, while the information is fresh. When the answer is an invariant the class of bug violates, write it into the project's invariant record (a glossary, a spec, a decision record) before reporting; an invariant that lives only in the report is not recorded.

Stop if no trustworthy loop. State attempts and request reproduction artifact or access.

## Rules

- Redact secrets in any shown command or output (`<REDACTED>`); build loops against env vars, not inline credentials.
- Catch yourself proposing a fix before the loop reproduces the bug: stop, return to step 1. "It's probably X, let me fix that" is the process breaking, not a shortcut through it.
- 3+ fixes failed at the same seam: stop - that is an architecture problem, not another hypothesis. Say so before attempting a fourth.
