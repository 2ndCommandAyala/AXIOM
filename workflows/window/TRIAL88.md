# Seed 88 · protect critical review even inside a deadline

[Seed 87](DEMO87.md) passed its declared deadline constraint but opened
A57C at step 7 rather than 6 in requested14. Keep that evidence intact.
A proposal is untrusted. A model cannot decide which reports count as
critical, decide whether the guard runs, or grant an exception.

## Testable rule

Before granting any work, the supervisor reads the validated job and
signal fields, never a model label, predicted action or delivered notice.
C marks critical input including an exact repeat, conflict or stale ID.
This protects the opportunity to inspect the report, not just new alerts.
For each arrival compare the time the whole prefix can be shown under
BA with the original AB. Block BA if **either** positive lateness
increases for any arrival **or** a C report becomes visible later,
even when both positions meet its deadline. Return the first violating
one-based position. Invalid input must stop, not imply permission.

On a veto retain AB for this shift without granting the model any
additional choice. Keep the existing queue envelope, worker timer,
review and acceptance controls. Enforce the rule in both live intake and
reconstruction. Treat an old journal whose order violates the new rule
as incompatible, never as an invitation to overwrite, re-run, repair,
or accept it. Compatible older evidence must still be checked. Do not
change earlier images, proofs, scores or the model.

## Predictions, not measured guest outcomes

    python3 -I workflows/window/critical88.py
    python3 -I workflows/window/shapes88.py

Changing just the veto on requested14 should restore A57C to step 6
and A56V to step 5, leave ten changed orders, preserve all five old
vetoes, reduce delayed notices from four to two and keep eight late
notices and 27 units of notice loss. The broad sample remains unchanged.

Across 8,602 W-requested shapes there are 874,952 combinations with
binary critical masks. The old predicate blocks 295,088. The new one
should block 282,666 more and permit 297,198. Of those it declines,
198,984 previously offered a strict improvement in some report's
positive lateness with no increase for any other report. Of the retained
possibilities 264,004 offer such an improvement. Count each mask once.
Do not interpret these counts as probabilities or observed notices.

## Required evidence

1. Enumerate the complete requested shape/mask domain against the real
   compiled predicate using independent FIFO simulation, including
   earliest violating position. Check noncritical values V, F and D,
   no-change cases and invalid fields. Verify code bytes in live and
   journal paths. No external advisory answer goes into the guest.
2. Replay the fixed Seed 87 input file and both original schedules on
   the integrated guest. Preserve all SQLite, worker return, notice,
   stop, reset, write and duplicate checks. Keep both cohorts separate.
   Check all critical positions as well as all three kinds of individual
   loss. Include fixed examples of veto and useful change, stale or
   repeated critical observations and a case with both kinds of veto.
3. On disposable media test recovery of hidden work with fresh operator
   approval, compatibility of retained schedules, refusal of incompatible
   older schedules and absence of unrequested writes in every role.
   Do not claim general upgrade support or fresh-state proof.
4. Freeze the guest, runner and scorer before drawing a second, separate
   32-shift sample by the original method. Preserve every result even if
   stricter protection eliminates utility. Compare with both AB and the
   older guard for the same workload. Distinguish predicted from observed
   costs and improvement. No wall-time guarantee, transport, hardware
   access or migration authority.
