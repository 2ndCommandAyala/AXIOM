# Eight rows per launch, no change to who decides

[Criteria and feasibility](TRIAL102.md) · [VM and supervisor](../../x64/group102.inc)
· [Full functional trace](../../evidence/rehearsal/operating102.jsonl)
· [Frozen timing sample](../../evidence/rehearsal/clock102.jsonl)

The same rule now takes **133 rather than 1,029 launches** before a worker
can run. The ordinary emulator clock, timer divisor, VM, compiler, approval,
safety gate and prefix veto are unchanged. The kernel still starts in the
original order. No claim about new learning or overall OS responsiveness.

## Reproduce

Use the [previous toolchain](DEMO101.md) from the root of an empty export,
on disposable virtual disks only. No physical devices, network or external
services. Run the commands in order with no other project builds.

    make -j1 ready102
    make -j1 compare102
    make -j1 trial102
    python3 -B workflows/window/clock_audit102.py evidence/rehearsal/clock102.jsonl
    python3 -B workflows/window/operating_audit102.py evidence/rehearsal/operating102.jsonl

The first two trials create build/clock102.jsonl and build/operating102.jsonl
and run independent checks. Preserve each result before repeating; the
timing verdict is printed even when the timing criterion is not met. The
last two commands audit the **recorded** results. Replays use new disk
labels, device hashes and timings. Timeouts are results, not permission
to rerun until they disappear.

## Measured effect

Sixteen fresh QEMU PC boots, four per source per path, no retries.
Each source saw each path first twice. L is the direct rule. H has a
one-byte change and is **not admissible**. This comparison ends at
the table prompt. Each attempt starts the compiler anew. The reported
time is the sum of sending F6 through its prompt and sending E through
its prompt. It excludes inspection between keys, later checking,
approval and worker time. Host scheduling and observation cost matter.

| Source | One row per launch | Eight per launch | Completed |
| --- | ---: | ---: | ---: |
| L | 1,392,229.5 µs | 257,075.5 µs | 4/4 each |
| H | 1,445,214.5 µs | 283,354 µs | 4/4 each |

Both medians fell by more than a factor of five. No unexpected refusal
in these 16 attempts. A single baseline call reached 57,111 ticks out
of 59,659. The three earlier unexpected expiries remain unexplained.
This small comparison cannot establish a failure rate or prove the
clock will behave the same way on hardware.

## Operator path and limits

Choose dispatch on shift one and confirm. Use **L**, **F6**, **E**,
**R**, and a separate **Y** only after inspection. Each input view has
a zero string count, a maximum 92-byte program and one scalar. Eight
read-only views fit a 4 KiB page. The compiler stays on its original
single-call path. For each evaluation the stub wipes the working stack
before the next VM entry. The eight calls share **one** task, timer and
address space, not eight independent protection domains. A complete
group yields one tagged byte. Invalid or missing results abort the
proposal. The kernel compares two copies of the completed table and
checks all 4,096 safety cases before a fresh approval can take effect.

**H** still builds 248 reversals and is refused at row 17; **L** has 161.
F1 and F2 followed by a digit 1–8 select an out-of-range value or a
missing result at that position. F3 is incomplete source. F5 followed
by 1, 2 or 3 forces a stall early, midway or in the final group. Finish
each selection with F6 and, if compilation succeeds, E. Read the status
and the last two lines. The receipt names the last compiler call or
conservative row range, cumulative launch count in this role, sum and
peak of in-budget task ticks for this proposal, and last raw latch.
An expired latch is not included in the in-budget sum. The messages
distinguish a delivered timer, pending timer and invalid count; the
forced stalls exercised **delivery**, not the other two branches.

All 16 position controls erased the proposal without replacing the
incumbent. All three stalls returned vector 40, covering rows 17–24,
513–520 and 1017–1024. The diagnostic does not guess the offending row.
F4 withdrew the installed policy without a new task. A draft check
incorrectly expected a normal task vector after F4. Direct before/after
inspection established that only the receipt action byte changed: the
last timer vector and remaining 255 bytes were identical. The audit
requires that distinction. No untrusted result bytes are displayed.

Esc cancels a staged proposal. F9 during evaluation withdraws the
proposal; press F9 again for the role menu. F10 halts. Across three
in-progress probes per key the maximum key-to-observed-status times
were **23,960 µs** (F9) and **19,544 µs** (F10). Each final launch count
matched the read just after key submission. These observations include
host and screen polling; there is no hard latency guarantee. A running
group is not interrupted by a key inside the VM. A halt retains the
visible receipt while clearing both new pages; the menu and restart
clear the receipt too.

## Work and recovery

The independent audit checked 287 observations, including 112 receipt
records, all seven functional tables, 16 worker returns, six local
acceptances and three repairs. It reconstructed visible notices and
disk bytes independently. The gain example moved one notice from step
2 to 1. The prefix and critical veto examples kept the original order.
Restart required new compilation and approval. AXA2 and A102 distinguish
this journal and predecessor. Three mismatched sets were refused in
all three roles. The prior AXA1 media still need their own image. A
joint rollback of every disk remains outside the guarantee.

The guest is an emulator experiment, not a host-free release. A local
acceptance is not a delivered message. Next, remove the host relay
from one synthetic exchange and test loss of a reply against durable
recipient progress. No live data, transport authorization or migration.
