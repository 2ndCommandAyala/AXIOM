# Seed 95 · run a few reports, not the rest of the shift

**Space still runs one.** At a verified position with three or more
reports left, B offers a count. Read it before pressing Y. The kernel
can issue at most that many additional grants, never more than four.
The proposer can influence order but cannot add credit, confirm a run
or move into acceptance. The permission is local to this boot.

## Try a run

Use the [five-drive keyboard launcher](DEMO92.md) after building. Change
only the read-only floppy argument from `build/outside92.img` to
`build/run95.img`. Check **SEED 95**. Wait for each prompt and release
each key. Never use real disks or live inputs.

1. Select **1**, then **Y** for dispatch. Press **D** and type
   `4387010020091109301020102010011030110`. Enter runs one report.
2. **B** offers four more. Try Esc to cancel before confirming; Y
   by itself does not start a run. Press B again and read the offer.
3. Press **Y** once. The supervisor returns to single stepping at five
   completed positions. In this example the first input belongs to job
   B and is still waiting, so the visible prefix is empty. This is not
   evidence that no work ran. Check the units counter.
4. Press **B** again. The new offer is three, not four. Y completes
   the eight reports and stops at inspection. No acceptance or delivery
   follows. Compare with seven separate Space presses after Enter on
   a fresh set. The limited route took four keys after Enter.

## Take back control

On a fresh set choose dispatch, then W and Y to check and activate the
learned policy. Press D, type `2371010021002100100910100`, then Enter.
The five inputs include a repeated observation and a conflict. Both
use a worker grant. B offers four more. P at the offer cancels and
pauses. If you choose Y instead, P during the run requests a pause at
the next verified boundary, **not immediate preemption**. A human
keypress can arrive after the run ends; do not infer a pause from
the keypress alone. Look for PAUSED and check the work counter.

The supervisor drops unused credit and the policy at pause. Follow the
[withdrawal and re-proposal procedure](DEMO94.md). Neither continuation
choice runs work. Use a fresh Space or a new offer and confirmation.
A manual remainder can delay visibility. Use F10 to halt instead of
waiting for a resumable pause. [Stop limitations](DEMO93.md) still
apply: an issued command can finish and a running worker can require
its timer. Never automatically retry an unresolved intent or treat
a stopped session as a negative receipt.

## Reproduction

Use the [Linux and QEMU prerequisites](DEMO86.md) and the extra IDE
controller from Seed 92. Keep Python assertions enabled. From the root:

    make -j1 run95
    python3 -I workflows/window/audit95.py evidence/rehearsal/run95.jsonl

The first command builds and boots the ordinary image on synthetic
disposable storage and scores the fresh recording. The second independently
checks the published recording against the built references. The scorer
reconstructs order, action, review position, work sectors, credit, timer
arms and halt receipts. A matching hash alone does not establish these
properties. The [trial](TRIAL95.md) separates timing observations from
the fixed key counts. Timing, labels and the resulting hashes can differ.

This measures operator keys, not seconds saved. It neither promotes the
model nor establishes hardware safety. The guest does not control the
host, transport notices or establish that restored disks are the latest.
A joint rollback of all five volumes can still repeat acceptance.
