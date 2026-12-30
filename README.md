# AXIOM | Agentic OS

An experimental operating system designed to let untrusted intelligence modify system behavior within independently enforced constraints.

**[Try the bounded-work demo](workflows/window/DEMO78.md)** · Run `make bounded78`. Supply both jobs after the model’s scheduling policy is approved. Watch the kernel verify each computed result, withdraw the policy on failure and retain completed work until the next submission or reboot.

Across 16 synthetic pairs the guest finished the same 104 blocks with 11 missed deadlines instead of 15. These deadlines count work units, not wall-clock time. [Earlier dispatch demo](workflows/window/DEMO77.md) · [Recorded trial](evidence/rehearsal/bounded78.jsonl)

## Seed 78 · enforce bounded work after model approval

[Experiment history](HISTORY.md) · One source snapshot per seed. Use only disposable virtual media in emulation, never physical disks or real workloads. These experiments are not a production system. The console example below is the original Seed 1 image.

Later experiments also use GCC, GNU binutils, Clang, LLD, Python 3, SQLite and QEMU for ARM. See reference/seed52.sha256 for the Seed 52 snapshot.

### Offline handoff (Seed 76)

Two x86-64 guests share a temporary mailbox. Only the sender has the incident disks. A separate recovery image runs without the compiler. After a lost reply, the recipient can answer again without repeating an acceptance.

    make shift76
    python3 -I workflows/triage/shift76_reference.py
    python3 -I workflows/triage/audit76.py evidence/rehearsal/shift76.jsonl

The first command runs new trials. The audit reads saved synthetic observations. Keep Python assertions enabled. An operator approves each phase. The host relays simulated replies. A rolled-back mailbox allowed a repeated acceptance. No authenticated transport or physical durability is claimed.

### Reproduce the Seed 78 reference

Use a fresh checkout on Linux (NASM 3.01, GCC 16.2, binutils 2.47, Clang/LLD 21). Other toolchains may produce different bytes.

    mkdir -p build
    make -j1 $(awk '{print $2}' reference/seed78.sha256)
    sha256sum -c reference/seed78.sha256

## Try the experiment

On Linux, install NASM, Make, Python 3 and QEMU x86 with SeaBIOS and standard VGA firmware. Run `make test` with Python assertions enabled. The host runs the tests and boots a read-only floppy image. The guest has no host OS, network, external runtime or AI model. The reference image was built with NASM 3.01 and tested with QEMU 11.1.4. No physical device is required.

To use the serial console interactively after building:

    qemu-system-x86_64 -machine pc,accel=tcg -m 32M -monitor none -serial stdio -nic none -vga std -boot a -drive file=build/seed.img,format=raw,if=floppy,readonly=on

Use the terminal for input. The VGA screen is read-only. For a headless run, replace `-vga std` with `-vga none -display none`.

## Seed 1 · validate before switching

A synthetic queue accepts 0–50 jobs. The budget must start at zero, never decrease, allocate at least one unit per job and never exceed 100. The monitor checks all 51 inputs for a passing rule, including intermediate unsigned 16-bit arithmetic. A failure stops at the first counterexample.

    (stage (* x 2))  => PASS 51/51 id=2
    (quota 34)       => 34
    (shadow 34)      => 68
    (activate 2)     => live=2 prior=1 staged=0
    (stage (* x 3))  => REJECT ceiling x=34 y=102
    (quota 34)       => 68
    (revert)         => live=1 prior=0 staged=0

Use `(status)`, `(inspect)`, `(policy)` and `(trace)` to inspect the running system. Activation requires a matching pending ID. A new stage, a command error or a revert invalidates the previous proposal. IDs are boot-local, not credentials.

- Six QEMU boots, 966 serial checks, four VGA states. This includes 256 generated cases checked against an independent Python reference (46 accepted and 210 rejected).
- Image SHA-256: `2fd7e003fdce4ba36e330cfd1bc4c43eac459c7667d45342e7644386584eaa9c`.
- [Monitor](guard.inc) · [Display](screen.inc) · [Boot and interpreter](seed.asm) · [Reference](oracle.py) · [Tests](test.py)

## Seed 0 · change a function without rebooting

The original scratch console supports a single function and one rollback slot. Try `(defun step (x) (+ x 1))`, `(step 6)`, `(defun step (x) (* x 2))`, then `(rollback)`. This unguarded scratch function uses wrapping arithmetic and cannot modify the guarded queue slot. The initial milestone passed 148 checks across two boots.

Public research source. No open-source license has been granted.
