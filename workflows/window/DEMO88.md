# Seed 88 · review critical reports no later than the original schedule

A model may propose reversing two queues. It cannot declare which inputs
are critical or relax the kernel's checks. The kernel compares the
position at which the whole prefix through each report becomes visible.
It uses the input signal before knowing the worker's result.

- If the proposed order increases positive lateness for any report,
  use the original order for that shift.
- If the signal is critical, **any** later review also forces the
  original order, even inside the deadline. This applies to repeats,
  stale observations and conflicting reports too.
- Use the first violating report. No switch of model, no retry and
  no write or new acceptance on an invalid history.

## What changed

In the case below, the new guard rejects the swap at report 5. A57C
opens at step 6, not 7, even though both are before its deadline of 8.
The action is unchanged. A step here is one completed report, not time
on a clock. The same check runs when the guest reconstructs saved work.

| 16 shifts per sample | Changes allowed / blocked | Late notices | Total notice lateness | Critical reports seen later |
|---|---:|---:|---:|---:|
| Original draw, broad | 0 / 0 | 38 → 38 → 38 | 157 → 157 → 157 | 0 → 0 |
| Original draw, requested | 10 / 6 | 12 → 8 → 8 | 38 → 27 → 27 | 1 → 0 |
| Fresh draw, broad | 0 / 0 | 44 → 44 → 44 | 169 → 169 → 169 | 0 → 0 |
| Fresh draw, requested | 9 / 7 | 12 → 8 → 8 | 34 → 17 → 20 | 2 → 0 |

Changes count the new guard only. The three values are original order,
model under the old guard, then model under the new guard. The last
column compares the two guards against original order. Total lateness
adds only steps past the deadline, with no credit for early finishes.

Neither broad sample benefited. In both samples conditioned on a model
request, two noncritical notices still appeared later within deadline.
On the fresh one the added protection cost three steps of aggregate
notice lateness compared with the old guard. This is a measured trade,
not evidence that the model beats a simple alternative or saves real
time. All workloads are synthetic. Acceptance is local to test storage.

[Original replay](../../evidence/rehearsal/fixed88.jsonl) · [Fresh comparison: old](../../evidence/rehearsal/prior88.jsonl)
· [Fresh comparison: new](../../evidence/rehearsal/new88.jsonl) · [Recovery checks](../../evidence/rehearsal/boundary88.jsonl)

## Try the case that exposed the difference

Use the [disposable QEMU launcher](DEMO86.md) with just two changes:
run `make build/critical88.img` and use `build/critical88.img` in the
read-only floppy argument. Do not attach any real data or hardware.
The selector now says Seed 88. Choose **1**, confirm with **Y**, then
press **W**. After reading the independent checks, approve with **Y**.
Press **D**, enter the following digits and press **Enter**:

    3386016210551056016210572163116630581

These encode 3386, lab 0 and the eight reports in requested14. Press
**Space** seven times to finish the other reports. Check the guard's
first declined position and the line for A57C. Compare with the same
procedure on the previous medium using new blank disks. **F10** stops.
Stopping, rebooting and accepting locally are separate operations.
No notice is sent.

## Reproduce

Use the same toolchain as [Seed 86](DEMO86.md) including SeaBIOS
diagnostics and the pinned SQLite policy library. Run from the repository
root with Python assertions enabled. The trial can take several minutes.

    make -j1 ready88
    make -j2 critical88

Use `-j1` instead of `-j2` to run the checks serially. This reuses the
two frozen input sets with new disposable labels; it does not redraw.
The earlier guest is unchanged. The original [Seed 87 run](DEMO87.md)
is the recorded reference on the first set. The fresh set runs on both
the prior and current guest, with original and learned dispatch on each.
Five controls in each run are separate from the score.

To audit the recordings without running QEMU:

    make build/triage.so
    e=evidence/rehearsal
    w=workflows/window
    python3 -I "$w/recovery88.py" "$e/boundary88.jsonl"
    python3 -I "$w/audit87.py" "$e/unseen87.jsonl"
    python3 -I "$w/audit88.py" "$e/fixed88.jsonl"
    python3 -I "$w/audit87.py" "$e/prior88.jsonl"
    python3 -I "$w/audit88.py" "$e/new88.jsonl"
    python3 -I "$w/compare88.py" "$e/inputs87.json" "$e/unseen87.jsonl" "$e/fixed88.jsonl"
    python3 -I "$w/compare88.py" "$e/inputs88.json" "$e/prior88.jsonl" "$e/new88.jsonl"

The audit uses the SQLite monitor and the original inputs. The live
driver also checks complete files, grant frames, write counters, visible
rows and code in memory. A recording cannot prove a physical write.
The active and previous roles share a wire layout, not an assurance
of compatibility: an old schedule the new guard would have declined
is refused, not upgraded. Keep the old image and media for inspection.

[Criteria](TRIAL88.md) · [Compiled rule](prefix88.c) · [Exhaustive test](domain88.py)
· [Original inputs](../../evidence/rehearsal/inputs87.json)
· [Fresh inputs](../../evidence/rehearsal/inputs88.json)
