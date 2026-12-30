# Seed 80 · choose what runs first, not what can be reported first

**Negative result. Do not promote this policy.** Five critical openings
became one review step later despite better totals. This experiment
demonstrates a missing constraint, not a successful deployment.

The model can propose scheduling B before A. It cannot assign arrival
positions, decide an incident outcome, skip an earlier report or send
a notice. Each operator step lets one isolated worker handle one report.
The supervisor checks its answer independently and releases only a
contiguous sequence of checked results.

## Reproduce

From the root on Linux with Python 3 (assertions and SQLite), Make,
GCC, GNU binutils, NASM, QEMU x86 and standard BIOS/VGA firmware:

    python3 -I workflows/window/witness80.py evidence/rehearsal/review80.jsonl evidence/rehearsal/replay80.jsonl

The diagnostic above identifies the five counterexamples. The following
qualification commands intentionally retain the original failure: run
them separately and expect nonzero exit at the individual loss check.

    make review80
    python3 -I workflows/window/audit80.py evidence/rehearsal/review80.jsonl
    python3 -I workflows/window/audit80.py evidence/rehearsal/replay80.jsonl

Make generates and audits a fresh shift series. The other
two recount the published fresh draw and the original-input replay.
To try the console manually, boot only the read-only image:

    qemu-system-x86_64 -machine pc,accel=tcg -cpu qemu64 -m 32M -nic none -monitor none -serial none -parallel none -vga std -boot a -no-reboot -drive file=build/arrival80.img,if=floppy,format=raw,readonly=on

Press **D** to start a new shift. Type the four queue digits (A and B
costs, A and B deadlines), then 0 for ordinary operation. Append each
report as four digits: job (0 A, 1 B), two-digit run and signal (0
verified, 1 failed, 2 critical, 3 finished). Enter the digits without
spaces. **Enter** runs the first step, **Space** the next. A unit is
one checked report, not a second. The console shows the review unit
after @ and uses hexadecimal for counters. No delivery path is attached.

1. Enter **1141010020091**. B00C arrived before A09F. The original
   works on A first. After Enter, one report has finished and zero
   results are visible. Space reveals both openings at unit 2.
2. Press **V** then **Y**. Repeat the same input. B00C now appears at
   unit 1. Press Space. A09F is still second in the review list.
3. Change only arrival order: **1141000911002**. B still finishes first
   but cannot pass A09F. Both appear at unit 2. Compare the visible
   count, not just completed jobs.
4. **X** requests a replacement that loses a prior gain. The supervisor
   refuses it. **W**, **Y** activates the second table. **V** is now a
   downgrade and fails. **F4** from idle deliberately restores the
   original. **F10** stops even with a hidden result. Cold boot forgets
   the shift and policy.
5. After W and Y from the original, try **1142410020091**. The fifth
   digit 4 deliberately corrupts the second worker answer. The first
   verified opening remains visible, the other is withheld and the
   learned policy is withdrawn. **N** acknowledges without retry. A new
   shift replaces the prior one. Other lab digits 1, 2 and 3 inject a
   bad answer, timeout and fault on grant one; 4, 5 and 6 on grant two.

## Reproduce a failure by hand

Start from F4. Enter **11410009110021010** (A09F, B00C, B01V).
Press Space twice after Enter. A finishes first and B00C opens at
unit 2. Approve V, then repeat. B00C now finishes privately at unit
1, but B01V runs before A09F. Neither B result can pass A09F. The
critical opening only appears at unit 3 against a deadline of 1.

## What the supervisor knows

A worker receives only the current run, signal, lab control and up to
four admitted records for its own job. It reconstructs the prior state.
The supervisor separately tracks admitted observations, uses a transition
matrix and compares the entire return value after removing user access.
A conflicting repeat is refused; an identical repeat or a stale unseen
number does not create another admission. A finished run alone does not
verify an outcome. Refusals are decisions, not notice proposals.

The supervisor assigns each input position, tracks private completion,
then publishes decisions and proposed notices in input order. It grants
at most declared cost plus one report per queue and ten grants in total.
It checks the hardware timer and return frame. Operator stepping is
intentional; the system does not run a live service.

## Why the evidence uses a separate recorder

The initial driver logged its summary after N or F10. The offline audit
expected the interrupted shift first and rejected the stream. No record
was moved or counted as a pass. The [live recorder](../../x64/capture80.py)
reads the guest slots and return frames at each visible status, before
either key. It compares every non-clock field of each shift with the
original driver's summary. Use **make review80**, not the earlier
diagnostic target. The same image, tests and offline audit are used.

## What failed

Both the live replay and a fresh draw used 28 synthetic shifts in
each of six phases. Only the run identifiers varied. Each phase
had 94 observations, 87 proposed notices and the same decisions,
admissions, final job states and proposal order as the host monitor.
Each run also included eight independent policy withdrawals and a
stop with a result hidden. The driver completion marker only records
execution. It does not mean the qualification audit passed.

| Policy | Queue lateness | Review lateness | Notice lateness | Late notices |
| --- | ---: | ---: | ---: | ---: |
| Original | 46 | 69 | 68 | 42 |
| V | 34 | 62 | 61 | 38 |
| After X refused | 34 | 62 | 61 | 38 |
| W | 24 | 58 | 57 | 34 |
| After V refused | 24 | 58 | 57 | 34 |
| Restore | 46 | 69 | 68 | 42 |

The first promotion increased individual lateness on shifts 3 and 7,
the second on 11, 15 and 25. All five were critical openings. Reversing
the calculation order without changing the release rule is insufficient.
Median host key-to-status observations for the fresh series were 15.035,
15.119, 15.183, 15.298, 15.641 and 15.703 ms; no speedup claim. This is
a step-controlled, volatile QEMU experiment, not an alerting service.
See [frozen criteria](TRIAL80.md) and [negative-result diagnostic](witness80.py).
