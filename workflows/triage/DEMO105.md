# Inspect the ordinary boot disk before launching a task

[Trial plan](TRIAL105.md) · [Recorded observations](../../evidence/rehearsal/entry105.jsonl)
· [Separate recovery disk](DEMO104.md) · [Direct handoff](DEMO103.md)

Previously the sender could time out before the operator saw the saved
shift. The same ordinary image now has two paths. Neither is automatic.
The compiler is still on the image; its presence is not evidence that
a compiler task ran.

## Reproduce

Use an empty build directory and the Linux tools described in the
[direct handoff walkthrough](DEMO103.md), including a QEMU build with
the text serial_write trace. Use only private, temporary regular files;
do not attach physical disks, real messages or a live network. Run one
command at a time with Python assertions enabled. Keep stderr. A stopped
or incomplete run is not a pass.

    make -sj1 ready105
    python3 -IB workflows/triage/audit105.py evidence/rehearsal/entry105.jsonl
    python3 -Bu x64/entry105_test.py >build/fresh105.jsonl
    python3 -IB workflows/triage/audit105.py build/fresh105.jsonl

The driver uses direct virtual serial links between offline QEMU PCs,
a keyboard and disposable synthetic media. No host program supplies
a reply. The recorded test uses the ordinary emulated clock, no NIC,
a private network namespace, read-only source, writable build and
temporary directories and a child-only denial of io_uring_setup. This
uses QEMU's alternate host I/O path. It does not change the guest timer.
Random labels, elapsed times and counter samples need not match. The
audit reconstructs the expected sectors, keys and traffic independently
for each label. It rejects a trace with missing or surplus steps.

## Choices on the ordinary sender

1. Check the shift label, completed events, pending sectors, outstanding
   notice and the **separate** offer, acceptance and receipt counts.
   Counts cannot prove freshness. A missing incident drive or mailbox
   stops inspection. Do not initialize storage to silence a refusal.
2. F8 reviews original policy. F3 reviews compiler startup, **not** a
   rule. Esc withdraws either choice. Y rechecks the displayed history
   and mailbox before continuing. An intervening peer acceptance stops
   the sender instead. These are point-in-time checks, not a disk lock.
3. Original mode can run without the rule disk. F7 reviews unfinished
   input; Esc leaves it pending. In compiler mode F3 at the *next*
   screen opens the latest complete source. Without the rule disk that
   request stops. F8 at that desk stops for reboot rather than silently
   switching policy.
4. Review the source, then F6 and Y to build it. F9 and Y run the
   independent transition check. Even a 32/32 match is not a selection.
   F5 then Y selects it for this session only. F4 at the match screen
   declines and stops. A failed transition or a lost binding stops work.
   After selection, deliberate F4 rollback retains committed job state.
5. Follow the direct handoff walkthrough for F2 and each separate
   offer, acceptance, request, reply and receipt. A request transmits
   before final confirmation. A stop cannot recall a transmitted byte.

**Stop boundary:** F10 is sampled by the supervisor's keyboard reader,
not via a running-task interrupt. During compiler work it may remain
queued until control returns; a busy-input guard can stop instead of
accepting the next confirmation. Do not assume buffered input survives
or that a running compiler, disk operation or UART wait is preempted by
the key. The PIT independently bounds the guest tasks in the tested
machine. Menu checks do not measure emergency-stop latency. On failure,
preserve the media, inspect the stop and return through a cold boot.
Never infer a grant from a restart.

## What to look for

* At inspection and review: no user-accessible page, no task text,
  stack or interpreter-input mapping, no compiler products, task frame,
  timer record or submission. The initial development build still had
  two **supervisor-only** mappings. A stricter check caught them before
  any input or write. The revised image creates them only after Y on
  the compiler review. The independent rescue disk still omits the
  compiler payload altogether.
* The two test-only images spin during startup and the final checked
  evaluation respectively. Both should record PIT count 59,659,
  vector 40 and disposition 4, halt without sending or writing, then
  allow a cold selection of original policy without the rule disk.
  Do not use either fault image as an operating image.
* Each shift starts with eight typed inputs and admits six. Reply
  three is deliberately abandoned without sender confirmation. On a
  fresh ordinary boot select original, even after a checked start. A
  new request and reply permit exactly two receipt-sector writes and
  **zero** new recipient writes for that notice. Complete notice four
  and inspect the same files on the separate rescue medium.
* **Counterexample:** restoring only the mailbox can reuse the
  recipient's retained acceptance. Restoring the private record too
  permits another acceptance with the same final bytes. This is not
  exactly-once delivery. Stop when the latest acceptance is uncertain.

These are bounded synthetic observations, not an authenticated channel,
a solution to intermittent startup expiry or a standalone release.

## Recorded run

34 cases, 57 boots (44 ordinary including the two fault controls,
11 recipient and two rescue), 305 observations and 125 no-task
checks. Four stale reviews stopped. Both shifts used five boots,
160 transmitted bytes across both roles and 56 sector writes per
shift. Original took 89 keys versus 96 for checked. Both made the
same decisions. This is not a demonstrated benefit from learning.

Host-observed milliseconds, minimum / median / maximum:

* Launch to first inspection, ten samples: 280.65 / 326.55 / 794.66.
* Y to original intake, five samples: 102.26 / 155.35 / 284.57.
* Y to compiler desk, five samples: 107.88 / 120.38 / 200.41.

No unplanned startup stops in this run. The last two measurements end
at different screens; neither is a speedup claim. Neither includes the
subsequent 32-case check. Prior unexplained startup stops remain open.
Two forced failures are excluded from the predeclared timing series.
Next test: request F10 while a sequence of tasks is already running,
then count further launches and check restart authority.
