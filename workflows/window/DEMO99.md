# Seed 99 · same execution order, different advice

The [older image](DEMO98.md) recorded which reports ran but not which
program supplied the active policy. Four paths left identical bytes on
all five disks. This image records a source for each grant, not just
the first or last proposal. It never restores an active policy.

## Try it on a fresh disposable set

Build with `make -j1 ready99`. Use the [five-disk launcher](DEMO92.md)
with `build/source99.img` in place of `build/outside92.img`. Use the
ordinary image, not a cut image. Keep the five virtual disks attached.
Never use real devices. **Do not mix versions.** The old ordinary
image is required to inspect older histories. There is no conversion.

Check for **SEED 99**. Press keys separately. Wait for each prompt.
At a completed role, **F9** then **F8** returns through firmware.
**F10** requests stop, not undo. Decisions are local, not deliveries.

1. Choose dispatch **1**, **Y**. Activate the learned policy with
   **W**, **Y**. Press **D**, type `12510100210100091`, then **Enter**.
   The reports are B00C B01V A09F. After one, use **P**. Read the
   revalidation prompt with **R**. Renew with **W**, **Y**, then
   **R**, **Y**. Press **Space** twice, waiting after each. Return to
   the menu after completion.
2. Choose review **2**, **Y**. Check the shift. Press **R**, **Y** for
   one local decision. Wait for confirmation, then return.
3. Choose dispatch **4**, **Y**. This time begin with the direct rule:
   **G**, **Y**. Repeat **D**, the identical digits and **Enter**.
   Pause, renew with W and finish exactly as in step 1. Return.
4. Choose **5**, **Y**, check the second shift and accept with **R**,
   **Y**. Wait for confirmation. Return, reopen **5**, **Y**, then
   press **C**. **C** refreshes and **Esc** closes. No worker or
   further acceptance is needed. Do not retry a refused review.

Both rows should show order 123, three notices, one late and one total
late step. The difference is **WWw** versus **GWw**. Read left to
right in grant order, not by job or original input position.

| Mark | Meaning |
|---|---|
| W / G | Freshly activated learned / direct table at this grant |
| w / g | Continued use of the corresponding active table |
| O | Original policy, no active advice |
| M | Operator chose the manual remainder |

The source identifies the installed policy, not proof of a switch.
A table can request the original order. A critical veto can also keep
the original order despite a swap request. A refused replacement must
not take credit for the incumbent. A repeated W is distinct from w.
The comparison remains a snapshot of two matching inputs, not a
decision to prefer either. Steps are report counts, not seconds.

## Storage and recovery

The supervisor appends a three-bit value to the prior word at intent.
The newest value is least significant. Codes 1–6 mean W, G, O, M, w, g.
Unwritten high bits are zero. The work annotation occupies bytes 50–53
of each sector, not the worker's live state. An intent alone does not
prove completion. The exact prefix must repeat at completion. Review
and reservation bytes 195–198 carry the whole history. In the second
area bytes 200–207 hold the A991 marker and predecessor word followed
by the earlier input and order fields. The second decision cannot
silently change which first history it follows.

These are consistency checks, not authentication. A complete coordinated
rewind can still repeat an acceptance. Follow the [recovery limits](DEMO97.md).
Do not retry an unresolved intent, repair from conflicting copies or
assume the operator or data source is authentic. The two frozen advisers
produce the same table. The trace is not evidence that learning is better.

## Reproduce

Use the [trial plan](TRIAL99.md) for the pre-change probes and matrix.
Keep assertions enabled. Fresh emulations and replay of saved synthetic
observations are separate:

    make -j1 histories99 controls99
    python3 -I workflows/window/sources_audit99.py evidence/rehearsal/histories99.jsonl
    python3 -I workflows/window/cuts_audit99.py evidence/rehearsal/cuts99.jsonl
    python3 -I workflows/window/stops_audit99.py evidence/rehearsal/stops99.jsonl
    make -j1 refresh99
    python3 -I workflows/window/refresh_audit99.py evidence/rehearsal/refresh99.jsonl

A repeated C leaves the previous snapshot visible during the reread,
which may take longer than 140 ms. A steady screen does not mean
verification is finished. On mismatch the result disappears. Do not
rely on a display as evidence of freshness or a new approval.
