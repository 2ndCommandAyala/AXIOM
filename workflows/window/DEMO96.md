# Seed 96 · leave dispatch without carrying permission into review

**During a report, F9 requests the menu. It is not a halt.** The
supervisor finishes the current position, withdraws the policy and
discards unused grants. Check for **MENU REQUESTED**. F8, Y and Space
alone cannot leave this screen. Esc cancels the request, not the loss
of permission. An unfinished shift stays paused; a finished shift can
only be inspected. If a worker times out or the media disagree, the
failure takes precedence. Do not retry an unresolved intent.

## Keyboard walkthrough

Run `make -j1 paired-ready96`. Use the [five disposable disks](DEMO92.md)
and substitute `build/paired96.img` for the read-only floppy
`build/outside92.img`. Keep the same drives attached. No real media,
network or external effect. Check **SEED 96B** at the menu.
Role screens still read **SEED 96**. Press and release each
key separately. Wait for the next prompt.

1. Select **1** then **Y**. Press **D**, type
   `4387010020091109301020102010011030110`, then **Enter**. The first
   report is verified. A blank list does not mean no work was done:
   the first input is waiting for its job.
2. Press **B**, check the offer of four, then **Y**. Press **F9**
   during the run. On **MENU REQUESTED** check the completed units.
   A fast guest may finish the run before you press the key. At an
   idle prompt F9 ends the role immediately and shows the return
   question instead. Do not confuse the two screens.
3. At **MENU REQUESTED**, a **new F9** ends the role. At **Return to
   boot menu?** press **F8**. Do not chord the keys: stale input can
   halt the guest. The guest resets through firmware. It does not
   require the host to restart QEMU or change any disk.
4. Choose **1**, then **Y** again. Unfinished work opens locked.
   **R**, then **Y** confirms the original order without launching a
   worker. Step with Space until complete. A learned request instead
   requires [fresh validation or manual withdrawal](DEMO94.md).
   Manual withdrawal can make a result visible later.
5. Return via **F9**, then **F8**. Reopen dispatch for inspection.
   **D**, **A** shows the checked A detail. **F4**, **D**, **B** shows
   B. No acceptance follows from these inspections.
6. Return to the menu and select **2**, **Y**. **R** asks about local
   acceptance. Leaving before Y loses this pending choice. Reopen
   review, press **R** and inspect the question before **Y**. This is
   one local synthetic record, not an external delivery. Reopen review
   again: the batch is closed. Role 3 is for recovery, not a new shift.

P requests a [resumable pause](DEMO95.md). F10 is the [independent
halt](DEMO93.md). It is not an undo or a physical emergency stop.
Never infer a negative receipt from a halt. The new in-flight F9
behavior is for dispatch reports, not arbitrary review or repair I/O.

## Reproduce on disposable media

Use the [QEMU and Linux prerequisites](DEMO86.md), including the
extra disk controller from Seed 92, and keep Python assertions enabled.

    make -j1 paired96
    python3 -I workflows/window/paired_audit96.py evidence/rehearsal/paired96.jsonl

The first command runs fresh guests and audits their transcript. The
second scores the published recording against the built references.
See [the protocol](TRIAL96.md) for the exact input matrix. The host
provisions synthetic media, sends keys and observes physical memory,
firmware, displays and block counters. It does not decide what work
is eligible, supply a worker result or force a role change. Count cold
boots separately from guest-requested resets. Labels, hashes, timings
and which write had finished at input can legitimately differ.

## Why two boot images?

Use **96B**. The [paired journal](PAIR96.md) reads both work histories
and the review disks again between primary and mirror writes. It checks
the exact pending sector and rechecks the reservation and destination.
The build runs a host simulation for both journals. These are not
interrupts during a real device command. The extra reads cannot make
the writes atomic. Unequal histories still require a stop.

The first image is retained as a failed qualification, not a fallback.
Its [recording](../../evidence/rehearsal/leave96.jsonl) ends normally,
but all three mixed F10 inputs had a second counter of six. After
building the paired image, **expect this separate command to fail**
at the priority-overlap assertion:

    python3 -I workflows/window/audit96.py evidence/rehearsal/leave96.jsonl

Do not pool replay attempts or treat a late input as confirmed overlap.
The [new driver](../../x64/paired96_test.py) uses the same suite; the
[two scorers](paired_audit96.py) differ only in image path and digest.
A new run with no verified worker overlap also does not qualify.

One closed batch still consumes a set. Rewinding all five drives
together can still make an old decision look new. These controls do
not provide hardware validation, unattended human authentication,
multi-shift continuity or migration approval.
