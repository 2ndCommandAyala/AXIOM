# Seed 101 · rebuild an untrusted proposal without a host compiler in the operating path

## A counterexample to trusting a correct translation

[Program](direct101.lisp) · [Native build probe](../../x64/native101.py)
· [Recording](../../evidence/rehearsal/native101.jsonl) · [Host cross-check](local101.py)

The [compact-rule comparison](DEMO100.md) did not establish an
advantage from learning. Do not train again on these labels. Use this
known mapping to test whether the protected runtime can own the entire
propose, verify, use and restore cycle. It is a dependency test, not a
new utility or general self-hosting claim.

The direct source takes the row index 0..1023 alone. Count subtractions
of 256 followed by 64 in cell 0. This gives a+b-2. Count subtractions
of 8 from the remainder in cell 1. This gives deadline A minus one,
with deadline B minus one left in x. Compare each with cell 0 plus 3.
All calls start with blank cells. There are no embedded expected rows,
queue readings, host hints or activation requests in the program.

The old one-line desk cannot take this 194-byte program. Use the
unchanged Seed 68 guest, its ordinary read-only build desk and two
synthetic revisions supplied on one disposable virtual volume.
Select the previous then the latest, each in a separate new guest.
The second replaces the first addition of 3 with 2, weakening the A
test. This changes a single byte of the source. Require two matching
guest compiler products for each selection, byte-for-byte agreement
with independent translation, no user program evaluation and no writes.
Verify erasure. Host fixture preparation is not guest editing.

    make -j1 ready100 build/compile68.img
    python3 -B x64/native101.py > build/native101.jsonl
    cc -std=c11 -O2 -Wall -Wextra -Werror -shared -fPIC lisp/vm.c workflows/window/gate79.c -o build/local101.so
    python3 -B workflows/window/local101.py build/local101.so build/native101.jsonl
    python3 -B workflows/window/local101.py build/local101.so evidence/rehearsal/native101.jsonl

Both revisions compiled successfully to **82 bytes**. Only the host
cross-check evaluated the two complete tables: the accepted shape
matched the independent four-simulation calculation on all 1,024
rows (161 reversals), and was not a strict improvement over itself.
The other had 248 reversals and the original C checker rejected it
at one-based row 17. That row declares costs 1 and 1 and deadlines
3 and 1. When both jobs take two steps, running B first delays A
to step 4, missing its deadline. Correct compilation cannot prove
the resulting policy is admissible. The Seed 68 guest does **not**
install either policy or establish the end-to-end result.

## Required operating experiment

* Preserve the signed Seed 100 image, old compiler and their media.
  First establish a clean offline end-to-end path on one new candidate
  and disposable virtual disks only. Keep source visible. No host
  invocation, relay, generated table, compiled candidate bytes or
  approval in the operating path. Distinguish initial host assembly
  and provisioning from actual guest compiler and policy rebuilds.
* Use the restricted evaluator, time and memory bounds, clean task
  state, exact translation check, independent supervisor and previous
  prefix veto. Limit returned data to the necessary result. Discard the
  entire proposal on an invalid, missing, out-of-domain or late result.
  No guest grant, disk write or installed policy merely from translation.
  Show both exact complete proposal tables to the independent auditor.
  Require rejection of the same row-17 case **inside the guest**.
* Distinguish the Lisp source from old G and W. Bind checked provenance
  through intent, completion, approval, review, recovery and successor.
  Require fresh explicit confirmation on the exact checked proposal,
  not a stale approval or a command from the proposer. No auto-promotion.
* Exercise cancellation, F10, expiry, withdrawal, restart and rollback.
  Check both schedules and actual notice timing on the fixed gain and
  veto witnesses; audit against the independent monitor. Verify ordinary
  fallback even if compilation cannot proceed. Measure complete build
  and evaluation costs and disclose any hardware or host dependencies.
* Maintain the separate standalone, physical, private-state continuity,
  communication, automation, safety and agreed parallel qualification
  gates. Do not use live data, send messages or modify the host system.
