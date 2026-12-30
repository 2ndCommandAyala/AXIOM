# Seed 86 · return to the selector without a host relaunch

A learned schedule may reorder work but must not choose the role that
reviews that work. In Seed 85 the host ended and relaunched QEMU between
roles. Removing that step also removes a source of clean process state.
The test is whether an operator can change roles without carrying the
previous role's authority into the next one.

## Baseline, not a reset result

    python3 -I workflows/window/audit85.py evidence/rehearsal/roles85.jsonl
    python3 -I workflows/window/burden86.py evidence/rehearsal/roles85.jsonl

The 20 multi-boot common rigs used 81 boots, 61 host relaunches and 43
role changes. In addition, four overlay rigs had 13 relaunches including
11 role changes. These figures use explicit rig boundaries and check
adjacent disk digests. They exclude standalone rollback fixtures,
old-image comparisons and selector controls. Keep the overlay tests
separate: their attachment flags change by role. Count common transitions
only when comparing the new path.

## Required checks

1. Use one read-only boot image per rig and four unchanged attachments
   in an offline disposable QEMU PC. Keep the same emulator process and
   monitor connection across each sequence. No scripted host reset,
   replacement process, RAM injection, host verdict or disk swap.
   Use keyboard input, read-only observation and guest-origin reset
   events. Record each reset, its source, file identity checks and
   cumulative writes. A fresh command or connection is not reset proof.
2. Offer an explicit local return at quiescent operator boundaries only.
   Require separate strokes. Do not turn F10 into restart. It remains
   terminal, including at the return prompt. No reset from models,
   workers or records. No automatic retries of uncertain work. Reject
   stale or overlapping input. Cancellation must not grant anything.
3. Require a neutral selector, new role choice and confirmation. Test
   abandoned model, acceptance, resume and repair prompts; a stray Y
   after reset must not continue one. Check cleared authority and grant
   counters, no old reports on the menu, no remaining input in the
   active buffers and no unrequested dispatch. Inspect actual state,
   not just the display. Do not infer physical RAM erasure.
4. Reproduce all 61 common transitions without host relaunches. Compare
   both schedules for the eight frozen histories, including three actual
   reorderings and both vetoes. Compare every return, review position,
   grant and accepted byte against cold references. Keep incomplete
   results hidden. Require fresh model review and explicit resume.
   Test all three partial review prefixes and sealed, refused and
   rolled-back work. Check full disk bytes and per-drive write deltas at
   each boundary. A local reset may not write, accept or repair.
5. Supply separate stop, cancel, input and interruption controls, plus
   a fresh public reproduction. Preserve earlier pins. Report measured
   delay separately from human effort. Broken history, duplicated work,
   authority leakage or an unexplained reset fails qualification.

This does not add an external trust root, production delivery, physical
validation, a new model permission or fresh-state proof. The host still
builds, supplies media and starts emulation. Migration remains no-go.
