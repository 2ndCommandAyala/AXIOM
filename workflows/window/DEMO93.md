# Seed 93 · What did F10 stop?

A halt does not undo an operation. In [Seed 92](DEMO92.md), pressing
Y and then F10 together could still complete all five review writes.
In twelve timed trials on that image, eight stops left more than one
write after the first counter sample following input.

This guest checks for a pending F10 in the supervisor, including before
launch, after user-page revocation, before policy activation and just
before each sector command. Once issued, the guest finishes the sector,
flush and readback before checking again. Other queued input can be
discarded at decision boundaries. Wait for each prompt. Use Esc **before**
confirmation to cancel and F10 to halt. Do not use a key chord as a
normal command. A saturated input drain also halts.

## Replay on disposable virtual disks

Use the [Linux, firmware and QEMU setup](DEMO86.md) with the extra ISA
IDE controller described in [Seed 92](DEMO92.md). Run from the project
root. Keep Python assertions enabled. No network or real media.

    make -j1 brake93
    python3 -I workflows/window/audit93.py evidence/rehearsal/brake93.jsonl

The first command builds and boots fresh guests and scores
`build/brake93.jsonl`. The second independently scores only the archived
[observations](../../evidence/rehearsal/brake93.jsonl). The
[protocol](TRIAL93.md) defines the overlap rule and what fails.
To reproduce the negative control, run these after the build:

    python3 -B x64/stop92_probe.py
    python3 -B x64/baseline93.py

Compare with the [earlier timing record](../../evidence/rehearsal/overlap93.jsonl).
Timing varies. Never count an input after completion as a successful
interruption. These are emulator delivery intervals, not response-time
guarantees. The [scorer](audit93.py) independently reconstructs disk
images and incident outcomes. The [driver](../../x64/brake93_test.py)
checks physical memory, CPU state and live disk counters. No host
decision authorizes a write or supplies a proposed result.

## Try the console

Use the temporary five-disk launcher and step-by-step instructions in
[Seed 92](DEMO92.md), substituting `build/brake93.img` for
`build/outside92.img` in the read-only floppy argument only. Check
**SEED 93** before choosing a role. F9 followed by a fresh F8 ends a role
and restarts; F10 instead requires a cold boot. Closing that demonstration
deletes its synthetic disks. The automated run retains their bytes for
cold recovery in fresh virtual PCs.

Read the screen and inspect the journal on restart:

* **No new writes** refers only to the selected role since boot.
* **Unresolved write or intent** or **Media refused**: do not retry.
* **Reservation only**: neither acceptance nor absence of an earlier
  decision can be inferred. All three roles must refuse this set.
* **Partial review**: reopen recovery, inspect with R and confirm with Y
  only to fill missing copies. An older valid prefix can look identical
  to an interruption. Do not infer external delivery.
* **Local record complete**: do not repeat the acceptance.
* **Work saved**: inspect in dispatch. No model permission is restored.

A worker can run until the existing timer forces its return. Stop does
not preempt a running task or interrupt an issued disk command. A failed
controller, missing key, stalled CPU or firmware failure can prevent
observation. This is not an independent hardware emergency stop.

## Recorded outcome

108 cold boots on one image. All 20 queued stops prevented the requested
action. Eight review and four repair inputs arrived between verified
writes. None added a sector after the post-input sample. Ten partial
reviews required fresh confirmation and filled 18 missing sectors.
Two lone reservations stayed locked. Both worker inputs were bracketed
by observations of user execution; IRQ0 returned control before stop
took effect. A no-input comparison reached the ordinary timeout instead.
All three unresolved worker intents stayed closed to retry.

The eight-report shift, both checked summaries, a useful reorder and
a veto matched the independent reference. Rewinding both review disks
was refused while the reservation survived. **Rewinding all five disks
still allowed a repeat.** No transport or hardware operation was tested.
