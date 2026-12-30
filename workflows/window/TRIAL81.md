# Seed 81 · constrain when the operator can see a decision

**Keep Seed 80 negative.** Do not change its image, original tests, audit
or observations. Carry forward both recorded inputs and add a fresh draw.
Keep its two model fits, deployment and rollback gates, guest input, costs,
deadlines, action codes, timer, one-report grants and ordering rule.
No compiler, service, delivery or durable authority is needed.

## Proposed mechanism

After complete intake but before the first grant, compare the requested
order with AB using only the validated queue lengths, arrival positions
and queue deadlines. The model never supplies or validates these fields.
The time to release report i is the maximum finish position of all reports
through i, including itself. If any release has greater positive lateness,
use AB instead, without changing the installed table. Show the fallback
on the console; it is a decision for this shift, not an implicit restore
or another model call. For any input outside the promised duration bounds
retain the independent stop and incomplete record; never grant extra work
to improve a score. No protection claim outside the declared envelope.

This two-order fallback can compare to AB because the accepted tables
are binary and one change is allowed only if its per-job lateness does
not increase relative to the incumbent. In these frozen fits every V swap
is also selected by W. The local fallback must be deterministic for a
given input and common to both. Check this property rather than assuming
it for arbitrary future models.

## Predictions, not measurements

Two host computations (prefix maximum and independent FIFO simulation)
enumerated 127,360 cost/deadline/duration/interleaving cases including
multiplicities. V selects BA in 3,542 cases. The review guard would
decline 970 of those. W includes all V cases plus 5,060 more, of which
1,516 would be declined. Of the 8,602 selected by W, 4,357 would strictly
improve a review deadline without harm, 1,759 tie and 2,486 require
fallback. Some unsafe cases improve another report. Enumerate the full
domain again against the implementation, not just these totals.

On the 28-shift workload, expect V fallback at 3 and 7, W at 3, 7, 11,
15 and 25. Check the same release vectors after each rejected replacement
and exact original restoration. Predicted lateness (jobs / decisions /
proposals): AB 46 / 69 / 68, V 37 / 60 / 59, W 31 / 53 / 52. Late notice
counts 42, 38, 33. Any discrepancy is a finding, not a reason to change
the score. Do not claim a gain from a tie or from private execution alone.

## Acceptance

- Repeat every Seed 80 semantic, deadline, stop and fault check. Validate
  the logged order against actual returns and every visible prefix. Check
  that the table itself has not changed on a fallback. Exercise at least
  one genuinely interleaved mixed-benefit case outside the grouped batches.
- Compare individual losses for each of the three populations, not
  merely totals. Zero increases, strict aggregate improvement at both
  promotions, identical admissions, decisions, levels and ordered
  proposals. Independently audit all snapshots before operator actions.
- Verify the old counterexamples still fail on the old build. Freeze new
  source, scoring and generators before fresh inputs. Report observations
  and host times separately; do not infer delivery or crash safety.
