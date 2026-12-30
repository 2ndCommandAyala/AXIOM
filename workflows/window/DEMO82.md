# Seed 82 · recover work without restoring permission

A model can change which report the kernel runs first. It cannot make
a result appear ahead of an unchecked arrival, decide that storage
is consistent, or carry its permission through a reboot.

## Reproduce

Use Linux, GNU Make and binutils, GCC, NASM, Python 3 with SQLite and
assertions enabled, QEMU x86 with standard BIOS and VGA firmware. From
the repository root:

    make -j1 recover82
    python3 -I workflows/window/audit82.py evidence/rehearsal/recover82.jsonl

The first command builds the images and host comparison library, boots
temporary guests and audits the new log. Allow several minutes. The
second checks the published observations without a VM. The script
reconstructs complete disk bytes and expected state from synthetic
inputs. A matching log is not proof of its origin or physical durability.

## Try the interrupted shift

Use only disposable emulation. Never attach an existing disk, physical
device, real records or credentials. The following optional example
creates two new temporary 1 MiB files. It starts the guest twice, using
the same files. Close the first QEMU window **after one verified step**.
The example discards both files when the second window closes.

    make build/recover82.img
    PYTHONPATH=workflows/window python3 -B - <<'PY'
    import subprocess,tempfile
    from pathlib import Path
    from record82 import IDS,ZERO
    with tempfile.TemporaryDirectory() as root:
        cmd=['qemu-system-x86_64','-machine','pc,accel=tcg','-cpu','qemu64',
             '-m','32M','-nic','none','-monitor','none','-serial','none',
             '-parallel','none','-vga','std','-boot','a','-no-reboot',
             '-drive','file=build/recover82.img,if=floppy,format=raw,readonly=on']
        for i,body in enumerate(ZERO):
            path=Path(root)/f'vol{i}.raw'
            with path.open('xb') as f: f.write(body)
            cmd+=['-drive',f'file={path},if=none,id=vol{i},format=raw,cache=writethrough',
                  '-device',f'ide-hd,drive=vol{i},bus=ide.{i},unit=0,serial={IDS[i]}']
        for boot in range(2): subprocess.run(cmd,check=True)
    PY

1. First boot: **V**, wait for the independent checks, then **Y**.
   Press **D**, type **1141000911002**, then **Enter**. A09F arrived
   before B00C. The learned choice ran B first. One grant has finished
   but no report or proposed notice is visible. Close the window here.
2. Second boot: inspect **LOCKED** with the original policy. **R**
   alone cannot resume the learned choice. Press **V**, review, **Y**,
   then **R**, review and **Y** again. Neither confirmation runs A.
   Press **Space** once. Both reports become reviewable at step 2,
   in arrival order. No second B grant was needed. A complete journal
   permits inspection only. **F10** stops; it does not power off QEMU.
3. Repeat from a fresh temporary pair with **W** instead of **V** and
   **12510100210100091** (B00C, B01V, A09F). After the first grant,
   restarting with W and resuming gives the second B report at step 2.
   Instead choose **F4**, read the warning and press **Y** to use the
   original AB preference for the remainder. Two separate Space presses
   finish A then B. That B review now occurs at 3. **Esc** cancels a
   pending recovery decision. Manual override is not a learned gain.

## What the journal establishes

Each grant uses a matching intent on both marked drives, followed by
a matching result on both. The supervisor rechecks the pair before
writing, flushes and reads back each sector, and checks again before
presenting a result. Recovery rebuilds the order, decisions, levels,
notice list and contiguous visible prefix. No saved model, timer,
instruction pointer, approval or worker page is restored. A historical
request is not a license to use it. A learned resume needs a newly
approved policy requesting that row, not necessarily the same model.
The [review guard](DEMO81.md) can still refuse that row for the shift.

An unmatched sector or inconsistent history means **MEDIA REFUSED**.
Matching intents without a result mean **UNCERTAIN**. No automatic
repair, retry or release. The last verified prefix is inspectable in
the uncertain case. A worker failure after intent is not equivalent to
an over-budget refusal before intent. The latter creates no new record;
repeating the request still hits the budget.

The four cut builds park after each sector of the second grant. These
are controlled QEMU interruptions, not physical power failures. One
incomplete sector is tested separately. Journal capacity is one shift
of at most ten reports. The comparison counts work units, not downtime
or storage latency. Both copies can be rolled back together: after new
approval an already completed grant ran again. These are consistency
checks, **not** authentication, freshness or exactly-once execution.
There is no delivery, real data, networking or migration authority.

[Criteria](TRIAL82.md) · [Trial](../../evidence/rehearsal/recover82.jsonl) · [Input format](DEMO80.md)
