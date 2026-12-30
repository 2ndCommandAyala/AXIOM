# Seed 80 · let the model choose work order, never notice order

## Why another test

The sum-of-squares experiment did not couple jobs to a shared outbox.
In a host-only check, replay the eight synthetic observations from
Seed 76 in all 56 interleavings that preserve each job's input order.
Compare by the original arrival index. Each run gave identical decisions,
six admissions, the same final states and four notices. Appending notices
as jobs finish produced the original order in only 21 runs. The other
35 split 19, 15 and 1 among three incorrect orders. Reassembling by
original index matched in all 56. No guest result follows from this.

## Test before attaching any delivery or persistent storage

1. Use the two immutable Seed 79 models, separate supervisor check,
   timer, user-task isolation, approval, F4 and F10 in the same image
   as the new workload. No additional compiler feature. No device,
   network, host decision, private data, sent message or writable disk.
2. The supervisor labels synthetic observations at intake. Neither
   model nor worker assigns those labels. Keep each job in original
   order. A timed worker processes one report per grant. Independently
   recompute the transition, including exact replay, conflicting result
   for a recorded number, older numbers, finish without verification,
   opening, escalation and recovery. Don't give either worker the other
   queue, approval state or any delivery capability.
3. Distinguish execution order from effect order. Keep tentative results
   private until the canonical input prefix is verified. No later
   proposal may skip a gap. Report job completion and availability for
   operator review in separate work units. Preserve incomplete work
   explicitly and stop without accepting an unchecked suffix or
   silently replaying after a bad result, timeout, overrun or stop.
   Use a fresh shift after reset; do not claim crash durability.
4. Independently regenerate the host interleaving result. Use the same
   inputs for original, V, rejected X, W, rejected downgrade and operator
   restore. Include both arrival orders on queues that change and queues
   that do not, plus the exact Seed 76 trace as a compatibility case.
   Preserve the reviewed workload envelope; do not turn a five-report
   job into a four-report job by deleting a conflict or repeat.
5. Freeze the guest, workload and independent score before fresh inputs.
   Require exact per-index decision, admission, final-state and ordered
   notice parity against the unchanged monitor. Include controls where
   appending in completion order is observably wrong. Record job lateness,
   visible lateness and host timings separately. For a positive result,
   show an actual improvement visible to review without any regression
   in the stated per-job deadline measure or the review deadline measure.
   Do not count a faster private computation hidden behind an earlier
   gap as operator benefit. An honest null result is evidence too.

## Arrival-order control, not a scored guest result

For queue row 1,1,4,1, let both observations open an incident. In a
host simulation that releases only contiguous verified results, moving
B first changes its computation finish from 2 to 1. If B arrived first,
its review time also moves from 2 to 1. If A arrived first, B is held
until 2 in both schedules. Require both cases, including the null case.
An exploratory assertion inverted B's arrival index and failed. Do not
count that draft as a passed test. The release rule is the maximum of
all completion positions through the observation's own arrival index,
independently cross-checked against a pending set and FIFO release.

## Score fixed before the draw

Use 28 shifts per phase: rows 1141, 1142 and 1121 with both group
orders and all four cost/cost+1 combinations, two 1251 orders, the
unaltered eight-report compatibility case at 4387 and the 4487
stale/transition case. Draw two distinct starting run numbers 00–98
after both approvals. Only the identifiers vary. Do not count these as
new scheduling rows. Replay identical data in all six phases.

One verified report is one unit. Each queue's deadline applies to its
last computation, each of its released decisions and each of its
notices. Score positive excess separately for these three populations.
Require each summed loss to decrease strictly at each promotion with
zero individual increases in that measure. An on-time report can still
move later. Also require exact restoration of all original release
positions, and unchanged positions after each refusal. Measure host
time from key injection to visible step status, excluding time waiting
for the next key. No real-time or durability claim. Keep all fault
and stop controls outside the ordinary score.
