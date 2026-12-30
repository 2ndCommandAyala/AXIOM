# Seed 81 · check the warning the operator can actually see

A scheduling proposal can finish an incident early but hide its result
behind an earlier arrival. [Seed 80](DEMO80.md) did this to five
critical openings. Keep those records as a negative control.

## Run

Use Linux with Python 3 (assertions, SQLite), Make, GCC, GNU binutils,
NASM, QEMU x86 and standard BIOS/VGA firmware. From the project root:

    make review81
    python3 -I workflows/window/audit81.py evidence/rehearsal/review81.jsonl
    python3 -I workflows/window/witness80.py evidence/rehearsal/review80.jsonl evidence/rehearsal/replay80.jsonl

Make compares the embedded guard with a separate simulation, checks
the old host monitor, boots six disposable guests and audits the new
run. Allow several minutes. The other commands recount the published
observations and identify the old five regressions. The earlier
qualification command `make review80` still fails. Do not confuse
that historical failure with qualification of the guarded build.

Boot only the read-only image for manual use:

    qemu-system-x86_64 -machine pc,accel=tcg -cpu qemu64 -m 32M -nic none -monitor none -serial none -parallel none -vga std -boot a -no-reboot -drive file=build/review81.img,if=floppy,format=raw,readonly=on

## See both choices without changing the model

Each **D** starts a new shift. Type the digits, press **Enter** for one
checked report and **Space** once for each remaining report. No button
sends anything. See [the input format](DEMO80.md) for costs, deadlines,
lab controls, run numbers and signals.

1. Enter **11410009110021010**: A09F, B00C, B01V. The original AB
   order shows B00C at review unit 2.
2. Press **V**, inspect the proposed 64 BA rows and press **Y**.
   Repeat the shift. The kernel declines BA for this shift and names
   report 2. B00C is still visible at unit 2. In the old image the
   model finished it at 1 but the operator had to wait until 3.
3. Enter **1141010020091** next, with B00C ahead of A09F. BA passes.
   B00C appears at unit 1. The table is unchanged: no second inference
   or new approval was necessary.
4. Enter **2373000111022103110400020** for the interleaved control
   A01F, B02C, B03F, B04V, A02V. BA would improve the fourth review
   but worsen the second. AB is retained. **W**, **Y** installs the
   second learned table. It faces exactly the same local check.
5. From idle, **F4** restores AB independently. **F10** stops even if
   a result is hidden. A cold boot forgets the active table and shift.
   An invalid return, timeout or overrun is not a scheduling fallback:
   it withdraws model authority and blocks processing until acknowledgment.

## How the checks differ

At approval the supervisor checks queue finish lateness over the whole
model domain, against both original and running policy. At intake it
checks the actual arrival sequence before granting either worker.
Release time for report i is the last completion among reports 1 to i.
The guest counts jobs in that prefix. For AB, if it contains any B
then all A and those B are needed; otherwise just the A in the prefix
are needed. The calculation is symmetric for BA. The kernel uses only
the queue identities and deadlines, not outcomes or the model's score.

The first report with greater positive lateness forces AB for the
entire shift. This is not global rollback. It works here because there
are only two orders, V swaps a subset of W's rows, and both encounter
the same deterministic check. It does not prove safety for arbitrary
replacement policies. A report can move later while staying on time.
The worker's timer, return checks, hold on failure and the order in
which results become visible are independent of the model.

[Trial criteria](TRIAL81.md) · [Checker](prefix81.c) · [Host enumeration](domain81.py) · [Guest observations](../../evidence/rehearsal/review81.jsonl)

## Recorded results

The exact checker bytes from the guest matched an independent FIFO
simulation on all 127,360 cost, deadline, duration and arrival-order
cases. These are host checks, not guest boots. W requested BA in 8,602
cases: 2,486 needed fallback, 4,357 had a strict review gain without
harm and 1,759 tied. Among the unsafe cases, 854 would also improve
some other report. This is why a combined score is not enough.

Six QEMU boots included three controls, two earlier input sets and
one fresh draw. Only synthetic run identifiers varied. Each scored
phase used the same 28 shifts, 94 observations and 87 proposed notices.
The table shows a single phase of each kind; all three series agreed.
Lateness is the sum of positive excess over each applicable deadline.

| Policy | BA shifts | Fallbacks | Job lateness | Review lateness | Notice lateness | Late notices |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Original | 0 | 0 | 46 | 69 | 68 | 42 |
| V | 6 | 2 | 37 | 60 | 59 | 38 |
| X refused | 6 | 2 | 37 | 60 | 59 | 38 |
| W | 13 | 5 | 31 | 53 | 52 | 33 |
| V downgrade refused | 13 | 5 | 31 | 53 | 52 | 33 |
| Operator restore | 0 | 0 | 46 | 69 | 68 | 42 |

No individual deadline loss increased. At each promotion three notices
did move later by one unit while remaining on time. Decisions,
admissions, final levels and ordered proposals matched the monitor.
F4 restored all original review positions. Nine separate failure cases
withdrew the policy and F10 stopped with an unreleased result.

Fresh series median key-to-status observations in phase order were
18.150, 17.866, 16.850, 16.861, 15.701 and 15.630 ms. In the two
replays W had a higher median than AB. Host load and observation
overhead vary. This is not a speed claim or a real-time guarantee.
Everything here is volatile. No notice was delivered.
