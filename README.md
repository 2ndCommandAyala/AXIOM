# AXIOM | Agentic OS

A standalone x86 operating-system experiment in changing behavior without restarting. **Seed 0** boots into a tiny Lisp-like console. A person supplies the rules. No model, host OS, network or external interpreter runs inside the guest.

## Reproduce

Use NASM, Make, Python 3 with assertions enabled, and QEMU x86 with SeaBIOS on Linux. Run `make test`. These are development tools, not guest dependencies. The tests boot an isolated, read-only emulated disk twice and check 148 serial responses.

    (defun step (x) (+ x 1))   => OK
    (step 6)                   => 7
    (defun step (x) (* x 2))   => OK
    (step 6)                   => 12
    (defun step (x) (+ x))     => ERR
    (step 6)                   => 12
    (rollback)                 => RESTORED
    (step 6)                   => 7

This is a 16-bit BIOS experiment with modular arithmetic and one volatile function slot. A syntax check cannot reject a valid rule that does the wrong thing. Use an emulator, not a physical disk.

Public research source. No open-source license has been granted.
