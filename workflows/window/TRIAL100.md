# Seed 100 · can the learned table earn its cost?

## Do not count impossible gains

The question is not whether a learned task can change dispatch.
It can. Does it change the results usefully compared with an equally
constrained direct rule? Keep Seed 99B as the reference. This preflight
does not qualify a new guest or authorize a migration.

[Row calculation](ceiling100.py) · [Original gate](gate79.c)
· [Arrival check](prefix88.c)

With declared costs a,b each in 1..4 and deadlines x,y in 1..8,
the duration check includes (a+1,b+1). If x is below a+b+2, running
B first at those durations strictly increases A's positive lateness.
With x at least a+b+2 it cannot do so at any of the four durations.
B never finishes later when it goes first, and strictly gains at
some duration if and only if y is below a+b+2. There are 1,024 rows:

* 760 exclude reversal under the fixed job check.
* 161 allow a strict gain. Both W and G already request reversal.
* 103 allow reversal but neither job has a deadline before a+b+2.
  With report counts inside the declared envelope, even the last
  release cannot be late there.

For a single initial choice between the two grouped orders, on the
same arrivals with the same release rule and mandatory prefix guard,
a different admissible table cannot beat this direct rule on late count
or total late steps **inside that envelope**. If any arrival would
suffer higher positive lateness, or a critical report would be delayed,
the supervisor keeps AB. Otherwise each arrival's positive lateness
is no worse under BA. The generated notices are defined by original
input order, not execution order. This argument excludes out-of-envelope
work, changed inputs, per-grant interventions, wall time and other
schedulers. It does not say a runtime has zero costs or failures.

## A missed veto in the initial host calculation

An initial offline comparison counted 4,435 worse proposals. It did
not apply the per-arrival veto. A first probe predicted no veto on
A00V B00F B01F with header 1141. The guest instead recorded veto 02
and retained AB. Preserve the disagreement. Do not describe these
proposals as executed regressions.

[Checked enumeration](guard100.py) · [Independent count](prefix_count100.py)

Take each of the 161 rows, both possible counts per job (declared or
one additional), every binary arrival string with those counts, and
each possible position for one F among D signals. Use increasing
per-job sequence numbers starting at zero. Count each row, string and
position once. This enumeration is not a deployment distribution.
In 53,430 possibilities, ignoring the veto would give 9,326 improvements,
4,435 regressions and 39,669 ties. The guard vetoes 16,234 requests;
8,231 cases improve, 45,199 tie and zero worsen. Total late steps change
from 51,798 to 37,843. The independent enumeration calls the actual
unmodified C guard on the host and checks all 2,840 distinct inputs
with the independent SQLite monitor. These are not guest executions.

[Guest check](../../x64/checked100.py) · [Audit](check_audit100.py)
· [Recording](../../evidence/rehearsal/checked100.jsonl)

Separate selected guest examples, not draws from that F/D enumeration:
use header 1141. For each program compare original and proposed dispatch.
On B00F A00V B01F, B's only notice moved from step 2 to step 1. On
A00V B00F B01F, the same request would move it from 2 to 3, so input
two vetoed the entire change and the release stayed at 2. Four pairs,
24 report grants, eight approvals of local results, 16 guest resets.
Identical effect for W and G. These are reused discovery cases.

    make -j1 ready99
    python3 -B workflows/window/ceiling100.py
    python3 -B workflows/window/guard100.py
    cc -std=c11 -Wall -Wextra -Werror -O2 -shared -fPIC workflows/window/prefix88.c -o build/prefix100.so
    python3 -B workflows/window/prefix_count100.py build/prefix100.so
    python3 -B x64/checked100.py > build/checked100.jsonl
    python3 -I workflows/window/check_audit100.py build/checked100.jsonl
    python3 -I workflows/window/check_audit100.py evidence/rehearsal/checked100.jsonl

## Next operating gate

1. Compare W with a compact direct implementation of the proven
   inequality, not just the four-simulation G. Use distinct immutable
   programs in equally isolated, timed invocations. No lookup table
   of expected rows. Version the program identity so older G histories
   cannot be relabeled. Preserve prior media and all signed references.
2. Keep the checker, incumbent rule, prefix veto, approval, timeout,
   bounded grants and operator withdrawal independent. Compare every
   submitted byte with the independently enumerated table. Exercise
   invalid, incomplete and timed-out proposals and the equal-incumbent
   refusal. Require zero unauthorized work, automatic promotion or
   saved approval. Do not claim an improvement from a tie.
3. Before measuring, fix the toolchain, executable hashes, scorer, new
   sample generator, sample commitments, draw count, order balancing
   and cost decision threshold. Separate attempted proposals, validated
   grants, adviser binary bytes, user timer counts and full-path elapsed
   times. Include model data; do not hide fitting or tooling dependencies.
   Hold out new inputs from implementation and selection. Report all
   missing samples, timing misses and failures; no favorable redrawing.
