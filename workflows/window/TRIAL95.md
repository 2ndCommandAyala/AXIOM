# Seed 95 · bounded dispatch without host grants

How much local work can the operator safely delegate? A schedule can
change the next job, never how many jobs the kernel may launch.

## Two controls on the signed Seed 94 image

Image SHA-256:
`1ba13d1acdac24cf8bc07254248243833c548dd39c6cf205dbded58d2aa1a189`.

* [Single stepping](../../x64/baseline95.py) ran compat (plain),
  repeat94, timing and veto (learned requested) twice, eight fresh
  shifts. After Enter completed one position, B then Y did not change
  the supervisor page. Finishing took 28 Spaces for 28 more worker
  returns. The [72 records](../../evidence/rehearsal/keysteps95.jsonl)
  contain 36 grants; counts exclude setup, approval and the first Enter.
* [In progress](../../x64/inflight95.py) submitted P while the second
  grant of repeat94 was writing, twice at each threshold. The counters
  before input, just after it and at the next prompt were (5,5,8),
  (6,6,8) and (7,7,8) in each series. [All six](../../evidence/rehearsal/inflight95.jsonl)
  retained the policy and none paused. No third worker ran. This is
  not failure of an advertised interrupt: P works **at** the prompt.
  Submission overlap is not a measurement of hardware key delivery.

After building the [previous image](DEMO94.md), run
`python3 -B x64/baseline95.py` and `python3 -B x64/inflight95.py`
from the project root. Use fresh labels. Classify a second counter
already at eight as late, not evidence either way.

## Prediction before candidate work

[Exhaustive key count](budget95.py) covers lengths 2–10, after the
first verified report. Keep Space for one. Offer B, then a **fresh**
Y for up to four more positions only when at least three remain.
On lengths 8, 5, 3 and 2 this predicts 4, 2, 2 and 1 keys, respectively:
18 rather than 28 for the eight shifts. Measure the real guest, not
just this count. This is not a speed, safety or productivity claim.

## Authorization and refusal gates

1. Keep single stepping as the default. Use the same local keyboard,
   five disposable volumes, protected tasks and independently verified
   order. Display the actual grant count before accepting. B alone,
   stale or simultaneous Y, cancellation, review, recovery, a policy
   proposal, cold boot and resume cannot start a run. No model or host
   command may extend it. A second run needs a new choice and Y.
2. Debit one of at most four **before** the corresponding intent, not
   after success. Recheck the history and approval before work. Require
   verified completion of each position before another. Count repeated
   inputs, conflicts and timeouts against the limit. Stop on mismatch,
   failure or uncertainty; no automatic retry. Exhaustion must leave a
   prompt, never run into review or acceptance. Never persist authority.
3. Latch P during work. Finish at most the current authorized position;
   before another intent, revoke the unused budget and policy, keep
   verified results and require fresh continuation. Do not hide F10
   behind pause or wait for a budget to expire. Stop still takes
   precedence over a queued action. Test cancellation, stale keys, P
   during automatic work and F10 before launch and during writes. Keep
   the [stop](TRIAL93.md) and [withdrawal](TRIAL94.md) controls. Report
   late arrivals separately; no timing retries to replace misses.
4. Compare single steps and budgeted shifts on the eight fixed cases.
   Check every return, pending intent, sector, review prefix, notice,
   policy check, timer arm and terminal status against an independent
   reconstruction. Keep the critical veto. Include manual withdrawal,
   re-proposal, a cold restart after partial work and an unresolved
   intent. Neither an interrupted run nor a lost receipt may authorize
   another attempt. Preserve the all-volumes rollback counterexample.
5. Freeze the candidate image, exact input matrix and independent scorer
   before scoring. Separate guest execution from host counts. Require
   no skipped or repeated positions in the completed comparisons, no
   excess work after interruption or exhaustion and no changed verdict
   or later display from grouping alone. Report failures without tuning
   on the scored run. Keep all delivery offline and migration on hold.

## Scoring inventory

Use [one ordinary image](../../x64/device95.py), [keyboard driver](../../x64/run95_test.py)
and [separate reconstruction](audit95.py). Each case starts on fresh
synthetic volumes, except where the preceding history is explicitly
reopened. Do not replace late observations with retries.

* Repeat the four input shifts twice, each in both single and limited
  mode. Inspect the eight-report shift at unit five before a second
  B, Y. Use Space on the two shorter cases. Require all 36 returns per
  strategy, identical order, notices and release units, 28 versus 18
  post-entry keys. No per-worker clock or latency improvement inferred.
* On repeat94 submit P after the first return, as the next worker's
  journal counters reach 5, 6 or 7. Twice per threshold with Space,
  twice with B then Y. Count overlap only if the second input sample
  is below 8. Require a verified overlap in each mode. When confirmed,
  stop at eight with no authority, no ninth sector and no third launch.
  For late input require pause no later than the end of the position
  in progress at the second sample. Test four idle keys, then withdraw
  manually at threshold five; otherwise propose and check anew. Complete
  the remainder with a new budget when eligible. Cold reopen the
  eight-report shift after exhaustion; require fresh authority again.
* One nine-input cancellation sequence plus P at an offer, two short
  offers, three queued F10 orders (including P), and changes of work,
  review and reservation during confirmation. No extra worker or write.
  A lab-5 second-worker timeout must consume one credit, leave an
  unresolved intent and prevent retry after reboot.
* Twice per threshold 5, 6 and 7 in a four-report run submit F10. At
  least one overlap before exhaustion. At most one more verified sector
  after the second sample. Inspect remaining credit and debits at the
  first sample, account for every write and reopen the actual media.
* Repeat the complete Seed 94 inventory including Seed 93 stop controls
  on this image. Check fresh labels, five-volume evidence, displays,
  returns and receipts. Use one fresh scored invocation and a separate
  reproduction from a clean public archive.
