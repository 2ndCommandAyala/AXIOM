# Seed 94 · withdraw a learned order without losing the shift

A halt ends a session. An idle prompt is not a pause. On the unchanged
[Seed 93 image](DEMO93.md), we entered B00C B01V A09F with header 1251
and the approved learned policy. After B00C, pressing P, Esc or F4,
then Space, still ran B01V. Each control was tested twice. Each left
mode 5 active, the policy enabled and the sector count at four until
the next Space. These six negative controls demonstrate an absent
mid-shift function, not a claim that an advertised pause failed.
[Recording](../../evidence/rehearsal/pause94-baseline.jsonl) ·
[Reproducer](../../x64/baseline94.py)

## Host-only feasibility, before implementation

[Enumeration](remainder94.py) assumes FIFO order within each job, a
completed BA prefix and an operator-directed AB remainder. Ignore
model selection for this bound. On 912 job strings with one to five
reports per job, 6,716 interior cuts and 58,388 report positions,
no manual review position exceeded the later of the two uninterrupted
positions. If BA passed the original per-position deadline and critical
checks against AB, the manual continuation therefore also passes **against
AB**, not necessarily against BA. This result counts review units, not
elapsed time, and does not qualify wall-clock performance.

Of those cuts 2,902 changed the remaining order; 1,775 made at least
one review later than uninterrupted BA. For BBA stopped after the
first B, the visible units are [2,3,3] in AB, [1,2,3] in BA and [1,3,3]
after withdrawal. Do not hide this cost or suppress the operator's right
to withdraw. The guest still has to demonstrate the actual order.

## Acceptance criteria

* Use one ordinary protected image and the same four journal devices
  plus the existing reservation. No new ledger, transport or tuning.
  Preserve stop before writes, launch and approval. Never let a model
  pause, resume or restore itself. Keyboard inputs only.
* At a verified boundary explicitly pause. Wipe proposal, policy,
  preview and user access. Show the retained work and a pause-specific
  prompt. No sector, timer arm, model call or worker while waiting.
  Test Space, Y, Enter, repeated pause, inappropriate role keys and
  cancellation. Pending or stale Y cannot authorize continuation.
* Require fresh explicit review before continuing. Revalidate the
  retained history and checkpoint; refuse disagreement or uncertainty
  without writing. A learned continuation must be re-proposed and
  independently checked, never restored from disk. Provide operator
  AB withdrawal without a model. Warn that review may be later.
  Confirming either choice is not a grant. Each Space runs at most
  one remaining worker. Another pause must remain possible.
* Compare uninterrupted AB and BA with pause and revalidation, manual
  withdrawal, and a cold restart from the same progress. Include
  BBA after the first B, the critical veto, a repeated report and a
  conflicting observation. Require the exact visible prefix, original
  per-job actions, zero skipped or repeated worker positions, all
  previous sectors unchanged and an exact record of any manual boundary.
  Do not reinterpret a pending choice as a durable withdrawal.
* Carry one withdrawn shift through summaries, local review and cold
  refusal of a second acceptance. Exercise F10 during pause and confirmation,
  recheck the Seed 93 input and timer limits on this image, and retain
  the all-volume rollback counterexample. Freeze the candidate, exact
  matrix and independent scorer before fresh samples. Report emulation
  separately from the host enumeration. Migration remains on hold.

## Frozen scoring inventory

The [inputs](cases94.py) and [independent trace](audit94.py) fix eleven
shifts. For the first nine, B00C B01V A09F with costs and deadlines
1251: AB, BA, paused AB, re-proposed BA, manual continuation, two
cold continuations, reboot after approval but before a new intent,
and two pauses. Finally test the critical veto A09C B00C (1141)
and a repeat plus conflict B00C B00C B00F A09F A10V (2371) with
two manual pauses and another after the switch is on disk. Follow the
first manual continuation through demand summaries and receipt.
Use fresh synthetic labels. No tuning or retries on timing misses.

Check the retained prefix, all grants and notices, positions, policy
checks and timer arms. In six pause challenges test nine unauthorized
or redundant inputs, simultaneous F4+Y, cancellation and Y+F4. Require
no grant or write until a separate Space. Four additional F10 controls
cover the paused screen, proposal, manual and learned continuation.
Five changes to temporary media must fail closed: work, review or
checkpoint during manual confirmation, checkpoint before re-proposal,
and checkpoint after approval but before execution. No additional task
or write after a detected disagreement.

Repeat the [Seed 93 stop inventory](TRIAL93.md) and timing rules on
the new medium: 20 queued requests and cold reopens, 12 timed submissions
with cold recovery for every captured prefix, two live spin inputs and
one ordinary timeout control. Count a late arrival separately, never
as a confirmed stop. Check every booted span and all terminal receipts.
Use a clean public replay to confirm the same gates. The candidate
uses the earlier journal bytes unchanged; the altered supervisor
does not change the meaning of prior disks.
