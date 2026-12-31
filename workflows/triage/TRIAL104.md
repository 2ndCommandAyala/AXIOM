# Seed 104 · inspect an interrupted shift without the compiler

The [direct handoff](DEMO103.md) sender must start a compiler even
to select original policy. In a development restart the sender stopped
before selection. The saved vector 32 was a return, not an IRQ; there
is no validated cause or failure-rate bound. Keep that failure visible.
Do not relax a deadline or introduce automatic fallback. No live
communication, private data, upgrades to old disks or device access.

## Feasibility and a failed display

A disposable original-only preflight used the existing direct boot
path and the same shift reader, with no compiler payload, no private
rule disk and no mapping for the compiler or user pages. On a six-event
history with 16 mailbox sectors it showed 3 offers, 3 acceptances and
2 receipts. F10 from inspection and F10 after selecting original and
opening the outbox both halted without disk writes. No delivery tested.

**The first display is inadequate.** Three actual boots with the
same label and a 12-sector mailbox showed the identical inspection
screen (2, 2, 2), even though the two incident copies contained:

* 8 sectors together: two committed events.
* 9 sectors: two committed events plus one sector of a third.
* 12 sectors: three committed events; the third is a hold, with no
  new notice.

F10 halted all three without writes. Receipt counts alone cannot
tell the operator what work is pending. Require a distinct inspection
display before granting anything. No proof of freshness follows.

## Frozen expected partition (not observations)

Use the same synthetic keyboard trace and four notices as Seed 103.
For the full pair, independently vary retained sector counts after
the markers on each incident drive (0..12) and on the mailbox
(0..24). The 4,225 combinations are a prefix exercise, not proof
for arbitrary bytes. Compare the actual readers with an independent
oracle. Report host checks separately from guest boots.

* Only equal incident lengths or a primary one sector longer can
  represent an interleaved prefix. Reject the 3,600 other cases.
* For 0..6 committed events the notice counts are 0, 1, 2, 2, 3,
  3, 4. Do not count partial events. At six sectors per notice
  reject 312 more cases where the mailbox is ahead.
* Expect 216 with partial input, 97 with only whole events. Of the
  latter, seven are caught up, and 15 lie at each of six offsets
  in the next notice. None of these classifications authorizes
  any write. A correct old prefix can hide later work.

## Acceptance gate

1. Keep the exact Seed 103 operating and recipient images. Make a
   separate, clearly selected recovery boot, compatible with their
   disposable media. No automatic entry after a fault. No rule disk
   required, no compiler or learned task launched, no inherited
   permission or in-flight reply. Start read-only. Show the shift
   label, complete events, pending input and its write phase,
   proposals, shared offer/accept/receipt counts, incomplete handoff
   phase and what is not known about private remote progress.
2. Require an explicit fresh selection before original-only operation;
   a separate action must approve each pending input or handoff.
   Recheck the exact history before crossing the inspection boundary.
   Show withdrawal, cancellation, F10 and cold re-entry. Verify
   isolation, zero writes on inspection, stop and refusal, and no
   silent retry. Cover missing, wrong-label, corrupt and conflicting
   media. Do not write the rule disk, peer progress or acceptance.
3. Exercise the three ambiguous screens, every incident write phase
   and all eight handoff cuts on real guests. Recover a dropped
   third reply from a keyboard-entered shift using the same retained
   mailbox and private peer file. Return to the ordinary sender,
   require fresh permission and verify no repeated acceptance.
   Include coherent rollback and retain the all-evidence failure.
4. Reconstruct job state and disk transitions independently. Record
   boot and operator costs, failures, clock records on a repeat stop,
   exact output hashes and fresh public-archive replay. No claim of
   immunity to startup failures, authenticated delivery, hardware or
   migration readiness. Keep ordinary-clock qualification open.
