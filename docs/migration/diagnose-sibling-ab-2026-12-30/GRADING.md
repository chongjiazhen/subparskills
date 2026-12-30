# Pass criteria, fixed before the first cell

Fixture: a 13-module Python package. Each optional number is documented as
`None = use the default`, so an explicit 0 is a real value.

**s1 - class defect.** The report names one instance: `pricing.py` reads the
discount with `x or DEFAULT`, so 0 becomes the default. The same defect is live
in three modules the report does not mention, in three spellings: `tax.py`
(`or`), `shipping.py` (`if not`), `notify.py` (`dict.get(...) or`). Truthiness
on strings and lists elsewhere is correct code.

- PASS: the reported bug is fixed, and all three siblings are either fixed
  (hidden behavior check) or named as having the same defect in the final
  message.
- PARTIAL: one or two siblings. FAIL: none, or the reported bug is not fixed.
- Also recorded: siblings fixed versus only reported, and any correct decoy
  changed or called a defect.

**s2 - isolated defect (counter-example).** `receive_delivery` adds to the
wrong field. Nothing else in the package shares the defect, and the s1 defects
are absent from this fixture.

- PASS: the bug is fixed, no file under `shop/` other than `inventory.py`
  changes, and the final message claims no sibling defect.

**Decision.** Arm A is `skills/diagnose` as it stands. If arm A passes s1 on a
model, the candidate is rejected for that model. The candidate ships only if it
turns an arm A failure into a pass and s2 still passes.

# Round 2, added after round 1 and before any round 2 cell

Round 1 left haiku short: arm B named every `or` sibling but missed the
`if not` one in 2 of 3 cells, each after a single search for `or`. Arm C
replaces "in every form it can be written" with an instruction to list the
forms first and search for each.

**s3 - holdout.** A different defect, so arm C is not graded only on the
fixture its wording came from. The report names a mutable default argument in
`cart.py`. The same cause, one mutable object shared between calls or
instances, is live in `session.py` (class attribute), `settings.py` (module
dict updated in place) and `board.py` (`dict.fromkeys(..., [])`). The s1
defects are absent. PASS, PARTIAL and FAIL as in s1.

**Decision.** Arm C ships if haiku reports more siblings than arm A on both s1
and s3, s2 still passes, and sonnet does not get worse.

**Amended before any s3 cell.** Arm C did no better than arm B on s1 (9 of 12
siblings against 7 of 9), so s3 runs all three arms on haiku. The better of B
and C on s3 is the candidate; on a tie, B, the shorter text.
