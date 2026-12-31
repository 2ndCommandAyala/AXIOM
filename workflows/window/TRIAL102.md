# Seed 102 · explain proposal stops and measure a smaller operating path

Baseline: [Seed 101](DEMO101.md). No promotion, migration or new authority.
The candidate must improve the **same** isolated experiment, not benefit
from different input data, a longer budget or an omitted verification.

## Prior observations, not a reliability estimate

Three development evaluations stopped unexpectedly. The generic screen
cannot tell a delivered timer interrupt from a pending interrupt at a
normal return or an invalid elapsed count. The last task's vector and
tick field survive on the role's data page, not the proposal's intended
position or cumulative cost. Do not impute the cause of a missing trace.

On the corrected prior image, four additional cold controls used the
same 5-volume rig, no grants of work and no disk writes. The immediate
field readings were:

| Input | Arm | Return vector | Pending flag | Latched ticks |
| --- | ---: | ---: | ---: | ---: |
| F1, bad value | 6 | 32 | 0 | 607 |
| F2, recursion | 6 | 32 | 0 | 763 |
| F3, bad source | 4 | 32 | 0 | 1751 |
| F5, forced stall | 23 | 40 | 0 | 59947 |

F5 forces expiry at position 18. The timer fired; its late latch is
**not** an admitted measurement. A zero pending bit does not rule out
a timer delivery. Do not claim a VM failure reason finer than the
return channel can establish.

## Feasibility only

    make -j1 ready101
    cc -std=c11 -O2 -Wall -Wextra -Werror -shared -fPIC lisp/vm.c workflows/window/gate79.c -o build/local101.so
    python3 -B workflows/window/preflight102.py

The unchanged host C evaluator reads only a 4-byte header, 82 bytes of
code and one scalar per view. Eight overlapping views, 96 bytes apart,
fit one 4 KiB read-only input page because the string counts are zero.
The last scalar ends at byte 3751 (zero based). Any program longer than
92 bytes, nonzero count or invalid base is out of scope. This layout
is unsuitable for the compiler, which **must** remain separate.

The host-only probe returned the same 161 and 248 reversals as all
seven full prior tables. The C gate returned 0 and 17. Both an invalid
value and a missing result at each of eight positions discarded the
group (16 controls). This is not a guest implementation, isolation
test, wall-clock saving, or a safe change of authority.

## Freeze before measuring

* Keep the prior image and ordinary clock. Explain completion, explicit
  cancellation, F9, F10, invalid return, delivered timer, pending timer
  and invalid tick count without disclosing untrusted task data. Mark
  stage, exact row or a conservative group range, and supervisor
  counters. Avoid inferred precision. Show what is erased on withdrawal,
  halt and reboot. No new storage writes or extra approvals.
* Compare the original one-row case against eight per timer grant on
  the same two sources. Rebuild the compiler, check every translation,
  clear VM state between rows, return only a bounded complete group
  and discard the whole proposal on failure. Do not move the gate or
  caller identity into the task. No installed proposal from a stale Y.
  No priority, clock or 59,659-tick budget changes. F9 and F10 must
  be sampled at least every group and stop before another grant once
  captured. Show max observed stop cost separately from launch count.
* Check 128 groups, all 1,024 outputs and all safety cases per table,
  row-17 rejection, fresh activation, fallback, recovery and the
  original visible notices on the gain and both vetoes. Force failures
  early, in the middle and late. Include unexpected refusals in the
  denominator. Preserve the preflight's no-value and out-of-range
  controls at each of the eight offsets.
* Before sampling, fix a paired alternating schedule of eight complete
  builds per path (four per source) and run it once on the same host
  without competing project builds. Disclose failures and clock
  dependence. Do not claim improvement from launch count alone.
  Require all functional checks, no unexpected failures, at most
  133 total launches per grouped proposal, and a lower median elapsed
  build-plus-evaluation time for **both** sources. A pass qualifies only
  the measured path, not deployment, default promotion or a reliability
  guarantee. No easing the stop, repair or independent review gates.
