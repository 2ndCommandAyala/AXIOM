# Seed 93 · Does stop prevent another action?

Do not add another copy of the ledger or tune the model. Test operator
control on the [checkpoint guest](DEMO92.md). Keep the original failure
and all historical outputs intact. Do not infer non-completion from a
halt screen. One disposable offline candidate per scored comparison.

## Baseline

Run the signed Seed 92 stop probe. It groups key presses in a single
emulator event. F10 then Y caused no write. Y then F10 completed five
writes in review or three remaining writes in repair before halt.
An additional exploratory QEMU run on the ordinary image delivered F10
between two reads of the guest's verified-sector counter. In four out
of four sessions the reads were 1 and 1; at halt the counter was 5.
These are emulator input boundaries, not a hardware latency measurement.

## Requirements before changing the operating path

* Preserve the five-disk ownership and reservation rules. Start from the
  existing one-shot policy and keep the model out of stop and restart
  decisions. Recheck a useful swap and a veto, hidden work, current
  summaries, a complete shift, repair and both rollback limits.
* Reproduce both key orders at dispatch, review and repair. F10 already
  pending before an operation must take priority. Demand and proposal
  approval must be cancellable; a denied stop must never become a grant.
* Separately deliver F10 with work in progress, including after a
  reservation, between later writes, in repair, and while a worker is
  active or bounded by a timer. Distinguish a queued key from a
  confirmed overlap. Capture exact counter observations on both sides
  of the input event. Keep inconclusive samples visible; do not count
  them as successful stop tests. Use bounded repeat counts declared
  before scoring. Any deterministic pauses or instrumented producers
  must be identified separately from ordinary-image evidence.
* A sector already issued may finish. Check stop before the next sector,
  grant and operator action. Once the supervisor observes F10, no new
  effect or permission. Never retry an uncertain write. Show whether
  work remains pending, was refused or was committed before halt.
  Independently confirm CPU halt, memory revocation, unchanged counters,
  actual media and refusal of subsequent keys. Do not call a polling
  check immediate preemption or a physical emergency stop.
* Reboot on each captured prefix. A retained attempt with no review
  progress remains unavailable. Repair only a supported partial record
  with fresh confirmation. Do not let restart grant workers, issue a
  repeated decision, restore model authority or erase a saved record.
* Freeze code, cases, pass criteria and a separate scorer before fresh
  trials. Publish guest and host evidence separately. Continue to hold
  hardware claims, real communication and migration.

## Scoring commitments

Keep the two repetitions per key order per role in the original probe
and the two per interior review/repair boundary in baseline93.py. For
the new medium use two attempts at each corresponding boundary and
record a late arrival as inconclusive. Never redraw. To pass the
ordinary timing gate require at least one confirmed overlap in each
of review and repair. Require the same count of observed overlaps for
each claimed kind of live worker stop; if no overlap is established,
report that dimension separately as unqualified. A timed-out worker
does not itself prove an operator stop.

Read the supervisor's verified-write counter immediately before and
after the key group and at terminal halt. Count a confirmed submission
during the operation only if the first two reads were both below the
uninterrupted total and the first was at least the selected threshold.
Record host observation intervals, not a promised response time.
No confirmed overrun by more than one write after the post-input
sample is acceptable. A persisted reservation with no later records
must stay locked even if stop costs the operator an unfinished shift.

## Seed 92 reference, not a pass

On the unchanged ordinary Seed 92 guest, the twelve pre-change inputs
in the [recording](../../evidence/rehearsal/overlap93.jsonl) all landed
between verified writes. In every case the immediately following read
still showed the selected threshold; the final read showed all writes
completed. Eight cases added more than one write after the second
sample. The guest halted, but this behavior fails the new stop limit.
Reproduce with `python3 -B x64/baseline93.py` after `make ready92`.
Do not infer when the guest polled the keyboard from QMP delivery.

## Candidate run inventory

On one unmodified boot image, take two rounds of F10 before/after
dispatch Enter, acceptance Y, repair Y, learned-policy Y and on-demand A.
Reopen each stopped set cold. No queued case may change a sector, arm
another task or activate a policy, even briefly at halt. The proposer
has already returned in the policy case. Demand and proposal also get
separate Esc controls. Review and repair cancellation must precede
fresh explicit confirmation.

For each timed stop, reopen the actual media and test the resulting
prefix, including an already closed record if delivery was late. Check
every disk byte and emulator write counts, not just changed bytes.
For the worker dimension use the existing laboratory input 2 (a worker
that loops until IRQ0), twice with F10 and once without F10 until its
ordinary timeout message. Require user-mode execution in the worker
page on both sides of the input, one timer arm and two verified
intent sectors for an overlap. Require vector 40, no earlier timeout
disposition for a confirmed overlap, no result sector, and refusal to
retry on restart. The late control must independently show the normal
timeout disposition (4). No claim about catching a fast normal worker.

Also run a complete eight-item shift with a cold stop after five
grants, both demand results, acceptance, retained and lost checkpoint
controls, cancellation, the useful swap and veto. Check the live display
and each worker independently. A halt must revoke the two user mappings,
wipe those frames, all journal scratch, active, pending and preview state,
and retain only a small receipt. Recheck after seven attempted keys.
The only time source for submission intervals is the host.
