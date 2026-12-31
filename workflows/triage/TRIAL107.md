# Seed 107 · stop during an incident save

[Task stops](DEMO106.md) do not cover the disk driver. One admitted
event uses four sector writes: primary payload, keeper payload,
primary seal and keeper seal. A pending local proposal is not a
receipt or a delivery. Keep mailbox work separate.

## Baseline before changing the reader or writer

Use the signed ordinary Seed 106 image, original policy, the first
synthetic event (B00 critical), empty incident pair and mailbox. No
NIC, hardware, real messages or physical disks. Two attempts at each
target 1, 2 and 3. Read QEMU block statistics until at least that many
incident sector writes have completed. Send F10 and immediately read
again. Record both per-drive counts, final halted counts, number of
additional writes after the second sample, image hash, keyboard trace,
and full final hashes. No redraw or slowing of the guest. A block
counter is not proof that the guest has verified the write.

Count a confirmed in-save submission only when both samples are at
or above the target and below four. Retain late and inconclusive
results. Check halt, later keys, no transmissions or unrelated writes,
actual media against the independent journal model and no mutation on
cold reinspection of the very same files. Distinguish the last seal
from a pending event. No claim of physical stop latency.

## Candidate gate

* Preserve task-stop precedence, task and media checks, independent
  refusal and prior images. Review the small remaining supervisor
  space before adding work. Poll at safe boundaries before issuing
  the next write, not between ATA data words. Finish verification of
  an already issued write or stop as unresolved. Never retry it.
* No more than one additional sector after the post-input sample
  during confirmed overlap. No new write once the supervisor observes
  stop. Do not call this an interrupt bound. Report per-position
  overlaps separately; require at least one confirmed overlap per
  claimed position. Keep deterministic probes distinct.
* Require a deliberate decision for every partial prefix. Show the
  exact event and write phase on boot; cancel and stop without writing.
  Only a new review may complete missing sectors. A fourth sealed
  sector is complete even if the operator never saw success. Refuse
  gaps, inconsistent copies and changed input. Test interrupted repair.
* Retain original and checked operation, manual withdrawal, independent
  rescue, two end-to-end shifts, lost reply and joint rewind limit.
  Freeze the build, expected observations and scorer before testing.
  No automatic retry, wire-stop guarantee, identity or migration claim.

## Baseline result · signed Seed 106, ordinary clock

Image f7ceeffffb6becd6bf25a8a9a13dbe233e56b9be2b11266b07f2058d63bf9f77.
Six-record trace 3cea75e6b870a2d6788136955faed2cceb4c9a256fee8fec9a256f99677d32f2.
Both samples showed exactly the target in every attempt. All six
halted with both seals present; 3, 3, 2, 2, 1 and 1 more sectors
completed after the second read. Four exceed the candidate limit.
The six cold inspections of those files were unchanged. No unrelated
writes or serial transmissions. These are QEMU write completions,
not command issue times or proof of when the supervisor saw F10.

## Development probe, not a qualified image

The private feasibility build adds one pending-input check just
before setting up the next ATA sector write, after the media, blank
and ready checks. It does not poll mid-transfer. It still carries
the 106 screen label; identify it by its image:
14632e32d925f62a85bb0668249facd74af35ba3d9866053b2c9f279b3526109.
The supervisor still fits 16,320 bytes. Six-record trace:
17dc5d6bb53ef4d6e4c4a4ce09cb19a63d4299914fd2fabc25fad845462a6960.

All six attempts showed the target at both reads and halt. No further
sectors after the second reading. The three partial histories each
appeared twice. For each: stop, inspect, cancel a review, explicitly
approve a new review, then inspect a single complete event. Five
boots used the same files, with no authority carried over. Six
cancellations wrote nothing. Fresh approval wrote only the 12 missing
sectors. A separate evidence pass compared all 42 boots and 156
observations across baseline and probe against the journal model,
including exact approval keys, both drive hashes and no transmissions.

### Next probe, frozen before execution

