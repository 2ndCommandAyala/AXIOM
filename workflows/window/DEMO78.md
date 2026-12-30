# Seed 78 · give the model work it has not seen

**Can a policy change improve dispatch on later inputs without taking
control of the constraints?** The model proposes an order, never the
answers. Each job now computes a sum of squared synthetic readings.
The supervisor checks each result independently. No model code runs
while either job is working.

## Run or inspect

On Linux with Python 3 (assertions enabled), Make, NASM, GCC, GNU
binutils, QEMU x86 and standard BIOS/VGA firmware, from the project root:

    make bounded78
    python3 -I workflows/window/audit_bounded78.py evidence/rehearsal/bounded78.jsonl

The first command builds and exercises a fresh workload in QEMU. The
second audits the saved trial. The desktop image built as a test helper
is not loaded into this guest. No host compiler or model service is
needed while operating the guest. For manual use, boot only the read-only
floppy in an isolated emulator:

    qemu-system-x86_64 -machine pc,accel=tcg -cpu qemu64 -m 32M -nic none -monitor none -serial none -parallel none -vga std -boot a -no-reboot -drive file=build/bounded78.img,if=floppy,format=raw,readonly=on

1. Press **V**, review the independently checked proposal, then **Y**.
   **Esc** cancels. No pending proposal is needed to run the original.
2. Press **D**, type **1141001534**, then **Enter**. The first two
   digits give nominal costs (1–4 blocks), the next two deadlines (1–8),
   then one extra-work field per task, then two two-digit starting values.
   For this example A and B each need one block. B is due after one block
   and A after four. The learned order is BA. The verified sums in hex
   are 000271E0 and 000485E0. Only the completion order changes.
3. Try **C**, a better-scoring but unsafe replacement. It fails review.
   Repeat step 2. The incumbent still runs BA. **F4** restores the
   original; the same input now runs AB and misses B's deadline.
4. After **V**, **Y**, use **D**, **1141201534**, **Enter**. B completes.
   A needs a second extra block. The supervisor stops before granting it,
   records partial sums, withdraws the policy and will not run either
   task again on its own. **N** acknowledges; it does not replay work.
   Compare the last submitted digits, not a partially typed new entry.
5. **F10** halts; cold boot starts in the original policy. Work is
   volatile. This is not persistent recovery. A running task is bounded
   by its hardware timer; the keyboard is serviced between dispatches.

Extra-work fields: 0 nominal, 1 one legal extra, 2 request a second
extra. Values 3, 4 and 5 deliberately produce a wrong answer, fault or
timeout. Stop codes 1 through 4 correspond to those four failure modes
in order. A zero finish position means unfinished. Counts and sums
are hexadecimal. The model controls **none** of these fields.

## What is measured

The [same decision tree](tree77.json) and [independent kernel check](gate77.c)
from Seed 77 govern the new [work loop](../../x64/work78.inc). The
proposer runs in ring 3, produces a full table and loses its mappings
before review. For each valid input the supervisor dispatches a new
isolated user task per block. Each block squares and sums 64 consecutive
integers. The supervisor checks the independent closed form
64x(x+63)+85344 for starting value x. It counts only validated returns,
keeps both completion positions and records the timer arm, return
vector, input and answer. A second excess block never starts.

[Protocol](TRIAL78.md) · [Emulator driver](../../x64/bounded78_test.py) · [Shared checks](../../x64/work78_test.py) ·
[Recorded trial](../../evidence/rehearsal/bounded78.jsonl) · [Recount](audit_bounded78.py)

The driver supplies keyboard events and reads guest memory, not decisions
or task answers. After the first activation it draws the synthetic data.
All four comparisons use identical data. Four selected cost/deadline
rows cover a changed and unchanged order from each split; each is run
with all four allowed extra-work combinations. These are not previously
unknown feature vectors. The validator covers the whole finite domain.

- Original: 15 deadline misses across 32 jobs in 16 pairs.
- Approved: 11 misses, eight reordered pairs, no individual lateness
  increase. The same 104 blocks completed.
- After refusing the harmful replacement: 11 misses, same checked sums.
- After manual rollback: 15 misses, original order and sums.
- All eight injected failures (four types, each in the first and second
  position) withdrew the policy. Initial controls also covered malformed
  entries, cancellation, proposer loss, acknowledgment, halt and reboot.

The release runs two saved sets of readings and one fresh draw, with
the same counts for each. The 1,248 ordinary block results are actual
guest calculations. In all 24 induced failures the learned policy was
withdrawn. The first candidate reported completion before the final
result row was fully drawn. A clean-checkout display check failed after
the matching memory checks. The release draws status last; both the
original and affected inputs passed with the original assertions intact.
The original work78 target is diagnostic, not the release.

Deadlines
are in blocks, **not milliseconds**. Host median Enter-to-observation
times were 16.018, 16.027, 17.299 and 17.395 ms in phase order.
The per-dispatch emulated timer
counts include interrupt and instrumentation overhead. No physical-time
speedup, broad model advantage, or migration readiness follows. Inputs
and costs are synthetic; this is not yet a production workload.
