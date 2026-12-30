# Seed 85 · choose one role at boot

A local operator selects dispatch, review or recovery from one read-only
floppy image. The firmware loads a small menu before any role runs.
Choosing a role is not a grant to run a worker, accept work or repair a
record. A model cannot answer this prompt.

## Reproduce

Use Linux, GNU Make and binutils, NASM, GCC, Python 3 with SQLite,
QEMU x86, standard BIOS and VGA firmware. Keep assertions enabled.

    make -j1 roles85
    python3 -I workflows/window/audit85.py evidence/rehearsal/roles85.jsonl

The first command builds the image and runs the comparison with new
synthetic labels. Allow several minutes. The second checks the saved
observations without a VM. Run both from the project root.

## Operate one disposable shift

Use only new temporary data in emulation. Never attach a physical device
or existing image with real data. All four temporary files remain attached
in the same order. Close each window when finished with that role to
start the next cold boot. The last window closes the experiment and
deletes the temporary files.

    make build/roles85.img
    PYTHONPATH=workflows/window python3 -B - <<'PY'
    import secrets,subprocess,tempfile
    from pathlib import Path
    from record83 import IDS,files
    tag=secrets.token_hex(4).upper()
    with tempfile.TemporaryDirectory() as root:
        bodies=files(tag,'gap','v',0)[0]
        cmd=['qemu-system-x86_64','-machine','pc,accel=tcg','-cpu','qemu64',
             '-m','32M','-nic','none','-serial','none','-monitor','none',
             '-parallel','none','-vga','std','-boot','a','-no-reboot',
             '-drive','file=build/roles85.img,if=floppy,format=raw,readonly=on']
        for i,b in enumerate(bodies):
            path=Path(root)/f'part{i}.raw'
            with path.open('xb') as f: f.write(b)
            cmd+=['-drive',f'file={path},format=raw,if=none,id=d{i},cache=writethrough',
                  '-device',f'ide-hd,drive=d{i},bus=ide.{i%2},unit={i//2},serial={IDS[i]}']
        for _ in range(3): subprocess.run(cmd,check=True)
    PY

1. Press and release **1**. Wait for **Start DISPATCH?** before pressing
   **Y**. In dispatch, press **V**, review independently checked policy
   results and press **Y**. Press **D**, type **1141000911002**, press
   **Enter**. The model chose B first. The result remains hidden until
   **Space** finishes A. Compare both reports. Close the window.
2. Choose **2**, then **Y**. Compare the set ID and both reports.
   **R** opens the separate acceptance question. **Y** confirms a local
   record, not delivery. Close after the guest reports success.
3. Choose **3**, then **Y**. Recovery finds sealed copies and permits
   inspection only. Closing the window ends the example. To see a partial
   record instead, follow the [recovery exercise](DEMO84.md).

The menu is Seed 85. The selected payloads still identify themselves
as Seed 83 or 84 because they are the original bytes. **Esc** cancels
a pending menu choice. **F10** halts the guest; it does not close QEMU.
Use separate key presses. There is no default role or live role switch.

## What the comparison can establish

The first sector checks the selector and the selector checks three
fixed extents for the chosen role using CRC-32. This detects the tested
damage, missing data and substitutions. It is not authentication.
The build checks the original images against pinned SHA-256 values.
The test checks the loaded payloads, allowing the firmware memory-map
count to change in RAM.

Common attachment keeps all four data files writable across roles.
The trial checks actual writes and complete bytes. This demonstrates
observed role discipline, **not** a hardware barrier between roles.
A separate comparison protects non-owned backing files with temporary
overlays. Both modes rely on the emulator, BIOS, trusted media custody
and a local operator. The host still builds the medium, creates files
and restarts the VM; it no longer has to choose a different boot image
or data attachment for the next role. Restoring all evidence can still
repeat work. No real notices are sent.

[Criteria](TRIAL85.md) · [Saved observations](../../evidence/rehearsal/roles85.jsonl) · [Earlier role boundary](DEMO83.md)
