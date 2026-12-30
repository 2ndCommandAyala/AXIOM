# Seed 83 · who can accept a completed shift?

The model can change the order of work. It cannot accept a shift.
A separate review guest reconstructs the decisions and records a local
operator choice. Neither role sends anything.

## Reproduce the trial

Use Linux with GNU Make, GCC, GNU binutils, NASM, Python 3 with SQLite,
QEMU x86 and the standard BIOS and VGA firmware. Keep Python assertions
enabled. From the repository root:

    make -j1 accept83
    python3 -I workflows/window/audit83.py evidence/rehearsal/accept83.jsonl

The first command runs the host comparison, boots disposable guests
and audits a new log. Allow several minutes. The second reconstructs
the saved observations offline without booting a VM. Each run uses
fresh synthetic labels, so compare the decisions and counts, not the
hashes of two different runs. [Trial criteria](TRIAL83.md) ·
[Recorded observations](../../evidence/rehearsal/accept83.jsonl).

## See the separation

This optional graphical example uses **only** new temporary images.
Never substitute existing media, private records or actual devices.
From the project root, build with the command above, then run:

    PYTHONPATH=workflows/window python3 -B - <<'PY'
    from pathlib import Path
    from tempfile import TemporaryDirectory
    from subprocess import run
    import secrets
    from record83 import IDS,files
    with TemporaryDirectory() as root:
        tag=secrets.token_hex(4).upper()
        blank,_=files(tag,'gap','v',0)
        paths=[Path(root)/f'part{i}.raw' for i in range(4)]
        for p,b in zip(paths,blank):
            with p.open('xb') as f: f.write(b)
        for role in ('dispatch','accept','dispatch'):
            cmd=['qemu-system-x86_64','-machine','pc,accel=tcg','-cpu','qemu64',
                 '-m','32M','-nic','none','-monitor','none','-serial','none',
                 '-parallel','none','-vga','std','-boot','a','-no-reboot',
                 '-drive',f'file=build/{role}83.img,if=floppy,format=raw,readonly=on']
            for i,p in enumerate(paths):
                owner=(i>=2)==(role=='accept')
                mode='cache=writethrough' if owner else 'snapshot=on'
                cmd+=['-drive',f'file={p},if=none,id=d{i},format=raw,{mode}',
                      '-device',f'ide-hd,drive=d{i},bus=ide.{i%2},unit={i//2},serial={IDS[i]}']
            run(cmd,check=True)
    PY

Close each QEMU window to proceed. **F10** halts the guest, not QEMU.

1. In **DISPATCH ONLY**, press **V**, wait for validation, then **Y**.
   Press **D**, type **1141000911002**, then **Enter**. Report B
   finishes first but remains hidden. Press **Space** to finish A.
   The reports now appear in arrival order. This is not acceptance.
   Note the set label, then close the window.
2. In **LOCAL ACCEPTANCE ONLY**, compare the label and both results.
   **R** opens review. **Esc** cancels. **R** again, then a fresh
   **Y**, records one local acceptance for the entire shift. Wait for
   the confirmation and close the window.
3. The dispatch guest recognizes the independent record. No proposal
   can start the shift again. Close the window to discard the files.

## What was checked

The two masters store the checked work. The two slave drives store
review evidence. A role writes only its own pair. Temporary QEMU
overlays protect the other backing files, and tests independently
require zero guest writes to both non-owned drives. The roles boot
sequentially. The emulator, boot selection, input and file custody
are trusted; this is not hardware-enforced isolation between hostile
machines. The two guests share reconstruction code and could share a
bug. The reviewer does not run the model or grant workers.

Each set has one synthetic eight-character label. The review record
also contains the complete ordered synthetic inputs, checked decisions,
levels, release positions and actual order. A label is not authentication.
In the host preflight, 32 of 123 changes to one observation preserved
the entire list of proposed notices. A list alone cannot identify the
work. No raw records should leave this local experiment.

**HOLD** means no new work or acceptance. The first three interrupted
review writes require reconciliation, not a retry. Two matching sealed
copies reopen as accepted. Media inconsistency is refused. Do not
replace a missing file with a blank one.

**Limit:** restoring both review copies to their earlier blank state
allows another acceptance after another explicit decision. Restoring
all four disks also permits a repeated grant. Computation before first
acceptance has no independent completion proof. No exactly-once,
wall-clock, physical power-loss or migration guarantee follows.

[Previous restart experiment](DEMO82.md) · [Deadline guard](DEMO81.md)
