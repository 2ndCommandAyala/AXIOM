# Seed 96 · leave a role without passing authority to the next

Can the ordinary protected guest complete a whole operating shift on
one fixed set of attachments, even if the operator leaves dispatch
while a budget is in progress? No additional ledger or host restart.

## Preflight on unchanged Seed 95

Two [ordinary shifts](../../evidence/rehearsal/baseline96.jsonl) kept
the same process, connection, image and five synthetic media throughout
each shift. A second offer for three reports was open at unit five.
F9, release, then F8 returned through the firmware. No stored credit
could resume it. After a fresh R and Y, three Spaces completed the
shift. Both demand details agreed with the independent monitor. Leaving
a pending review via the same keys did not confirm it. A fresh review
and Y changed five sectors, and another guest restart left it closed.
Each trial used five guest resets, eight workers, two detail tasks
and one local acceptance. These are exploratory controls, not part of
the Seed 95 score. They used the original policy only.

**F9 is not a stop key.** While B then Y ran four reports, the screen
still offered F9 menu. [Six submissions](../../evidence/rehearsal/menu96.jsonl)
at verified counts 5, 10 and 15, twice each, were followed by counts
5, 10 and 15 respectively, then 20 in every case. No menu opened.
The supervisor drained F9 during work. The accepted limit was respected
but the menu label was misleading. On that image use P for pause or
F10 for halt. Wait for a prompt before using F9.

After building [Seed 95](DEMO95.md), with assertions enabled:

    python3 -B x64/baseline96.py > build/baseline96.jsonl
    python3 -B x64/menu96.py > build/menu96.jsonl
    python3 -I workflows/window/check96.py build/baseline96.jsonl build/menu96.jsonl

[Ordinary probe](../../x64/baseline96.py) · [Menu probe](../../x64/menu96.py)
· [Recorded baseline check](check96.py). The menu check describes
the old behavior; never use it as the success criterion for a new
image. A development reader initially compared a new role's zero
sector delta to the machine's cumulative counters. Keep both counts.
The desktop firmware, host fixtures and timing are not physical proof.

## Required change and acceptance criteria

* Keep the same operating image throughout one scored shift. While a
  grant is active, capture F9 in the supervisor. At the next verified
  position discard all remaining credit and active or pending policy.
  Stop before the next intent. Require a fresh local decision to leave
  the role and a fresh choice at the neutral menu. An early F8 in a
  chord, stale Y or an input from a task cannot reboot or authorize
  the next role. If release state is uncertain, revoke and wait for
  a fresh decision or halt. Do not infer operator identity from a key.
* Require F10 priority over menu and pause. Preserve P and withdrawal,
  sector-bounded halt, timer enforcement and the earlier single-step
  and four-position results. A menu request cannot repair a failed
  write, turn an unresolved intent into a completion or supersede
  timeout. Preserve pending, partial and fully accepted outcomes;
  never reset in the middle of a device command.
* Repeat the six F9 cases and log counters on both sides of submission.
  A confirmed submission before the last sector of a position must
  prevent the next one. Count late submissions separately. Check idle
  menu returns, cancellation and mixed key order. Require visible status
  and a separate fresh decision, not just a lack of disk activity.
* Run original, learned, critical veto and manual withdrawal histories
  from typed input through restart, recovery, demand inspection and
  simulated review. Verify no carry-over after a pending run or review,
  no extra workers, correct released prefix, exact independent sector
  contents, stable process/connection/drive identities and no host
  reset or device switch. Confirm cleared supervisor, task and journal
  scratch memory, menu and role labels, firmware sequence, cumulative
  and per-role counters, one receipt and refusal after sealing.
* Freeze scripts, cases, image and independent scorer before scoring.
  Keep cold-stop and all-volume rollback tests separate from guest
  restarts. Work remains synthetic and offline. This does not address
  stale whole-set backups, external receipts, multiple new shifts per
  medium, hardware readiness or measured real-workload parity.

## Frozen matrix for the ordinary image

[Driver](../../x64/leave96_test.py) · [Independent reconstruction](audit96.py)
· [Dispatch boundary](../../x64/leave96.inc). Each fixed-attachment
shift starts with one grant. Keep the image, process, QMP connection
and device identities fixed through the following sequence. No host
reset, disk replacement, injected result or host-supplied role image.

1. On the eight-position original order use B, Y and then F9 at
   counts 5, 10 and 15. Repeat with Esc at the parked menu. On the
   five-position learned repeat/conflict shift test F9+F8 followed by
   a fresh proposal after restart, and P+F9 and F9+P followed by manual
   withdrawal. Cancel the last request with Esc before a new F9. Use
   threshold 5 for each. On the two-position critical veto shift use
   Space and threshold 5; Esc after the last result leaves inspection
   only. No user program or old confirmation may select a role.
2. Log the input samples and verified counter at park. Count confirmed
   overlap only if the second sample is below the next multiple of four
   after the target. Require an overlap in both the original and
   policy-requested cases. For confirmed overlap reach that boundary
   exactly and never cross it. For late input count separately and do
   not progress beyond the position in flight at the second sample.
   Do not replace a timing miss. Check nine irrelevant inputs while
   parked. Esc cannot restore credit, the model or any pending decision.
3. Change roles via the ordinary F9/release and a fresh F8/release.
   Reopen unfinished work locked. Test stale input before fresh resume.
   Finish without skipping or repeating a position; inspect both demand
   details. The recovery role must not repair a clean batch. Leave a
   pending review, re-enter, test stale input, make one fresh local
   acceptance and check closure independently in all three roles.
   Require 65 positions, 20 details and 310 sector writes over the ten
   shifts, including five separate acceptance writes per shift.
4. Independently test lab 5 (second worker spins until its timer) with
   F9, F9+F10, F10+F9 and P+F9+F10 at count 5. Alone F9 cannot turn a
   timeout into a retry or menu. F10 takes precedence; require at least
   one confirmed stop before count 6 and at most one additional verified
   sector after the second sample. Check the actual cold prefix in all
   four cases. Idle F9+F8 and F9+Y must halt without restart or write.
5. Repeat the full [Seed 95](TRIAL95.md) matrix on this image, including
   previous withdrawal, stop, partial recovery and shared rollback tests.
   Device timing can change between valid replays; reconstruct the
   exact outcome from each session, including failures. Preserve the
   negative controls and check a separate public build and replay.
