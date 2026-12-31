# Did F10 cancel the save?

No. F10 asks the supervisor to stop. It does not undo a write. If the
last seal reached storage before the guest stopped, the event is
complete, even when no success screen appeared. **Reboot and inspect
before retrying.** An unsent proposal is not a delivery receipt.

[Schedule and development failures](TRIAL107.md) ·
[Five-boot trace](../../evidence/rehearsal/chain107.jsonl) ·
[Wider trial](../../evidence/rehearsal/sector107.jsonl) ·
[Task stops](DEMO106.md) · [Independent rescue](DEMO104.md)

## Operator decisions

1. Use the **save107** image for ordinary work. Inspect the job,
   cycle and run, signal, complete count, pending sector count and
   mailbox before selecting a policy. The original path needs F8 then
   Y. F3 then Y starts a compiler, not a policy grant. The earlier
   review and selection keys still apply.
2. On a stop, preserve the whole disk set. A running transfer must
   finish or fail. The normal writer checks the keyboard just before
   issuing each next incident write. It never stops between ATA words.
   A queued Y at that boundary is a busy keyboard, not permission.
3. After a cold inspection, a prefix of one, two or three sectors is
   **pending**. The order is primary payload, keeper payload, primary
   seal, keeper seal. No new input replaces this pending event. F7
   reviews its identity and exact progress. Esc leaves it pending.
   F4 while reviewing under the checked rule withdraws that rule;
   it does not finish the save. F10 stops. Only Y on a fresh review
   permits writing the missing sectors. Do not repair a changed or
   unfamiliar set. A zero pending count alone is not proof of success:
   check the completed history and unsent proposals too.
4. Independent rescue can inspect without the compiler or rule disk.
   Rebooting the ordinary image without the rule disk is a different
   path. It still contains the startup payload, and needs a new choice.
   A joint restore can still repeat peer acceptance. Reconcile with
   an independent record when freshness is uncertain. Never auto-retry.

## Reproduce in isolation

Use the [ordinary test prerequisites](DEMO105.md) in a clean source
archive, with Python assertions enabled. No physical disks, network
adapters, real events or infrastructure. The sender and recipient use
private temporary files with a shared synthetic mailbox and a direct
virtual UART. Do not forward replies in a host process. The recorded
runs used ordinary QEMU time; only test processes were denied
io_uring_setup. Run one trial at a time, preserving failures and stderr.

    make -sj1 ready107
    python3 -IB workflows/triage/chain107.py evidence/rehearsal/chain107.jsonl
    python3 -IB workflows/triage/audit107.py evidence/rehearsal/sector107.jsonl
    python3 -Bu x64/sector107_test.py >build/fresh107.jsonl
    python3 -IB workflows/triage/audit107.py build/fresh107.jsonl

The three stall images and four cut107 images are fault fixtures, not
operating media. The audit reconstructs histories from the independent
workload, compares the per-drive write counts before and after approval
and checks the task and direct-link controls. In each timed save the two
counter reads bracket input submission, not the instant a person presses
a key. Count a confirmed overlap only if both show at least the target
and fewer than four sectors written. A readback interruption is not a
timing sample. No claim of physical stop latency, safe interruption of
a serial transmission, storage durability on hardware, authentication
or readiness to migrate follows.

## Reading the results

The recorded 67 cases, 167 boots and 798 observations are a **CPU
placement comparison**, not a reliability qualification. The first
ordinary trial stopped during startup after 62 completed cases. The
next checked 22 cases before a second sector completed between samples
in the chain. Both attempts failed. Earlier driver errors, including
a [rejected recording](../../evidence/rehearsal/rejected107.jsonl),
are separate. The scorer should reject that recording at case one.

To reproduce the comparison on Linux, map two different physical
cores with lscpu -e=CPU,CORE. On the test machine the corresponding
logical pairs were 0,2 and 1,3. Set QEMU to an executable wrapper
which runs the existing emulator with its original arguments:

    #!/bin/sh
    exec taskset -c 1,3 /absolute/path/to/qemu-system-x86_64 "$@"

Use the real QEMU path, not the wrapper, in that last line. Then
prefix only the fresh Python guest driver above with taskset -c 0,2.
Keep the other prerequisites unchanged. Do not reuse those CPU
numbers without checking the topology. These masks apply only to
the child processes, not the system. This does not reserve cores,
guarantee latency or establish a cause for the earlier failures.

For all twelve timed F10 saves the halted prefix matched both
counter samples. The six earlier unmodified attempts finished all
four sectors. The comparison also refused A and Y at the save
boundary, preserved all three pending prefixes across withdrawal,
refused six invalid media sets and detected four changed reviews.
All 22 save cases used separate rescue inspection. Twenty cancelled
reviews wrote nothing; fresh approval completed 42 missing sectors
in total, including 24 in the twelve timed F10 cases. Two cut images
had already written the fourth sector. No approval was replayed.
Both shifts recovered a lost reply. Restoring both sides together
still repeated acceptance.
