# Seed 100 · is learning worth its cost here?

Neither adviser sees the incident reports. Each untrusted program
computes 1,024 proposed binary orders. W uses two fitted thresholds;
G uses maximum combined duration. The supervisor checks each proposal
twice before activation, against the original and current policies.
A separate check after input can veto the requested reversal.

## Try an improvement and a refusal

Build with `make -j1 ready100`. Follow the [five-volume launcher](DEMO92.md)
with `build/cost100.img` in place of `build/outside92.img`. Use a fresh
disposable set for **each** run. Do not use real devices, repurpose
existing media or mix formats. The G program on the [previous image](DEMO99.md)
had a different implementation. Use each version with its own records.

1. Check for **SEED 100**. Choose **1**, then **Y**. For ordinary dispatch
   do not request a policy. In a separate run use **W** or **G**, check
   the pending policy and confirm with **Y** before entering any reports.
   **Esc** cancels a pending proposal. **F4** after approval and before
   input restores the ordinary policy.
2. Press **D**. Enter `11410100100001011` for B00F A00V B01F and press
   **Enter**. Wait for completion of each report. Press **Space** twice,
   separately. Ordinary AB runs positions 2,1,3. W and G run 1,3,2.
   The B opening becomes visible at step 1 instead of step 2.
3. After completion use **F9**, **F8** to return through firmware.
   Choose **2**, **Y** to inspect. **R**, **Y** accepts locally; no data
   are sent. Return and reopen **2**, **Y**. R and Y cannot accept twice
   while the current records are intact. **F10** stops, not undo.
4. On another fresh set try `11410000010011011` for A00V B00F B01F.
   Reversing would delay the opening from 2 to 3. Either adviser still
   requests reversal, but the supervisor vetoes it at input 2. The
   ordinary order remains. These are selected controls, not new evidence
   of general benefit.

The work records, review pair and reservation have distinct AXA0
headers. The successor stamp is A100. The grant codes remain as
[previously described](DEMO99.md). Approval is never recovered from a
record. This first-area experiment does not qualify general second-area
recovery. Matching bytes cannot establish freshness after restoring all
copies together. Stop on inconsistent or uncertain media. Never infer
that a stopped action had no effect.

## Reproduce the evidence

Use the documented build tools and emulator. Keep assertions enabled.
Follow the [preflight](TRIAL100.md) for the old-image examples and
separate offline enumeration. The scored inputs are already committed.
Do not draw again. Run the two targets sequentially on an otherwise idle
emulator host. The first runs deliberate failures and fixed examples;
the second replays the 24 committed workloads under all three arms.

    make -j1 controls100
    make -j1 trial100
    python3 -I workflows/window/controls_audit100.py evidence/rehearsal/controls100.jsonl
    python3 -I workflows/window/score100.py fixed evidence/rehearsal/fixed100.jsonl
    python3 -I workflows/window/score100.py evidence/rehearsal/inputs100.json evidence/rehearsal/shifts100.jsonl

[Controls](../../evidence/rehearsal/controls100.jsonl) · [Fixed examples](../../evidence/rehearsal/fixed100.jsonl)
· [Inputs](../../evidence/rehearsal/inputs100.json) · [Operating records](../../evidence/rehearsal/shifts100.jsonl)

The pending and active tables are recorded in little-bit order: the
low bit of byte zero is the first row. The independent audit reconstructs
orders and checked sectors, decisions from the SQLite monitor and actual
notice release positions. Timing may change on replay. The path timer
includes test observations and paced keys; it is not a hardware latency
bound. W's training, both builds and the evidence harness still use host
tools. Neither activation nor a signed result grants delivery authority.

## Result: no measured advantage from learning

One draw of 24 synthetic shifts, signed before scoring. Twelve broadly
sampled shapes, twelve selected for a reversal request. All three arms
ran every shift on separate marked virtual disks. No replacements.
The sample is small and not representative of a live service.

| Sample and arm | Actual reversals | Vetoes | Notices | Late | Total late steps |
|---|---:|---:|---:|---:|---:|
| Broad, original | 0 | 0 | 42 | 28 | 95 |
| Broad, W | 0 | 1 | 42 | 28 | 95 |
| Broad, G | 0 | 1 | 42 | 28 | 95 |
| Requested, original | 0 | 0 | 36 | 15 | 46 |
| Requested, W | 5 | 7 | 36 | 11 | 31 |
| Requested, G | 5 | 7 | 36 | 11 | 31 |

These are per-arm results. Both advisers requested the same changes;
each broad sample had only one such request. The two groups must not
be pooled to estimate normal benefit. No increased positive lateness
of an individual report or delayed critical review. All 555 worker
returns agreed with their checked inputs and the independent monitor;
all 72 local approvals reopened closed. No real message was sent.

| Sample and arm | Proposer ticks | Proposal µs | Whole path µs |
|---|---:|---:|---:|
| Broad, original | — | — | 3363486.5 / 5594609 |
| Broad, W | 635.5 / 1141 | 15987 / 21776 | 3341844 / 4608151 |
| Broad, G | 973.5 / 1199 | 17447 / 21857 | 3074746 / 6459214 |
| Requested, original | — | — | 2394896 / 3495884 |
| Requested, W | 812 / 1246 | 16423 / 18215 | 2422583 / 3923623 |
| Requested, G | 711.5 / 1184 | 16788.5 / 20917 | 2825819.5 / 3727212 |

Median / nearest-rank p90, 12 per cell. W lost on executable size
(137 vs 122 bytes). It also missed the broad median whole-path gate
and the requested median and p90 tick and p90 whole-path gates.
Mixed timing differences do not establish a consistently faster arm.
Keep original dispatch as default. Do not promote the model or tune
again on these labels. See the [limits and failed development checks](TRIAL100.md).

The next integration question is whether the protected guest can
rebuild a proposed policy locally, validate it and discard it without
a host compiler in the operating path. This is a standalone dependency,
not another opportunity to claim a scheduling win on these labels.
