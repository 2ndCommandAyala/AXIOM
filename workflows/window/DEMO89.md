# Seed 89 · learned advice versus a direct rule

Does this workload need a learned policy? Compare two different
programs under the same constraints. **W** runs the frozen tree.
**G** simulates both orders for four possible duration pairs. It
proposes a reversal only when neither job's positive lateness increases
in any pair and some job gains in at least one pair. The operator can
also leave the original A-before-B order in place.

## What the guest actually did

**No scheduling advantage from learning was demonstrated.** Both proposed
the same 161 swaps in 1,024 entries. In all 32 replayed shifts they
agreed on every worker return, grant order, review step, incident
decision and proposed notice. Each arm processed 226 reports and
proposed 97 notices. The independent monitor agreed.

| 16 shifts per sample | Original order | Learned W | Direct G |
|---|---:|---:|---:|
| Broad: changed orders | 0 | 0 | 0 |
| Broad: late notices | 44 / 61 | 44 / 61 | 44 / 61 |
| Targeted: changed orders | 0 | 9 | 9 |
| Targeted: late notices | 12 / 36 | 8 / 36 | 8 / 36 |
| Targeted: total notice lateness | 34 | 20 | 20 |

There were seven vetoes per proposer on the targeted shifts. Notice
lateness counts completed reports past deadline, not wall time. The
targeted sample was selected for a W request. These are existing
synthetic workloads, not new evidence about typical incidence.

W used 137 bytes including its two thresholds; G used 209 bytes.
In this recording the median emulated timer counts over 32 scored
proposals per source were 756.5 and 1,064 respectively. These figures
cover specific implementations, not training, total system cost or
a real-time guarantee. The direct version simulates all four pairs;
a simplified inequality could be smaller. The known training rule
makes agreement unsurprising. See the [derivation](TRIAL89.md).

In two restart controls, work resumed with the other proposer only
after fresh approval and an explicit resume decision. An equivalent replacement
during a boot was refused for lack of a strict gain. All eight faulty
proposals left the incumbent and media unchanged. Restoring every copy
can still repeat work. This is not a production upgrade or migration.

## Try one helpful change and one refusal

Use the [offline disposable launcher](DEMO86.md#try-it-locally).
Replace both occurrences of `build/return86.img` with
`build/advice89.img`. Use fresh virtual media per example. Never
attach real storage. Follow these steps instead of the old key sequence:

1. Select **1** then **Y**. Press **W** or **G**. Check the source and
   161 proposed B-first rows. The original is still active. **Esc**
   discards the proposal. After another request, **Y** activates it
   only after the supervisor checks it again.
2. Press **D**, type `1141010020091`, press **Enter**, then **Space**.
   The critical B report is visible at step 1. Compare to no approval
   or an **F4** restore before D: it is then visible at step 2.
3. On fresh media repeat with `1141000921002`. Both proposers would
   move A's critical report later. The supervisor protects report 1
   and keeps the original order even after approval.
4. **F10** stops. **F9**, then **F8** at the question, ends the role
   and restarts the guest. Neither choice accepts a shift. A new
   review role must inspect and confirm a local acceptance. No network
   is present and no notices are sent.

For the controlled fault cases, stay at the idle dispatch screen after
approving one source. Challenge it with the other: W uses C, M, S, T;
G uses F1, F2, F3, F5. In order: unsafe entry, malformed value, short
return, timeout. Submitting the other ordinary proposal offers no strict
gain over the incumbent. None should replace it.

## Reproduce and inspect

Use the [Seed 86 prerequisites](DEMO86.md#reproduce-from-the-repository-root)
and leave Python assertions enabled. Run from the source root:

    make -j1 ready89
    make -j1 advice89

To check the recordings without starting QEMU:

    make build/triage.so
    e=evidence/rehearsal
    python3 -I workflows/window/equiv89.py
    python3 -I workflows/window/audit89.py "$e/authority89.jsonl" "$e/advice89.jsonl"

The live driver checks each proposal's return frame, revocation,
supervisor source marker, active and staged tables, every grant and
complete disposable disks. The kernel checks the returned executable
page's program bytes against the selected source before revoking access.
The scorer unpacks the policy bits, checks both against the direct
calculation and uses the unchanged Seed 88 worker and SQLite checker.
Only the case name is translated to the older checker's arm names.
The raw recording keeps the actual proposer. The journal records
requests, not program identity or reusable authorization.

[Trial](TRIAL89.md) · [Two programs](../../x64/advice89.asm)
· [Input file](../../evidence/rehearsal/inputs88.json)
· [Authority and recovery](../../evidence/rehearsal/authority89.jsonl)
· [Comparison](../../evidence/rehearsal/advice89.jsonl)
