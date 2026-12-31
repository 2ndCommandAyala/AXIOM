# Continue on original policy without first starting the compiler

[Plan and initial counterexample](TRIAL104.md) · [Read-only boots](../../evidence/rehearsal/inspect104.jsonl)
· [Continuation evidence](../../evidence/rehearsal/resume104.jsonl) · [Prior direct handoff](DEMO103.md)

The ordinary sender calls the compiler before it lets an operator
choose a policy. Two startup stops interrupted earlier tests. This
experiment provides an alternative boot medium, not an automatic
fallback or a fix for that failure. Only the operator selects it.

## Reproduce

Use a fresh export on Linux, with the same prerequisites as the
[direct handoff](DEMO103.md). Use the ordinary QEMU clock with TCG,
SeaBIOS, standard VGA and the text serial_write trace. No physical
drives, live messages, user records, network, real serial ports or
hardware. All test media are private temporary regular files. Run
one test at a time, preserving stderr and stopping on any failure.
From the repository root with Python assertions enabled:

    make -sj1 ready104
    python3 -I -B x64/prefix104_test.py
    python3 -I -B workflows/triage/audit104.py evidence/rehearsal/inspect104.jsonl evidence/rehearsal/resume104.jsonl
    python3 -B -u x64/inspect104_test.py >build/cold.jsonl
    python3 -B -u x64/resume104_test.py >build/resume.jsonl
    python3 -I -B workflows/triage/audit104.py build/cold.jsonl build/resume.jsonl

The first Python program compiles the pinned guest readers against
a read-only in-memory sector source on the host. It must classify
4,225 combinations: 3,600 gaps, 312 ahead, 216 partial, 97 whole.
Expected SHA-256 of the ordered answers:
`e0e718c2a669e2ff3a0945afdaa277825a5822ed6007fe73e282626c191d18d9`.
These are **not** 4,225 guest boots. The last three commands exercise
the emulated machines and audit fresh evidence. A short trace fails.

## Operator decisions

* Inspect before granting anything. Verify the label, event count,
  pending record, write phase, job and proposal. These are local
  observations. This screen cannot inspect the recipient's private
  volume or establish that the operator chose the newest backup.
  Space reloads; F10 stops at the prompt. Do not initialize a drive
  to silence a refusal.
* F8 reviews original policy. Esc withdraws. Y selects only that
  policy; it does not finish an incident, accept an offer or send a
  request. The guest compares the exact records before review and
  again before selection. A peer publishing an acceptance at either
  boundary invalidates the displayed review.
* F7 reviews a partial incident; Esc cancels, Y completes only its
  missing sectors. A fourth written sector already completes the
  incident even if the writer never reported success.
* F2 opens the outbox. Follow the [handoff sequence](DEMO103.md)
  with separate reviews. Sender receipt review transmits a request
  before confirmation. A withdrawal cannot take bytes back. Stop both
  guests and use a fresh isolated wire for the reviewed recovery.
  A sender's view is not sufficient evidence to repeat an external
  action. The tests have no such action.

## What changed

The recovery medium uses the existing direct supervisor entry. Its
compiler payload area is blank. There is no compiler or user text,
stack or bytecode mapping, no user grant, no rule disk attached and
no automatic choice following an ordinary boot failure. The native
incident reader and shared handoff format are unchanged. This does
not make the entire system self-hosting: building the medium and
provisioning the disposable devices still require host tools.

The same label with two offers, acceptances and receipts previously
hid the distinction between two complete events, part of the third
and three complete events. The inspection screen now distinguishes
all three and reports the phase of an incomplete write. Booting
starts at inspection even after a prior selection.

One checked shift begins with eight synthetic inputs. Six admissions
produce four notices. The connection is broken after reply three
leaves the recipient but before the sender reads it. The operator
opens recovery, withdraws a review and stops. Another recovery boot
obtains a new reply, then writes only two receipt sectors. The
recipient does not accept again. The ordinary sender then restarts,
selects original explicitly and handles notice four. The same two
incident files, mailbox, private progress and rule file stay on disk
across the run. No host program receives and forwards the UART frame.

Read-only checks compare the bytes and write counters. In the other
tests the audit independently constructs every incident sector, both
handoff records, visible state transitions, role keys and UART bytes.
The cut images inject stops after sector writes on disposable media.
They do not simulate arbitrary corruption, torn sectors, loss of power
or hardware caches. Handoff cuts start at notice three; incident cuts
cover each of six admissions. F10 at prompts does not establish a
response bound during I/O.

Restoring the shared offer with a retained seal allowed republication
without another private acceptance. Restoring the private file too
allowed another acceptance. This reproduced failure, unauthenticated
communication and ordinary startup reliability remain release gates.

## Observed, not guaranteed

The first signed attempt completed 26 read-only checks and stopped
before the first ordinary selection. [Startup record](../../evidence/rehearsal/startup104.jsonl).
Zero incident and mailbox writes. Phase zero returned through vector
32. PIT status changed from 0x30 to 0xb0 with **no** pending IRQ0
observed at the exit sample. The clock disposition was 5 (late or
invalid). The count wrapped; do not subtract the sampled counts or
infer why it took so long. An earlier archive recorded a pending IRQ0.
The ordinary path remains unqualified. No timer, fallback or guest
retry was changed to obtain a completion.

A separate ordinary-clock replication on fresh labels matched the
development run. It included 26 read-only boots, eight of which
refused the media, plus 93 boots across 36 continuation records.
The audit reconstructed 501 observations. Both attempts to advance a
changed mailbox stopped without sender writes. Recovery wrote the 36
missing incident sectors in the 24 cut cases. In the eight handoff
cases, the sender on recovery wrote 14 sectors. The peer alone
completed its own missing sectors.

The 93 continuation boots used 554 operator key presses. Median time
to the initial observed screen, including emulator launch and host
observation, was 721.21 ms on 6 ordinary sender boots, 668.20 ms
on 65 original-only boots and 959.84 ms on 22 peer boots. These
groups include test images and different work; this is not a speed
comparison. The seven-boot end-to-end shift used 100 keys, 160 bytes
transmitted and 56 sectors written. The prior dropped-reply exercise
used four boots and 91 keys on the checked policy. This shift adds a
withdrawal, explicit recovery and ordinary re-entry. It demonstrates
a recovery route, not reduced cost or migration readiness.

Next test: make inspection available at ordinary startup before any
compiler task. Preserve the separate recovery route, explicit policy
selection, task deadlines, revocation and prior failure evidence.
