# AXIOM | Agentic OS

**How can a machine decide whether to accept a change to its own behavior?** AXIOM explores this question from the boot sector up. It combines x86 assembly, a small Lisp-like language and a monitor that can reject a candidate before it goes live.

![AXIOM runtime monitor: an over-budget rule fails while the live rule stays active](monitor.png)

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

## Research boundaries

Human-written rules only. A passing finite contract is not a general proof of safety. There is no memory isolation, authentication or durable guest state. The test harness replays saved rules on a fresh boot; the guest cannot yet recover independently. Use an emulator only. The next experiment is recovery after an interrupted update on disposable virtual storage. Protected execution, local inference, ARM hardware, robotics and federated public-service applications are future research, not deployed capabilities.

Public research source. No open-source license has been granted.
