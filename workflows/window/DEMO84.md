# Seed 84 · finish a partial review without accepting new work

Recovery answers a narrow question: can two incomplete local records
be brought to exactly the state of a completed review? It cannot tell
whether an earlier review was interrupted or someone restored an old
copy. It must not generate a new acceptance event.

## Reproduce

Use Linux with Make, GCC, GNU binutils, NASM, Python 3 with SQLite,
QEMU x86 and standard BIOS and VGA firmware. Keep assertions enabled.
From the repository root:

    make -j1 mend84
    python3 -I workflows/window/audit84.py evidence/rehearsal/mend84.jsonl

Make verifies the [earlier trial](DEMO83.md), reconstructs its four
interruptions, runs fresh guests and audits the resulting log. Allow
several minutes. The second command checks the saved observations
without a VM. Synthetic set IDs vary across runs. No network, real
records, host disk or physical device is required or appropriate.

## Inspect a fictional interruption

The example below creates four **new temporary** images from a known
synthetic case. Do not substitute existing storage. The first window
shows three of four sectors. Close it after repair to reopen the same
files for inspection. Both windows must close before the files are
discarded.

    make build/mend84.img
    PYTHONPATH=workflows/window python3 -B - <<'PY'
    import secrets,subprocess,tempfile
    from pathlib import Path
    from record83 import files,IDS
    tag=secrets.token_hex(4).upper()
    with tempfile.TemporaryDirectory() as folder:
        images=files(tag,'gap','v',progress=3)[0]
        cmd=['qemu-system-x86_64','-machine','pc,accel=tcg','-cpu','qemu64',
             '-m','32M','-nic','none','-serial','none','-parallel','none',
             '-monitor','none','-vga','std','-boot','a','-no-reboot',
             '-drive','file=build/mend84.img,if=floppy,format=raw,readonly=on']
        for i,b in enumerate(images):
            p=Path(folder)/f'vol{i}.raw'
            with p.open('xb') as f: f.write(b)
            mode='snapshot=on' if i<2 else 'cache=writethrough'
            cmd+=['-drive',f'file={p},format=raw,if=none,id=d{i},{mode}',
                  '-device',f'ide-hd,drive=d{i},bus=ide.{i%2},unit={i//2},serial={IDS[i]}']
        for _ in range(2): subprocess.run(cmd,check=True)
    PY

1. Check the set label, the two incident results and the warning:
   **Interrupted or restored: history unknown.** Both reports became
   reviewable at step 2. No model runs here.
2. **R** opens the repair prompt. **Esc** cancels without writing.
   **F10** stops the guest. Neither a previous approval nor a pending
   prompt survives a reboot.
3. Press **R** again, read the prompt and press **Y** separately.
   The guest checks the work and both review copies again. In this
   example it writes only the last missing sector and checks the
   completed copies. Close the window after **Copies reconciled**.
4. On restart, **Sealed copies** is inspection only. No receipt was
   sent. Repairing the same local state is not a new decision.

## Boundary

The supervisor reconstructs the complete checked shift. For a review
it expects a first intent, second intent, first seal, second seal in
that order. Only a matching prefix of one, two or three sectors may
advance. Restoring a single old second copy can reproduce the third
interruption exactly. Even a change to a different valid prefix during
review cancels permission to write. Blank, incomplete or conflicting
inputs cannot be repaired. There is no automatic repair.

The two working disks use temporary overlays for the repair role.
QEMU counters separately check that no writes went there. The ordinary
dispatch and acceptance roles are unchanged. A trusted emulator and
separate boot selection still control which image and disks are used.
Losing both review copies allows another explicit acceptance in the
ordinary role. No authentication, freshness, recovery of external
effects, exactly-once delivery or hardware durability is demonstrated.

[Criteria](TRIAL84.md) · [Saved trial](../../evidence/rehearsal/mend84.jsonl) · [Ambiguity check](preflight84.py)
