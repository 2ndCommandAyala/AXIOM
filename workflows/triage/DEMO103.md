# Direct handoff between two emulated PCs

[Contract and failed starts](TRIAL103.md) · [Complete run](../../evidence/rehearsal/link103.jsonl)
· [First run, incomplete](../../evidence/rehearsal/partial103.jsonl) · [Relay baseline](../../x64/shift76_test.py)

## Reproduce from the repository root

Use Linux, Python 3 with assertions enabled, SQLite, GNU Make, GCC, binutils,
NASM, and QEMU x86-64 (TCG, PC, SeaBIOS, standard VGA, QMP, Unix sockets,
writethrough raw drives and the text `serial_write` trace). This uses the
ordinary QEMU clock. Work in a clean export with disposable regular files
only and no other project builds running. The driver starts and stops
the emulators. Do not use a physical serial port, a physical disk, a
network transport, personal data or a real recipient. Allow several minutes.

    make -sj1 ready103
    python3 -I -B workflows/triage/audit103.py evidence/rehearsal/link103.jsonl
    python3 -B -u x64/link103_test.py >build/new-link103.jsonl
    python3 -I -B workflows/triage/audit103.py build/new-link103.jsonl

Run the last two commands separately and require zero exit from **both**.
A short log is a failure. Preserve it, including any standard error. Every
test uses a fresh directory. Environment overrides for packaged emulators
are QEMU (binary), QEMU_DATA (firmware directory) and SEABIOS (BIOS file
alongside vgabios-stdvga.bin). The trace parser expects the QEMU log
format, not a binary trace backend. Guest images and the tested toolchain
are pinned by output hashes; an unrecognized binary is not qualified.

## Watch the sequence

The harness enters eight synthetic events on the sender using the original
policy or a locally compiled rule checked against 32 entries. The two
routes agree on these events. A duplicate and a conflicting report do not
change the two incident logs. Six events yield four notices: open B 0/0,
open A 0/9, escalate A 1/0, recover A 1/1. The recipient never attaches
the rule or either incident drive. Both machines have networking disabled.

1. Sender: F2, then T to review a single offer. Y writes a pair of
   sectors. The tuple identifies a job, qualified run and action.
2. Recipient: Space, R and Y. A private pair is written and read back
   **before** the public acceptance pair in the shared test file.
   No reply has been sent. Stop here if the outcome is uncertain.
3. Sender: Space then R. This transmits a request **before Y**. Do not
   interpret Esc or F10 as taking bytes back. The request contains
   Q, byte 103, a little-endian two-byte per-boot number, eight label
   bytes, a one-based rank, and the three-byte notice. A request does
   not commit a receipt.
4. Recipient: R and Y approve a reply only. It returns R with the same
   fields. Sender: Y checks the matching reply and shared acceptance
   before writing a receipt pair. Recipient: Space to refresh.
   Y confirms only the current review. There is no automatic retry.

Counts on the screen refer to sealed pairs. FINISH reviews a single
private intent. PUBLISH reviews the already sealed private acceptance;
it is not a new grant. REPLY ONLY never adds a private acceptance.
If a stop, stale response or disconnect leaves the outcome uncertain,
preserve the drives, end both guests and use a fresh wire for a separately
reviewed recovery. Do not retry an external operation. A refused medium
is not permission to initialize it. The third-reply loss trial closes
both QEMUs after transmission and before the sender consumes the bytes.
The shared and private files survive. On reconnect the sender reopens
on original, and both parties must review again.

Each of four ranks is interrupted after each of eight flushed,
read-back sectors. These are injected guest stops, not power failures
or torn sectors. The ordinary images must complete exactly the missing
writes. The driver verifies all bytes, QMP write operations and lengths,
and observed screens. A separate reader rebuilds the two incident logs,
both new volumes and all transmitted frames from the fixed workload.
It checks post-exit UART register traces, excluding divisor writes.
That measures guest TX, not physical delivery. No host process connects
to the UARTs to read or forward a message.

## Costs and limits

An uninterrupted handoff now needs 44 key presses after opening the box
instead of 36, 128 transmitted guest bytes instead of 64 and 32 sectors
instead of 24. Dropping the third reply changes these to 47 versus 39
keys, 160 versus 80 bytes and four boots rather than two in both
designs. The extra eight sectors are the private progress record. The
two incident copies add another 24 writes on both paths. Old key counts
come from the fixed Seed 76 script, not a historical key logger.
The audit prints total and median Y waits separately using the archived
measurement windows: old confirmation to relay observation or guest
verification versus current confirmation to screen readback. These
include emulator and observer overhead. Different clocks of observation
and host load make them unsuitable for a speed claim.

The full signed-source trial completed 57 records, 180 guest boots
and 860 observed screens, with 2,048 guest TX bytes across every case.
All 32 interruptions recovered with exactly the missing sectors.
Twelve invalid-media boots halted without a write. The four shifts
consumed 86/80 total keys with no loss and 91/85 with loss (checked
then original). Summed confirmation waits in milliseconds, archived
relay versus direct, were 6435.81 vs 5221.35 and 7135.15 vs 8312.50
without loss, 7623.43 vs 6313.81 and 25309.55 vs 4532.02 with loss.
These are single samples, not sustained throughput measurements.

The first ordinary development run stopped at sender startup after 37
complete records. [Details and negative evidence](TRIAL103.md). An
exploratory instruction-count run checked only the affected case,
a checked shift with a lost reply and the disconnected case. It does
not qualify ordinary-clock timing. There is no latency guarantee for
F10 during synchronous I/O, polling or an already confirmed operation.

The peer can recognize a retained seal when just the offer reappears.
**Restoring both the mailbox and private progress to before acceptance
permits a second acceptance.** The experiment reproduces that failure.
The sender cannot inspect the private seal. Neither a syntactically
correct reply nor a matching shared history authenticates a peer.
Request numbers reset on reboot. The test assumes cooperative guests,
an isolated fresh wire at joint restart and an honest shared file.
The label and complement pairs are not security or freshness proofs.

This reuses the older incident policy, not the grouped scheduler, and
does not validate new learning, host-free builds, sustained operation,
real communication, hardware, migration or an exactly-once guarantee.
Next: test recovery on original policy without requiring compiler
startup, with no silent fallback or transfer of approval.
