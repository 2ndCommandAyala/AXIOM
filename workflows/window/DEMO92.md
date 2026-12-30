# Seed 92 · What if the review disks forget?

[Seed 91](DEMO91.md) showed a repeat: restoring both review disks to
blank let a previously accepted shift be accepted again. The new image
checks a fifth local volume **outside that four-disk restore set**.
Only operator-confirmed review may write it, before writing either
review disk. Dispatch and repair cannot reserve a decision. No network
or remote recipient participates.

**A reservation is evidence of an attempt, not proof of completion.**
If it survives but neither review copy shows progress, AXIOM refuses
the set. Do not blank the record, treat it as delivery or automatically
retry. A genuine interruption and a rollback can leave the same evidence.

## Reproduce on disposable storage

Use the [Linux and QEMU requirements](DEMO86.md), including the firmware
debug log. QEMU needs the ISA IDE device and blkdebug fault injector.
Keep Python assertions enabled. From a clean repository root:

    make -j1 outside92
    python3 -I workflows/window/audit92.py evidence/rehearsal/outside92.jsonl

The first command runs new emulations on fresh, synthetic set labels and
audits build/outside92.jsonl. The second checks the archived recording
without new boots. [Protocol](TRIAL92.md) · [Observations](../../evidence/rehearsal/outside92.jsonl)
· [Kernel checks](../../x64/witness92.h) · [Open comparison](matrix92.py)

For a keyboard demonstration, run the following after the build. All
five disks are temporary. Never point this launcher at real media.

    PYTHONPATH=workflows/window python3 -B - <<'PY'
    import secrets,subprocess,tempfile
    from pathlib import Path
    from record83 import IDS
    from record92 import SERIAL,sets
    with tempfile.TemporaryDirectory() as root:
        tag=secrets.token_hex(4).upper()
        bodies,_=sets(tag,k=0)
        cmd=['qemu-system-x86_64','-machine','pc,accel=tcg','-cpu','qemu64',
             '-m','32M','-nic','none','-serial','none','-monitor','none',
             '-parallel','none','-vga','std','-boot','a',
             '-drive','file=build/outside92.img,if=floppy,format=raw,readonly=on',
             '-device','isa-ide,id=ledger,iobase=0x1e8,iobase2=0x3ee,irq=11']
        for i,b in enumerate(bodies):
            p=Path(root)/f'part{i}.raw'
            with p.open('xb') as f: f.write(b)
            bus=f'ide.{i%2}' if i<4 else 'ledger.0'
            unit=i//2 if i<4 else 0
            cmd+=['-drive',f'file={p},if=none,id=v{i},format=raw,cache=writethrough',
                  '-device',f'ide-hd,drive=v{i},bus={bus},unit={unit},serial={(IDS+(SERIAL,))[i]}']
        subprocess.run(cmd,check=True)
    PY

1. **1**, then **Y** opens dispatch. Leave the original AB policy.
   Press **D**, type `4387010020091109301020102010011030110`, then
   **Enter**. Press **Space** four times, waiting for each verified step.
   The first five worker results are hidden pending B's earlier report.
2. Press and release **F9**, wait for the question, then **F8**. Select
   **1**, **Y**. Inspect the locked state. Press **R**, then **Y** and
   grant the three remaining reports with **Space**. Eight decisions,
   six admitted reports and four ordered proposals finish the batch.
3. Return through **F9**, **F8** and reopen dispatch. **D**, then **A**
   requests the checked summary on demand. No guess runs by default.
4. Return to the menu. Select **2**, **Y**, then **R**. **Esc** cancels
   without a write. **R**, then **Y** reserves and accepts the batch
   locally. Returning to review shows it was already accepted. **F10**
   halts the selected role. Close the emulator to discard this session.

## F10 is not cancellation of a confirmed write

**Use Esc before confirming if you want to cancel.** The label STOPPED
means the processor halted. It does not prove the disk did not change.
A separate follow-up probe after the build, outside the recovery score:

    python3 -B x64/stop92_probe.py

Each pair of key presses arrives in one emulator input group. The probe
repeats all six cases twice. F10 first stopped all roles without a write.
Enter followed by F10 also stopped dispatch before the first write.
But Y followed by F10 at the review prompt persisted the reservation
and all four review sectors before halting. At the repair prompt the
same order filled the three remaining sectors. This demonstrates a
queued-key gap, not the latency of a physical interrupt. Inspect the
records after restart; never infer non-completion from the stop screen.

## Interpreting recovery

The record binds the set label, full checked state, input order,
decisions, review positions, manual-mode boundary and grant order.
One occupied sector is never silently made available. The guest checks
the device marker, record, matching inverse and empty tail through sector
20. This detects the tested changes, not arbitrary corruption or forgery.
The same emulator still controls all five disks. Markers and checksums
do not authenticate the hardware or guarantee that a disk is current.

For known synthetic cuts after one to three ordinary review writes,
choose recovery (**3**, then **Y**) and inspect the displayed progress.
Only **R**, followed by fresh **Y**, fills the missing sectors. **Esc**
cancels. With a reservation alone, unknown history or disagreement,
stop. No recovery key can start a new acceptance. Restoring **all five**
disks to before the attempt can still permit another one. The experiment
does not protect against that larger rollback.

The ordinary receiving image is
`8b6ce0fc09eb71386f3150d5613052a58c35f87455fbefbde77ba906cadd5abf`.
Five separate drill boots use that image's review journal and park after
one verified write each. The host provisions and observes the files,
injects faults in disposable copies, and never sends an approval verdict.
The 2,916 open combinations (four families of 729, each checked under
three role definitions) use host-compiled journal logic with simulated
reads. They are not thousands of guest boots or a hardware qualification.
