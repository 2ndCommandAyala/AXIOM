# Seed 94 · pause, then choose who controls the next report

P now revokes the learned policy **between verified reports**. It does
not stop an issued disk command or preempt a running worker. F10 still
halts the role, with the [earlier limitations](DEMO93.md). The same
journal, task programs, checkpoint and review permissions remain in use.

## Try it with a keyboard

Use the [five disposable disk launcher](DEMO92.md) after building.
Change only the read-only floppy argument from `build/outside92.img`
to `build/pause94.img`. No real media or network. Check **SEED 94**.
Wait for each prompt and release each key.

1. Select **1**, **Y** for dispatch. Press **W**, inspect the policy
   prompt, then **Y**. Press **D** and type `12510100210100091`.
   This is header 1251, normal worker mode and B00C, B01V, A09F.
2. Press **Enter**. B00C opens an incident at unit 1. Press **P**.
   The first report stays on screen. No active policy or grant remains.
   Space, Enter or Y alone cannot do the next job.
3. **Withdraw:** press **F4**. Inspect the warning. Esc cancels the
   choice and leaves the shift paused. **F4**, then **Y** selects the
   original A-first order for unfinished work. Nothing runs yet.
4. Press **Space** once. A09F is computed but cannot be displayed
   ahead of B01V. Press **Space** again. B01V reports recovery and
   A09F reports opening, both visible at unit 3. No worker ran twice.
5. On another fresh set repeat steps 1–2. Instead of F4, press
   **W**, then **Y** to propose and check the policy again. Use
   **R**, **Y** to resume the checked order and two separate Space
   presses to finish. B01V is now visible at unit 2, one unit earlier.
   To compare with the original order from the beginning, omit W and
   Y after entering dispatch and do not pause.

The distinction matters: **rollback can postpone a report even though
it never repeats a worker.** In these runs the uninterrupted original
order was A–B–B, the learned order B–B–A, and withdrawal after one B
gave B–A–B. These units measure ordering, not seconds.

## Restart and refusal

Pause and the selected continuation live in memory. **The first new
intent**, not a confirmation key, records a manual switch. After a
restart the journal is locked. Before the switch is written it is
still possible to propose again. Once on disk the manual boundary
is retained and remaining work requires F4 and fresh confirmation.
A proposal never grants a worker, repairs storage or approves review.
Do not retry a refused set or an unresolved intent. An old complete
set can still look valid if all five volumes are rolled back together.

## Reproduce and audit

Use the [Linux and QEMU prerequisites](DEMO86.md) plus the extra
ISA IDE controller from [Seed 92](DEMO92.md). Keep Python assertions
enabled. From the root of a clean checkout:

    make -j1 pause94
    python3 -I workflows/window/audit94.py evidence/rehearsal/pause94.jsonl

The first command builds, enumerates queue shapes on the host, runs
fresh guests and checks their recording. The second audits the
[archived observations](../../evidence/rehearsal/pause94.jsonl).
[Protocol](TRIAL94.md) · [Pause implementation](../../x64/pause94.inc)
· [Independent audit](audit94.py). Run `python3 -B x64/baseline94.py`
after building to reproduce the missing pause on Seed 93.

The host enumeration considers all 912 shapes and 6,716 interior
pause points, not just learned choices. In 1,775 cases at least one
report would be later than under uninterrupted B-first execution.
This is not a frequency estimate for live workloads. Guest results
use fixed synthetic fixtures. No actual notification is sent.

## Recorded outcome

125 cold boots on the same image. Eleven completed shifts covered 34
report positions with no skipped or repeated worker. A repeated input
still consumed a position; the conflicting observation was refused.
Nine negative controls added nine first grants. All five changes to
temporary disks caused refusal without another grant or write. F10
stopped the other four controls. The earlier stop suite on this image
also stopped all 20 queued actions. Twelve submissions overlapped writes
and two overlapped timer-bounded user execution. No additional verified
sector followed the post-input sample in those twelve trials.

After withdrawal, both summaries matched and the operator accepted the
result locally once. Reopening with the reservation intact prevented
another acceptance. Rewinding all five volumes still allowed a repeat.
No hardware, real accounts or production workflows participated.
