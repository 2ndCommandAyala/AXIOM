# Can AXIOM build the rule it is asked to follow?

[Operating plan](TRIAL101.md) · [Program](direct101.lisp) · [Full observations](../../evidence/rehearsal/operating101.jsonl)
· [Guest implementation](../../x64/native101.inc) · [Independent audit](operating_audit101.py)

Yes for this one bounded proposer, in an emulated x86-64 guest.
No for rebuilding the OS. **Compilation is not permission.** The original
order is still the default. This fixed example tests a dependency, not
new learning, model utility, human response time or real-world safety.

## Reproduce

From the project root, use the same Linux tools as [Seed 100](DEMO100.md),
Python 3 with SQLite, the normal QEMU PC clock and no physical volumes.
The driver starts QEMU with TCG, 32 MiB, a read-only boot floppy, no NIC
and fresh, disposable disks. It issues synthetic keyboard events and
reads screens, memory and I/O counters. The audit and host translation
comparison are outside the guest. No host compiler, prompt answer,
model service, relay, network or generated policy table feeds the guest
during a build. Initial image construction and media provisioning still
need the host.

    make -j1 trial101
    python3 -B workflows/window/operating_audit101.py evidence/rehearsal/operating101.jsonl
    python3 -B workflows/window/local101.py build/local101.so evidence/rehearsal/native101.jsonl

The first command includes the older read-only compiler comparison, then
the new operating trial and independent check. Run in an empty build
directory. Preserve failed output before repeating. A late task aborts
the proposal, **not** a reason to waive a check. Results include fresh
labels, different disk hashes and variable timing. The two copies of
the complete decision table are compared inside the guest. All seven
observed proposals are also recorded in full as hex, not just digests.

## At the keyboard

On the new image select shift one, dispatch, then confirm. Wait for a
new prompt between steps. These are synthetic, fixed sources, not an
editor or a general Lisp submission interface.

1. **L** displays the exact 194-byte source. **F6** uses the restricted
   evaluator with the provisioned bootstrap A to build the 409-byte
   compiler B. B must rebuild itself twice, identically. B then compiles
   the selected policy twice. An independent supervisor translation
   check must agree on every product. No row runs yet.
2. **E** starts 1,024 isolated invocations. Only one scalar is accepted
   per row. Text and stack are fresh. The input page is read-only to
   the task and not executable. No policy can issue a disk command.
   A failed return, out-of-domain value or timeout discards the proposal.
3. **R** checks the table against the incumbent over four duration
   cases per row. A queued Y in the R+Y test did not activate it.
   Only a fresh **Y** after the prompt rechecks the same table and
   installs it for this role. **Esc** cancels. **F4** restores original
   dispatch before the shift. Existing manual recovery and W remain
   distinct. Old G is unavailable here.
4. Try **H**, then F6, E and R with L active. One byte changed. Translation
   still succeeds (82 bytes), but the table now requests 248 rather
   than 161 reversals. The supervisor rejects row **17** and retains L.
   F1 returns 2. F2 exceeds the 64-frame recursion limit.
   F3 has incomplete syntax. F5 forces a stall at row 18. None may replace L. Ordinary work after
   a failed build needs no proposal.
5. **F9** at an idle prompt ends the role. An F9 caught during the
   evaluation cancels the pending proposal; press F9 again to leave.
   **F10** is terminal, not an undo. Stop is sampled between tasks,
   not continuously. The two submissions bracketed counts 64–65 and
   64–65 respectively; the final counts were 65 and 65. This measures
   neither keyboard latency nor an emergency hardware interlock.

## What actually changed

Six shifts in three pairs ran on the same image. Each pair kept the
same five disk files across roles and both shifts. The input positions
below are one-based. Times are report steps at **visible release**, not
elapsed seconds or just the worker finish order.

| Synthetic input | Original → proposed order after checks | Notice steps | Veto |
| --- | --- | --- | --- |
| B00F A00V B01F | 213 → 132 | 2 → 1 | none |
| A00V B00F B01F | 123 → 123 | 2 → 2 | position 2 |
| A09C B00C | 12 → 12 | 1, 2 → 1, 2 | position 1 |

The first Lisp shift fully restarted after one worker. Resuming it
required a new compilation, evaluation, check, activation and explicit
resume. The history reads **LLl**, not Lll: two fresh approvals and
one continuation. AXA1 marks the work, review and reservation records.
A101 ties successor records to their predecessor. An older AXA0 set
requires its own older image. Three separately constructed partial
reviews needed only six missing sectors. All three roles refused each
of the old format, missing review with retained reservation, and a
different source with the same work results. Sixteen worker returns,
64 work writes and 30 acceptance writes were independently recounted.
The audit rebuilds the schedules, visible reports via SQLite, mirrored
sectors and comparison screens from the inputs, not guest verdicts.

## Cost and limits

Each complete table took **1,029** task launches before any worker:
five compiler calls plus 1,024 policy calls. Across seven complete paths,
F6 took 37,933–59,162 microseconds and E took 1,341,317–2,875,307.
Combined range 1,379,250–2,916,215 microseconds, measured from sending
each key through the corresponding prompt in QEMU, excluding R, Y,
inspection and operator delays. Combined PIT totals were 1,069,350 to
2,076,508 ticks. Peak single task 16,239 ticks; budget 59,659. No
claim of a speed advantage over [the direct rule](DEMO100.md).

**Timing qualification is open.** Two preliminary ordinary-clock
evaluations expired unexpectedly, one with an incumbent and one without.
Six separate diagnostic builds completed but cannot erase these failures.
The first trial of the label correction also expired in shift two, after
44 observations. Eight separate diagnostic builds (four immediate and
four delayed screen checks) finished. This does not explain the cause.
All three unexpected expiries are failures, not successes or a measured
rate. The recorded trial used an isolated rerun with unchanged tests.
An instruction-counted diagnostic at 8 ns/instruction reported zero ticks
for short workers; 16 and 32 ns settings expired during compilation.
These diagnostics failed qualification. No clock substitution or
relaxed timer limit was used in the recorded ordinary-clock trial.
An early integration stopped before the first timer because a preview
handler selected the wrong task class; the dedicated Lisp path now
compares the exact task image before entry and again on return.
The first candidate also mislabeled F2 as a fuel test. The corrected
image differs only at the two legends and their checksums. A new full
trial reproduced every decision; all costs here use the corrected run.

This is only a local acceptance record, never delivery. No freshness
assurance survives restoring all five disks together. No keyboard-
entered policy editing, host-independent kernel build, physical PC,
ARM operating parity, live communications, private continuity or
migration qualification is implied. Next: make the build cost and
timeout cause directly observable, then compare a smaller bounded
evaluation path without weakening the return, approval or stop gates.
