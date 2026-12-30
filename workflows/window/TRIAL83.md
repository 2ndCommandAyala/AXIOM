# Seed 83 · a scheduler cannot authorize acceptance

## Why a second record matters

In [Seed 82](DEMO82.md) a fresh approval could repeat a completed grant
if the operator restored both earlier disks. A separate record of
**accepted** work could bound that failure. Do not silently equate
"computed", "reviewable", "accepted" and "sent".

An ordered notice list is not an input identity. For the eight fixed
Seed 82 histories, change exactly one observation to one of its three
other signals, leaving cost, deadline, job, number and position alone.
The independent host monitor and wire reference agreed: 32 of 123
changed inputs yield exactly the original ordered (job, run, action)
list. For instance A09F and A09C can both open the same incident.
This is a host preflight, not a guest result. From the root:

    make build/triage.so
    python3 -I workflows/window/preflight83.py

## Frozen comparison

One synthetic shift per new set of local disposable media. Reuse the
bounded guest, guard and reconstruction path. No compiler work, model
retraining, host admission decisions, real disks, network or delivery.

1. Separate the scheduling guest from an offline review role that has
   its own durable progress. The scheduler cannot write acceptance;
   the reviewer cannot grant a worker or change the incident pair.
   Document the actual mechanism of separation and any reliance on
   cooperative emulation. Check the bytes and per-drive writes of both
   roles. No host or model verdict and no shared live writer.
2. Make acceptance an explicit, inspectable operator decision on a
   **complete**, independently reconstructed shift. Bind the local
   evidence to a fresh set identifier, exact ordered synthetic input
   and derived decisions, not just the visible proposals, a model score
   or a counter. Keep raw inputs inside this synthetic lab. Do not
   export them to a notification service. A scheduling approval, a
   restart, a stale key or choosing original AB must not authorize it.
   Model absence must not prevent inspection, refusal or F10 stop.
3. On all eight fixed shifts, compare manual AB and guarded proposals
   where applicable. Score work order, per-arrival deadlines, decisions,
   proposals, accepted records and attempted duplicates separately.
   Preserve the hidden gap and the per-shift veto examples. Require
   zero accepted differences for equivalent work, one acceptance at
   most per set, and no duplicate on repeat inspection. Show both a
   real model-directed change and an independent refusal. Include the
   A09F/A09C pair plus at least one same-notice variant per history.
   Reusing an identity for other input is conflict, not a receipt.
4. Restore every earlier complete-grant prefix of both working disks
   after acceptance, retaining the independent record. Before any more
   work, require a visible stop or a proven up-to-date completed view.
   Compare to Seed 82's repeated grant. Stale, absent, partial, changed
   or conflicting media must not authorize a new effect. Exercise
   interrupted persistence, cold boots before and after confirmation,
   cancellation, stop, and replacement during review. Never infer a
   completed effect from an uncommitted intent. No automatic repair.
5. Demonstrate and report the limit when **all** evidence is restored
   together. Without a trusted freshness source no local comparison
   can promise exactly-once effects. Measure lost availability and
   separate computation before acceptance from repeats after it.
   A local review record is not a remote receipt or a migration pass.

Keep Seed 82 reproducible. Publish source, test procedures and the
synthetic evidence only after full rerun and review.

## Attachment preflight, not an acceptance result

QEMU 11.1.4 refused a read-only block node on ide-hd. In two isolated
boots of the **old** Seed 82 image, temporary overlays let the guest
finish a partial shift with write counts (2, 2, 0) on the two masters
and a primary slave. After exit all three backing files were unchanged.
A second boot read the original locked shift with counts (0, 0, 0).

Use sequential, single-writer phases with an independent persistent
owner for each file. A disposable overlay protects backing bytes, not
the transient guest view. Require **zero** observed write operations
on every non-owned device in the trial itself. Do not claim hardware
write protection, live synchronization or independent trust in the
host. Preserve any uncertainty as a stop, not as an invitation to
replace evidence with an empty volume.