One five-boot sequence on the same prototype with a new shift label.
Enter the same event and send F10 upon the first observed write.
Cold boot and deliberately approve the displayed pending input on
each subsequent attempt. Send F10 on the first observed **additional**
sector each time: keeper payload, primary seal and keeper seal.
Require a new F8/Y and F7/Y for each repair. Record before/after
per-drive counts, halt, later keys, boot files, traffic and every
review. Require uninterrupted growth from 0 to 1, 2, 3 and 4 or
report an inconclusive/missed position without rewinding. Do not
class the fourth stop as in-flight. Cold inspect the completed
event, attempt F7, then stop with no writes. Exactly one local
proposal, no receipt, no duplicate. No new attempt to replace a miss.

A stopped screen must not imply that a transaction was cancelled.
The release candidate must direct the operator to recheck media
before retrying. Preserve the observed stop reason, timer precedence
and storage refusal. Keep these preliminary measurements separate
from a future pinned candidate and independent signed archive trial.

### Probe result and candidate first check

Trace 51d1aa25ec3a6ff10a7391f57c3bb3e4dfaf57de5d475869ca4ffcfc22ac1322
matched all five boots and 28 observations. Each of the first four
boots added one sector, three under fresh repair decisions. At the
fourth halt the event was complete. The fifth boot displayed one
local proposal and no pending event, wrote nothing, sent nothing.
A queued stop and a prompt stop displayed the same reason.

For the new candidate check this sequence separately, using
save107.img with the new warning. Require the old task bytes and
every byte outside the two supervisor slots to match each corresponding
106 image. Build with make -sj1 ready107. Capture one run of
python3 -Bu x64/save107_test.py and check it with
python3 -IB workflows/triage/chain107.py followed by the trace path.
Reject an absent warning, changed reason, extra write, stale authority,
missing reinspection, wrong phase or altered journal, even if the final
count looks correct. The three pre-seal stops must be observed via
the keyboard status and scan byte. Do not infer that from the halt
text alone. Require a prompt stop after the seal. Do not treat this
focused check as the complete candidate gate.

### First candidate checkpoint · not release qualification

On the new image ddf38b2ce11309e2a18e415425e5226b1c9e23ccaab117b6490f923d5c8a5739
the [five-boot trace](../../evidence/rehearsal/chain107.jsonl)
(894b483bc558b68dd452bedd0c502b77bea8c12674bcac5f24e6ca83c9127338)
passed all 28 observations. The first three stops recorded F10 before
the next command. The fourth had no pending-byte receipt, consistent
with a prompt stop after completion. The fifth reported one proposed
notice, no pending input and no delivery. All halts warned to check
the media. Seventeen individually changed transcripts failed the
focused checker. Supervisor size is 16,352 of 16,384 bytes.

Before release, freeze the wider schedule and independent scorer.
Still required on the candidate: ordinary timed samples by position,
checked policy, input other than F10, withdrawal, media refusal and
stale reviews, deterministic interruptions, rescue, timing controls,
two complete shifts, lost reply and the joint-restore counterexample.
Require signed clean builds, fresh archive evidence, public source and
site verification. The earlier six prototype samples do not qualify
the changed image. No wire-stop, hardware or migration claim.

## Wider schedule · frozen before trial

The existing 107 operating and three task-stall images stay pinned.
Four additional images deliberately return failure after readback of
incident sector 1, 2, 3 or 4. Their supervisors fill the entire slot;
do not use those four for ordinary work. Keep the same PIT deadlines,
ordinary virtual clock and disposable, offline devices. Use one run
at a time. Require 67 cases with fresh labels and 167 guest boots:

1. Under original, then checked policy, attempt two ordinary F10s
   per target (1, 2, 3). Use the baseline sampling rule. Report misses
   separately. No more than one extra write during confirmed overlap.
   Require a matching pending byte if unfinished and a prompt stop
   after the last seal. Also queue A under original and Y under checked
   at the first sector. Both must stop as busy, not grant a review.
