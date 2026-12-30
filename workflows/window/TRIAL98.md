# Seed 98 · can the operator compare two sealed histories locally?

The recovered current policy is original. It is not evidence of which
order ran. A learned request is not evidence that it was honored, or
that a direct rule could not do as well. Require a comparison inside
the guest before treating two sealed shifts as a usable policy history.

## Baseline from the unchanged Seed 97 image

[Read-only probe](../../x64/inspect98.py) · [Captured rows](../../evidence/rehearsal/read98.jsonl)
· [Offline comparison](history98.py).

    make -j1 ready97
    python3 -B x64/inspect98.py > build/read98.jsonl
    python3 -I workflows/window/history98.py build/read98.jsonl
    python3 -I workflows/window/history98.py evidence/rehearsal/read98.jsonl

Recreate the previously observed public synthetic end states, matching
all five disk digests before boot. Open review on shifts 1 and 2 for
each pair. All eight showed the current original policy, the local
receipt and reports of one shift. C, R, Y and Space did not compare
the histories, write any disk or run a task. In second review the
supervisor retained the exact first reservation. It was not a command.

The independent monitor matched all eight histories. For each emitted
notice, measure completed reports when visible minus that job's
deadline, floored at zero. Use release after resequencing, not the
worker's own completion time. A notice at the deadline is on time.
Count generated notices, number late and sum of late units separately.

* Original to renewed: (3,2,3) to (3,1,1). Lower total.
* Withdrawn after one to original: (3,1,2) to (3,2,3). Higher total.
* Veto to withdrawal: different inputs. No comparison.
* Veto to veto: (2,1,1) twice. Equal, not a win.

Those are reused, selected examples, not a held-out sample. The
[direct rule comparison](TRIAL89.md) still applies. These controls
do not identify the particular proposer solely from the final order.

## Required guest experiment

* Restrict comparison to a deliberate local action on the second
  sealed history. Reconstruct and check both sets and the binding
  before disclosure. Change neither decision. No external relay,
  worker grant, proposal, automatic activation or new sector write.
  Show the shift and present policy separately from historical facts.
  Clear the comparison on role exit, failure and stop.
* Require matching input count, job parameters, deadlines, lab selector
  and every original job, sequence and signal in arrival order. A
  changed deadline, report, ordering of input or unmatched record must
  not receive a better/equal/worse verdict. Reject invalid journals;
  distinguish a valid noncomparison from corrupt media. Test identical
  visible notices arising from different input. No stale comparison
  after disagreement, restart, partial acceptance or cancellation.
* Show actual executed order, change point and veto where present,
  without guessing which adviser or operator caused them. Include
  both counts and total lateness. Check lower, higher and equal sums,
  a boundary exactly at deadline, no notices, maximum length, a
  nontrivial order where completion and visibility differ, and one
  with the same total but a different late count. Never label equality
  as an improvement. Preserve critical protection.
* Freeze cases, image and independent scoring before measurement.
  Run the existing pair, interruption, rollback and stop regressions.
  Include direct inspection after completing a pair on one machine.
  Require fresh signed and public archive results and separately
  report timing misses, output hashes and scope.
* A matching pair cannot prove freshness, attribution, security,
  production reliability or general scheduling advantage. No third
  shift, hardware, live delivery or migration is authorized by this test.

## Reachable tie with a different number late

[Search](tie98.py) · [Keyboard trial](../../x64/tieguest98.py)
· [Independent audit](tieaudit98.py) · [Recording](../../evidence/rehearsal/tie98.jsonl).

The four-report example 1142 with A00D B01F B02V A03D admits
withdrawal after the first position or renewal. The first shift used
order 2143 and released the two B notices at 2 and 4. The second used
2314, releasing both at 3. Both total two late units, but the first
has one late notice and the second has two. This fresh 97 guest trial
used one machine, two independent decisions and four guest resets.
Keep it separate from the earlier four-pair score. This demonstrates
the ambiguity of a single score, not native guest comparison.

    python3 -I workflows/window/tie98.py
    python3 -B x64/tieguest98.py > build/tie98.jsonl
    python3 -I workflows/window/tieaudit98.py build/tie98.jsonl
    python3 -I workflows/window/tieaudit98.py evidence/rehearsal/tie98.jsonl

## Frozen operating matrix

[New comparisons](../../x64/history98_test.py) · [Offline reconstruction](audit98.py)
· [Integrated keyboard pair](../../x64/keyboard98.py) · [Pair audit](keyboard_audit98.py).

One fresh suite and a separate clean-archive replay. Compare with C
in sealed second review only. Require six exact comparisons: lower,
higher, veto equality, different-count equality, no notices and ten
notices. Eight mismatches must withhold metrics, including a different
input that generated the same notices. Compare every visible character
to an independently reconstructed input, order and SQLite notice list.
Check refresh, Esc, irrelevant keys and F10. No grants or writes.
In a separate guest enter the four-report tie twice. Require the result
before leaving via F9 and fresh F8. Confirm that neither the comparison
nor permission to reopen it follows to first review.

Seven changes to disposable media only, with no concurrent guest I/O:
first or second work, first or second reservation, partial review,
a different consistent predecessor and a different consistent second
history. Require refusal on request, refresh or close. No stale view.
The five other roles, an open offer and a partial review must not
compare. Snapshots are not continuously monitored.

Repeat the [two-shift matrix](TRIAL97.md) including all nine
interruptions, plus the earlier timing and withdrawal suite. Existing
scorers remain unchanged. Their Seed 98 counterparts differ only in
image names and pins. Require verified worker, review, repair, mixed
halt and menu overlaps separately in both runs. Count late samples
separately, never retry to erase a miss. Keep the repeat after rollback.
