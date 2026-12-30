# Seed 79 · who can undo an earlier improvement?

A second model can beat the current score while making one job worse.
The supervisor has to say no. Conversely, an operator must be free to
restore the original even when a model is not allowed to do that.

## Try it

Use Linux, Python 3 with assertions, Make, GCC, GNU binutils, NASM, QEMU
x86 and BIOS/VGA firmware. From the project root:

    make replace79
    python3 -I workflows/window/audit79.py evidence/rehearsal/replace79.jsonl

Make checks the native predicate and runs a fresh trial. The second
command independently recounts the saved trial, not the fresh data.
For manual use, boot the image read-only. No network or additional disk:

    qemu-system-x86_64 -machine pc,accel=tcg -cpu qemu64 -m 32M -nic none -monitor none -serial none -parallel none -vga std -boot a -no-reboot -drive file=build/replace79.img,if=floppy,format=raw,readonly=on

1. Press **V**. Compare the original 0000 with 0064 proposed BA rows.
   These are decimal counts, not predictions of speed. Press **Y**.
2. Press **O**. The guest refuses the original order as a model proposal.
   **X** offers a lower overall lateness score but drops one earlier gain.
   It too is refused. Neither button changes the running table.
3. Press **D**, type **1251001534**, press **Enter**. This gives costs
   1 and 2, deadlines 5 and 1, no extra work and starting values 15 and
   34. The first model runs AB. B finishes at block 3, two blocks late.
4. Press **W**, check the proposed 0161 rows, then **Y**. Repeat step 3.
   The second model runs BA. B is still late, now by just one block.
   Both sums must match the previous run. **V** now requests a downgrade;
   **W** offers a tie. Both fail. **F4** restores 0000 without either
   model. Compare **D**, **1141001534**, **Enter** under each policy:
   both models save B's deadline here; restore gives that gain up.
5. On a separate run, approve W and enter **1251201534**. B finishes;
   A needs a second extra block. The guest keeps B's result and the
   verified part of A, withdraws the policy and blocks further work.
   **N** acknowledges without repeating anything. **F10** stops; use
   a cold boot to start again. **Esc** cancels review. **C**, **M**,
   **S** and **T** are the earlier unsafe, malformed, short and stalled
   proposer controls.

## What changed

The first decision tree was fitted to protect A and save a nominal
deadline for B. The second was fitted to protect A and reduce B's
lateness in at least one allowed timing case. Both use the same inputs,
even training rows and tree-fitting algorithm. The second tree has
two learned thresholds. Training is offline. Both inferences run in a
disposable ring-3 task on the guest. O and X are deliberate test inputs,
not further trained models.

The supervisor checks the returned table after removing proposer access.
For all 1,024 queue rows and all four duration combinations, neither job
may be later than under AB **or** the running table. At least one job
must be strictly earlier in lateness terms somewhere. The supervisor
repeats the check on Y. F4 does not ask the model or compare scores.
A lower total alone never grants review.

Across the whole finite model, lateness is 10,360 blocks for AB, 9,730
for V and 9,295 for W. X would score 9,303 but worsens row 893 (one-based:
4, 2, 8, 5) relative to V. On the old AB-only predicate both O and X
pass. The new checker refused them while V was active. The independent
host check also compared every single-row flip against all three
incumbents: 3,072 comparisons. These are not 3,072 guest boots.

## Recorded guest work

Each phase used identical readings on 32 pairs: eight selected queue
shapes, each with four duration combinations. Readings were drawn after
approval; queue shapes are not unseen model inputs.

| Running policy | Misses | Total lateness (blocks) | Median host observation (ms) |
| --- | ---: | ---: | ---: |
| Original | 29 | 64 | 16.492 |
| First approved | 25 | 48 | 17.522 |
| After refused changes | 25 | 48 | 20.053 |
| Second approved | 19 | 28 | 21.298 |
| After downgrade, tie and proposer timeout | 19 | 28 | 18.710 |
| Operator restore | 29 | 64 | 18.231 |

All six phases finished the same 160 blocks apiece. No individual
lateness increased at either promotion. The failure exercise verified
four more blocks before withdrawal, not a successful pair. The six
boots include five controls and a single scored shift. Host timing
includes observation overhead; there is no demonstrated speedup.

This is a bounded scheduling result, not evidence that arbitrary learned
code is safe. Both jobs compute synthetic sums. The guest does not keep
its policy or results across power loss. No real data, physical hardware,
network or production automation was tested. See [contract](TRIAL79.md),
[previous workload](DEMO78.md) and [records](../../evidence/rehearsal/replace79.jsonl).