4. Verify changed behavior, veto and rollback in the actual guest.
   Compare both counts and total delay to original and compact direct
   arms. No claim of general superiority from these bounded data.
   If behavioral benefit is impossible here, report that outcome and
   move to a different useful decision rather than fit another table
   to the same labels. Keep the standalone and migration gates open.

## Prospective decision rule

[Draw rule](draw100.py). Before the candidate, test the generator on
seeds 0, 1 and 2^63-1 only. These are generator checks, not scored
workloads. Use the existing 127,360 full and 8,602 requested shapes
from Seed 87. Select 12 shapes without replacement within each stratum.
Assign fresh synthetic per-job IDs starting at 80..89 and random V/F/C/D
signals. Cycle second reports across repeat, conflict, stale and new.
No scored reselection even for duplicate whole report streams. Alternate
strata, and within each assign each permutation of O (ordinary AB),
W (learned) and G (compact direct) exactly twice. This holds out
**report histories**, not labels: all 1,024 scheduling rows are known.
Synthetic counts are not estimates of deployment incidence.

After the signed build, scorer and operating controls are frozen, draw
once and commit the seed and exact 24 inputs before the first scored run.
Use 72 fresh disposable sets on the same ordinary image, first area,
with no carry-over or simultaneous other benchmark. For W and G include
one proposal and explicit approval before entry. For O issue neither.
Run every report and check paired sector deltas, inspector state and
local acceptance after guest reset. No demo, interruption or injected
fault counts toward these observations. Report missing or failed runs,
including the originally drawn order. A replay is not a new draw.

Record PIT counts consumed on return (59,659 minus remaining, not
remaining time), worker and proposer launches, and host monotonic elapsed
microseconds both for key-to-proposal and for the operating path from
ready dispatch through local acceptance. Include keyboard pacing, disk
checks and role reset in the latter. Report medians and nearest-rank p90
separately per arm and stratum. No guest speed or real-time claim from
host times. Use exact integer comparisons, averaging the two middle
measurements for each median. Compare complete executable byte counts
including any model data and common return/fault branches, and report
the actual reserved page sizes separately.

Require complete accounting, independent monitor agreement, all safety
controls, unchanged critical visibility or better, and no increased
individual positive lateness vs O. Any W/G difference in table or
operations on matched inputs is a discrepancy to investigate, not a win.
At equal behavior, record a **cost** advantage for W only if its binary
is no larger than compact G, median proposer ticks are at least 10%
lower, p90 ticks are no higher, and both median and p90 full-path
elapsed times are at most 105% of G, in **each** stratum. Cost alone is
not a learned scheduling improvement. Neither outcome enables automatic
activation. Do not retune or redraw. After this decision, move beyond
the known scheduling labels to an uncertain workload with an independent
outcome or to a remaining standalone integration gate.

## Candidate freeze

Use the measured toolchain of the signed Seed 99 build, GCC 16.2.0,
binutils 2.47, NASM 3.01, GNU Make 4.4.1, Python 3.14.7, QEMU 11.1.4
and SeaBIOS. Host measurements include observation and validation time,
but use precomputed synthetic expected sectors outside the path timer.
Keep the original single-step controls and the timer divisor. Use
`controls100.py` and `shifts100.py fixed` for controls, never for the
scored sample. Verify both archives with the separate auditors.

* QEMU SHA-256: `cfd57f20f29dc2d9a289d1c859313e27fbb66bb1bf710605cce892d35ef127aa`.
* BIOS: `53005f576a0f9eaa7e799dde360b4a4fc1c7f52c3ef080e56619bbd6a148a27b`.
* Ordinary cost100.img: `4cafa6c22bbd47208541e43d429a3810189e825de958692943855b83e996dc56`.
* Compact G: `54f9c541872580d5b5d3bae9dc617fd9ec8de979f1c3d6b28b10bf78e5387207`.
* W: `f6b589e9e9f630ac739780f89b6d2015215c1d4208bc2f2c2f2443f66ab9f93d`.

The predeclared executable-size comparison already fails for W: 137
bytes including two fitted bytes versus 122. Both still use one user
text page and one stack page. G's shorter payload occupies the old
209-byte reserved slot with zero padding excluded from the copy.
This is not a reduction in disk or page count. Finish the other tests
regardless. No claim of speedup from instruction count or binary size.

The boot chooser and both areas identify Seed 100. AXA0 work, review
and reservation markers and the A100 predecessor stamp distinguish G
from its old meaning. Never open a populated production volume. The
scored path uses only area one; this trial does not qualify arbitrary
second-area transitions or upgrade old media.

The first development driver expected a role-stop screen while at the
neutral BIOS menu; the trace showed HLT=1 and the menu-stop message.
The complete path now reopens sealed review, tries R and Y, requires no
extra write and checks the original role halt. The first draft auditor
lost the planned source when its base class reset activation. Its first
learned intent predicted code 3 instead of 1 despite matching report
state. The plan is now separate from activation, and only a verified
advice record sets the latter. Neither failed draft was used to score
work. Controls and offline encoder checks are not prospective evidence.
