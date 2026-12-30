# Seed 86 · one shift, one running emulator

An isolated model can change which report runs first. It cannot switch
to the reviewer or carry its approval to another role. The operator now
returns to the boot menu without closing the emulator.

## Reproduce from the repository root

Use Linux, Make, NASM, GCC, binutils, Python 3 with SQLite and QEMU PC
with VGA and SeaBIOS. Keep Python assertions enabled. The recorded trial
used QEMU 11.1.4 and SeaBIOS 1.17.0. The test depends on the firmware
debug log and QMP event sequence. Different firmware may not qualify.

    make -j1 return86
    python3 -I workflows/window/audit86.py evidence/rehearsal/return86.jsonl

The first command runs new synthetic labels and compares each result
with the cold references. The second audits the published observations
without launching QEMU. Tests use no networking, physical drives, host
reset command or external service.

## Try it locally

Use an offline emulator, not a physical disk. Keep a single QEMU window
open. Closing it ends the experiment and deletes the temporary files.

    make build/return86.img
    PYTHONPATH=workflows/window python3 -B - <<'PY'
    import secrets,subprocess,tempfile
    from pathlib import Path
    from record83 import IDS,files
    with tempfile.TemporaryDirectory() as root:
        bodies=files(secrets.token_hex(4).upper(),'gap','v',0)[0]
        cmd=['qemu-system-x86_64','-machine','pc,accel=tcg','-cpu','qemu64',
             '-m','32M','-nic','none','-serial','none','-monitor','none',
             '-parallel','none','-vga','std','-boot','a',
             '-drive','file=build/return86.img,if=floppy,format=raw,readonly=on']
        for i,b in enumerate(bodies):
            p=Path(root)/f'part{i}.raw'
            with p.open('xb') as f: f.write(b)
            cmd+=['-drive',f'file={p},format=raw,if=none,id=d{i},cache=writethrough',
                  '-device',f'ide-hd,drive=d{i},bus=ide.{i%2},unit={i//2},serial={IDS[i]}']
        subprocess.run(cmd,check=True)
    PY

1. Press and release **1**, wait for the dispatch question, then **Y**.
   **V** proposes a policy. Read the checks and press **Y**. Press **D**,
   type **1141000911002** and press **Enter**. B ran before A. B is
   recorded but not yet visible in the ordered reports.
2. Press and release **F9**. It ends the role, discarding unsaved choices.
   Wait for the question, then press and release **F8**. This is a real
   emulated reboot, not a return to the prior screen. Do not hold keys.
   **F10** halts. Cancelling the restart also halts; it does not return
   to an old approval prompt.
3. Choose **1**, then **Y**. Dispatch is locked. The checked result is
   still hidden; the policy is back to original. **V**, then **Y** after
   review, validates it again. **R**, then **Y** confirms resume.
   **Space** runs A. Both reports now appear in order.
4. Use **F9**, wait, then **F8** again. Choose **2**, then **Y**.
   **R** requests local acceptance. Instead of confirming, restart with
   **F9**, then **F8**. Choose **2** and **Y** again. A stray **Y** does
   not accept anything. Use a new **R**, then **Y** to accept locally.
   Nothing is sent. **F10** stops the guest.

The kernel and reviewer retain their earlier payload labels. This new
medium is identified by the Seed 86 selector. Fixed writable attachments
are checked for unexpected writes, not protected by hardware. Restoring
all evidence can still repeat work. No physical boot, authenticated
identity, general RAM sanitization or production migration is implied.

[Trial](TRIAL86.md) · [Saved observations](../../evidence/rehearsal/return86.jsonl) · [Cold comparison](DEMO85.md)