2. All four readback cuts under both policies must stop unresolved
   without a keyboard receipt. For each of these eight and the 14
   preceding attempts, inspect with the separate rescue medium then
   return to original operation without a rule disk. Cancel any pending
   review before deliberately approving a fresh one. Exactly four
   sectors in the end; no other writes or traffic.
3. Repeat the five-boot chain. Separately, withdraw the checked policy
   with F4 while reviewing each of three pending prefixes. Stop without
   writing and inspect again with independent rescue.
4. Refuse three missing drives, a gap, changed payload padding and
   mismatched observations. Require no actions after later keys.
   A real recipient changes the shared record before both ordinary
   choices and both confirmations. Require refusal and cold review.
5. Repeat the 28 task-stop cases, both complete shifts with loss of
   reply three and the joint-restore test from the prior schedule.
   Preserve misses, timer failures and incomplete logs. Report each
   run separately; never pool samples to qualify a missed target.

Compare writes per drive, reconstructed media, operator keys, launch
counts, causes, later-key results and independent UART traces.
No result in this trial establishes stop time on physical hardware.

### Driver preflight failure

The first scheduled run stopped in the first case, before emitting
a completed record. The driver called the older policy-rollback
helper after a whole-machine halt. That helper requires three retained
bootstrap records. Seed 106 and 107 explicitly erase those records on
halt. Keep this failed attempt separate. At the halt boundary require
all six pages zero, all three user buffers empty and no user mapping,
as in the signed task-stop trial. The rollback path still checks the
retained products during operation. Same guest images, schedule,
independent scorer, storage limits and deadlines. Use fresh files.

The next attempt reached the first ordinary pending review after
separate rescue inspection but emitted no completed case. The old
helper identified every bookless writer as the rescue kernel: it
required an absent page where the ordinary sender must retain its
pinned bootstrap payload, and its ordinary bookless counters supported
read-only use only. The dedicated repair driver checks the actual
ordinary payload, absence of both rule and private recipient disks,
per-drive write deltas at every decision and the complete media.
The separate rescue boot still requires the missing payload page
and zero writes. Neither attempt counts as passing.

The third driver emitted 67 records. The independent audit rejected
record one. The driver emitted the later state three times rather than
recording the initial halt and the later state once each. It also reused
a boot index as a drive index in a nested comprehension. A standalone
reproduction on Python 3.14.7 changed the enclosing index from 2 to 1.
Keep the rejected trace; do not edit or infer any missing observations.
Capture both states inside the key loop, keep the drive number distinct,
and require the recorded boot to own its event. All guest images and
the independent scorer remain unchanged. Start with new labels.

## Two incomplete ordinary attempts and a placement comparison

With the corrected driver, the first ordinary run checked 62 cases
(147 completed boots) before the next ordinary boot stopped at F3/Y,
before the intended test input. Phase 1, IRQ vector 40, programmed
count 59,659, no submission or disk write. No UART claim for that
boot. First two clock slots, then zeros:
00030be93000afdc30008caf2000000001040be9300006e9b00035f028000000.
The 62-record partial trace has SHA-256
94310cad3f6552d84adfe518b4506178d4d1e59b234eb7e698ee807681d2bee2.

An isolated replication checked the first 22 cases, then missed the
first target of the repair chain. One sector before F10, two by the
second read, two at halt. Neither a confirmed single-sector step
nor evidence of a write after stop detection. No rewind or replacement.
The 23-record partial trace has SHA-256
e9071dbc9961b5b492757ea98b5f4ea9de54d85e09ec6b52d4ca46215c570dc9.

Keep both attempts failed. Do not repeat this schedule unrestricted
to chase a passing result. Run a separate functional comparison:
one local suite, and if successful one clean archive suite, with
the test process limited to the two logical CPUs of physical core 0
and QEMU to the two of physical core 1. No other change: same signed
images, driver, QMP, guest PIT, scoring, ordinary time and decisions.
No exclusive CPU, system-wide scheduling change or priority elevation.
Retain all misses. A successful comparison cannot establish why the
ordinary runs failed, qualify general reliability or replace them.
