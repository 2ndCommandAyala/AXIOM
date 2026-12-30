# Seed 87 · does a learned schedule help on unseen work?

The guest is the [unchanged Seed 86 medium](DEMO86.md), not a new
compiler or a modified policy. W is a fixed small decision tree.
The guest receives no host decision, timing score or SQLite result.

## Reproduce the experiment

Use the Linux, Python 3, SQLite, NASM, GCC, binutils, QEMU PC and SeaBIOS
environment in [the guest walkthrough](DEMO86.md). Keep assertions
enabled. From the repository root:

    make -j1 unseen87

This replays the **same** [draw](../../evidence/rehearsal/inputs87.json)
with fresh labels, disposable disks and no network. It does not redraw
until it gets a good result. The host monitor checks the returned records
after execution. To audit the [recorded run](../../evidence/rehearsal/unseen87.jsonl)
without starting an emulator:

    make build/triage.so
    python3 -I workflows/window/audit87.py evidence/rehearsal/unseen87.jsonl

The audit checks the monitor and policy pins. Use the matching toolchain.
The saved observations include each returned position and action, timer
evidence, visible prefix and state, file digests, writes and reset events.
The runner checks actual memory, displayed rows and entire disk files.
Reading the log cannot independently prove a physical disk write.

## What was frozen

- Draw 16 shapes uniformly without replacement from the finite population
  of 127,360 valid combinations of declarations, deadlines, actual costs
  and interleavings. Independently draw 16 from the 8,602 where W asks
  for B first. No selection on benefit, deadline loss or veto. Never pool
  these samples to estimate real-world benefit.
- For each job, assign a synthetic initial run and signal. Cycle second
  observations across exact repeats, conflicts, stale numbers and new
  work. Additional observations advance the run number. Exclude previously
  scored scheduling histories. These are unseen incident reports, not an
  unseen cost domain, a new model fit or a representative operations mix.
- Alternate which arm runs first. Each starts on blank labelled media.
  For W, check and approve the entire proposal before typing reports.
  The independent guard can override W for this shift. For both arms,
  verify every worker return and review position. Reboot into review,
  accept locally, reboot again and try to accept twice. End with F10.
- The five fixed sessions are controls, not data: run a known gain and
  a known veto under each policy, then restore original order after W
  activation. Changing an order is not itself success.

## Reading the score

One unit means one completed report, not one second. A decision becomes
visible only when all earlier decisions are available. Compare completion
of each queue, review of each report and review of each proposed notice.
Loss is the positive part of review position minus the queue deadline.
A later report can still be on time. The scorer rejects even one increase
in individual loss. Utility also requires actual reordering and a strict
reduction in total notice loss within that sample.

The SQLite reference processes inputs in arrival order. It checks
refusals, replays, final job state, admission count and proposals in
order. A local acceptance is a recorded simulation, not delivery.
Times include emulation, operator-key simulation and observation overhead.
They do not measure physical responsiveness or human effort.

[Signed trial criteria](TRIAL87.md) · [Shape preflight](exposure87.py)
· [Sampler](draw87.py) · [Guest driver](../../x64/unseen87_test.py)
· [Independent scorer](audit87.py)

## Result: benefit only in the targeted sample

Both schedules matched the independent SQLite monitor on all 233 reports
and 96 proposed notices per arm. No lost, added, reordered or duplicated
proposals. Each sample included eight repeats, eight conflicts and eight
stale IDs. All 64 scored sessions and five controls accepted once locally,
refused a second acceptance and halted. No real notices were sent.

| Per 16 shifts | Broad AB | Broad W | Requested AB | Requested W |
|---|---:|---:|---:|---:|
| Reports | 132 | 132 | 101 | 101 |
| Proposed notices | 61 | 61 | 35 | 35 |
| Late notices | 38 | 38 | 12 | 8 |
| Late openings | 19 | 19 | 8 | 5 |
| Total queue loss | 69 | 69 | 46 | 21 |
| Total report loss | 316 | 316 | 103 | 76 |
| Total notice loss | 157 | 157 | 38 | 27 |

W requested **no** change in the broad sample. No gain there. In the
requested sample, eleven orders changed and the independent guard vetoed
five. Ten notices appeared earlier and four later. No individual loss
increased. Still, fourteen reports were delayed by up to three units.
The four delayed notices each moved one unit and remained on time:

| Shift | Event | Action | AB → W | Due |
|---|---|---|---:|---:|
| requested01 | A37F | open | 6 → 7 | 8 |
| requested05 | A44F | update | 7 → 8 | 8 |
| requested14 | A56V | recover | 5 → 6 | 8 |
| requested14 | A57C | open critical | 6 → 7 | 8 |

**An on-time critical opening can still be slower.** The current guard
protects positive lateness, not absolute review position. The targeted
result is not a general speedup. In this run median observed grant time
was 63.3 vs 66.1 ms (broad AB vs W) and 51.4 vs 62.6 ms (requested).
Median W proposal, check and simulated approval took another 40.3 and
44.2 ms respectively. No physical timing guarantee follows.
