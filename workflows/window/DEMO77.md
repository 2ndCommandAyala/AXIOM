# Who runs first?

**The model proposed the change. The kernel decided what was admissible.
The operator decided whether to use it.** These are three separate decisions.
This is a two-task experiment in x86-64 QEMU, not a general OS scheduler.

## Run it

From the repository root, with Linux, Python 3 (assertions enabled), GCC,
GNU binutils, Make, NASM, QEMU x86 and standard BIOS/VGA firmware:

    make constrain77
    qemu-system-x86_64 -machine pc,accel=tcg -cpu qemu64 -m 32M -nic none -monitor none -serial none -parallel none -vga std -boot a -no-reboot -drive file=build/constrain77.img,if=floppy,format=raw,readonly=on

Use a fresh disposable emulator without additional drives. The first
command runs the host comparison and keyboard tests. The second starts
the read-only guest for manual use. No network, host policy decisions,
language compiler or model service is needed at guest runtime.

1. Press **D**. Two restricted tasks finish in the original order **AB**.
2. Press **V** to ask the model for a complete policy. The guest checks
   it. Press **Esc** to discard it or **Y** to activate it after review.
   After activation, **D** now produces **BA**.
3. Press **C**. A replacement improves the total score but risks making
   one job later. The guest refuses it. **D** still gives **BA**.
4. Try **M** (invalid value), **S** (short result) or **T** (unresponsive
   proposer). None may replace the active policy. **F** exercises the
   row whose unsafe change was refused; **AB** is retained for that row.
5. Press **F4** to restore the baseline, then **D** for **AB**. No
   model call is required. **F10** stops at the console. Cold boot
   always starts at AB. A busy proposer is bounded by the task timer,
   not by an asynchronous keyboard interrupt.

## Why the apparently better result failed

On the held-out 512 queues the model reduced nominal misses from 352
to 318. A one-entry replacement would have reduced that to 317.
Both jobs on that row take four units. A is due at eight and B at
seven. Running B first meets both deadlines if both estimates are
exact. Add one unit to either job and A finishes at nine instead of
finishing on time. The kernel rejects the *entire* replacement, not just
the bad entry. It does not ask the model to certify itself.

Across the held-out half, earliest deadline first missed 308 and
shortest job first missed 312, but increased individual lateness in
364 and 480 timing cases respectively. The learned policy changed 34
orders on this half and 30 on the training half (352 to 322 misses).
No increase occurred over the 4,096 modeled timing cases. This is not
evidence that the model is superior to every safe heuristic.

## What actually ran

- [Signed-off protocol](TRIAL77.md) and [hypothesis](HYPOTHESIS.md).
  [Training](learn77.py) uses 512 synthetic examples. The topology is
  fixed in the guest; [packing](pack77.py) extracts three learned thresholds
  from the [frozen tree](tree77.json), never model-supplied code.
- The [guest](../../x64/constrain77.inc) runs that tree at ring 3 and
  receives 1,024 order bytes. The supervisor captures a copy, removes
  user mappings, erases the task frames, checks all orders independently
  of the model, and checks again before adoption. The [checker](gate77.c)
  receives only the order bytes and their length. It derives all costs
  and deadlines itself. A passing table grants no authority to activate.
- The [host comparison](prove77.py) checks scores, all single-row choices
  and bad proposals. The [guest test](../../x64/constrain77_test.py)
  inspects the full protected tables, page permissions, actual user
  return frames, counters, keyboard output and teardown. The two live
  workloads are (1,1,4,1) and (4,4,8,7). Neither job reports which order
  was selected. [Recorded simulation](../../evidence/rehearsal/dispatch77.jsonl).
- The duration model is synthetic; the two tasks return distinct
  markers, not measured work of those durations. Only two input rows
  were dispatched in the guest. Offline training, a fixed interface,
  trusted boot image, keyboard and checker, and a single emulator
  configuration are substantial limits. A previously unknown safe
  improvement, measured useful work and operation on hardware are open.
  No migration, autonomous installation or real-device authority.
