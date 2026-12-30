# Seed 97 · a second shift without reusing the first receipt

Can the same offline guest start a second, independently authorized
shift, use a different policy and leave the previous decision intact?
Use the existing protected kernel, local model, bounded run and
recovery code. Do not give the host or model a way to select a lane,
inherit a policy or manufacture a receipt.

## Preflight only

[96B cold probe](../../x64/reopen97.py): three role selections with
the normal sealed batch; three more with a different complete set,
including its markers, simply pasted beyond sector 20. Same eight-digit
set label in each pair of batches. On each open try D, four digits,
Enter, R, Y, B, Y and Space. Work and review remained already accepted;
repair remained sealed. Six halts, no new workers or writes. The old
format looks only at the first area. An early private display check
used a report row instead of status row 3. The stored observations
use the corrected status check. No second guest shift has run yet.

[Read-only host experiment](lanes97.py): keep markers at sector 0.
Preserve 1..20. Treat 21..40 on each of the same five disks as a
possible second area. No per-set current pointer. Require the first
opening to reconstruct a matching, fully accepted history in all
roles. Start the second examination with an empty volatile page. The
adapter uses the same journal code but replaces I/O and inspects
previously generated synthetic media. It neither writes nor grants
a second shift.

The first two candidate predecessors have the same label and visible
notices, but one different report. For each of these and an incomplete
first acceptance, enumerate 9 x 3 x 9 x 3 x 2 second-area snapshots
(two work lengths, two review prefixes and checkpoint absent/present).
For every snapshot compare three roles both with and without checking
the predecessor field against the reconstructed first history.

* With the correct predecessor, 13 of 1,458 snapshots agreed with a
  supported opening, including one sealed second copy. A supported
  state can be locked or repair-only. It does not imply permission.
* With a different sealed predecessor, ignoring the field still gave
  those 13. Checking it retained just the empty second area. All
  12 nonempty cases stopped. No opening with an unsealed first shift.
* On a sealed second area, editing one predecessor byte and the matching
  complement in each of 37 sectors at all 56 offsets produced 2,072
  refusals. Eight odd prefixes returned unresolved and eight mismatched
  intent copies refused. A retained reservation with four rewound areas
  refused. Rewinding all five second areas made them look unused.
  Keep this as a negative control, not a freshness or delivery claim.

    make -j1 paired-ready96
    python3 -B x64/reopen97.py > build/reopen97.jsonl
    python3 -I workflows/window/audit_open97.py build/reopen97.jsonl
    python3 -I workflows/window/lanes97.py

## Proposed two-area contract

Reserve bytes 200..255 of every nonempty second sector, with the
existing matching complements at 456..511. Eight bytes AX97NEXT,
one length, four job parameters and lab byte, one request flag, one
manual switch, ten three-byte input triples, and ten order bytes.
Use the zero-padded original slots in arrival order. Preserve and
verify the ordinary label separately. Reconstruct the entire predecessor
by the checked journal rules before comparing this field. It describes
the original inputs and order for this deterministic role, not operator
identity or authority. This is neither authentication nor protection
against a coordinated rewrite, whole-set restore or device replacement
between checks. Reject unsupported formats, inconsistent copies, an
unsealed predecessor and gaps. Never clear an old sector to make room.

## Required before claiming guest continuity

1. Freeze the exact operating image, cases and independent scorer before
   scoring. Preserve the earlier controls and cold outcomes. One process,
   image and five devices through input, acceptance, transition, a new
   input and second local acceptance. No relaying results, changing
   media or host restart during a scored pair. No external effect.
2. Require a deliberate local selection for the second area and fresh
   confirmation. No writes or workers just from selecting an area. No
   stale Y, R, F8, previous grant, learned activation, review offer or
   partial input survives the boundary. Explicitly identify the active
   area in the UI. Keep the first receipt and history readable. Do not
   silently start a third shift.
3. Test original then learned, learned then original, critical veto,
   renewed and withdrawn orders. Include an identical repeat with a
   distinct local choice. Independently verify inputs, executed order,
   exactly-once positions in uninterrupted shifts, role transitions,
   worker returns, released notices, demand summaries and local decisions.
   Recheck the original bytes and second-area counters after each change.
4. Interrupt the transition, either copy of the first new intent, the
   first result, and all five acceptance writes. Exercise F10, pause,
   F9, pending reviews and fresh starts. Hold unresolved intents, refuse
   mismatches and require a fresh local decision for repairable reviews.
   Retain timed-stop and rollback limitations. No timer or model can
   authorize automatic retry. Do not pool failed timing evidence.
5. Treat this as a two-shift synthetic limit. It is not unbounded
   operation, real private state, authenticated communication, physical
   qualification or a migration recommendation.

## Frozen guest matrix

[Driver](../../x64/two97_test.py) · [Independent audit](audit97.py) ·
[Selector and image binding](../../x64/device97.py) · [Prior score](earlier97.py).

Four emulator processes, one pair per process. Use the three-report
timing example except for the two-report critical veto. Pair original
then renewed; manual withdrawal then original; critical veto then
manual withdrawal; critical veto twice. Pause after position one every
time. For a requested policy either validate it again or confirm
explicit withdrawal. Inspect both jobs, leave a pending review, return
and approve once. Between shifts cancel selection, try stale keys,
abandon partial input and check neutral state. At the end select each
of the six roles. Require 21 unique positions within their respective
shifts, 16 summaries, 8 local decisions, 124 verified sector writes,
56 guest-controlled restarts and no media or host intervention.

Nine separate test-only images halt immediately after each of the
first four work writes or five review writes of shift 2. Reopen the
observed bytes under the ordinary image. Hold the unresolved intent;
never retry. The optional repair role can fill 3, 2 or 1 sectors only
after a fresh decision. Reopen the sealed first shift after each cut.

Check F10 before confirmation, a changed predecessor with identical
notices, incomplete first review, changed predecessor field with
matching complement, retained reservation with lost ordinary reviews,
absent first history, first-area reopening over surviving second work,
and coordinated rollback. The last must reproduce the old limitation.
The unchanged prior shift matrix runs on this new image and selector;
its offline score differs from 96B only by image name and digest.
Require live-worker overlap as well as mixed-stop, dispatch, review and
repair timing evidence in both the signed and archive runs. Do not
pool attempts. The cold test fixtures are not physical power-loss proof.
