# Seed 91 · recover a complete shift on one release candidate

No new model, mailbox, compiler or tuning. The preview failed its utility
gate. Use the unmodified [Seed 90](DEMO90.md) common medium, SHA-256
`a1c0d37740f2ad57c31a029fd7f86493a1d08a85b946e64a2284256882c537b9`,
with the original AB schedule and speculation off by default. Test how
far one integrated operating path can go. A passing role in an older
image cannot fill a missing result here.

## Preflight, not a guest result

Run `python3 -I workflows/window/portmix91.py`. File order is BASE,
KEEP, DESK, COPY. The launcher assigns bus i mod 2 and unit i div 2.
Controller order is BASE, DESK, KEEP, COPY. Check markers, set label
and controller identity before interpreting any combinations.

Use whole-volume snapshots at each completed worker and review-sector
boundary of the eight-report compatibility shift. Nine versions per
work disk and three per review disk make 729 combinations. Thirteen
match whole recorded states: blank, seven interrupted work prefixes,
complete unaccepted, three partial review states and sealed. Another
716 do not. A byte match indicates consistency only. Both review
volumes restored to blank after a confirmed acceptance reproduce the
same four disk images as the original complete, unaccepted shift.
No local classifier of those bytes can decide which history occurred.

## Required evidence

1. From a blank, uniquely labelled set, enter the eight reports in
   [the compatibility trace](../triage/SHIFT76.md). Require the SQLite
   reference's eight decisions, six admitted reports and four ordered
   proposals. Verify actual worker order, every display prefix,
   stop and disk ownership. Keep a single local batch acceptance
   distinct from four remote effects. There is no transport.
2. Archive complete virtual media only while quiescent. Build a private
   recovery package with source revision, boot hash, ordered media
   manifest, lengths, snapshot label and independent checksums. Restore
   only to fresh temporary files. Prove originals remain intact. Test
   truncation, conflicting labels, swapped volumes and stale pairs.
   A host helper may provision, back up and observe; it may not issue
   guest verdicts or supply permission. Report that dependency.
3. Reboot after each completed-grant prefix and require fresh review
   before remaining work. Include idle, cancellation, explicit demand
   inspection, role changes and independent halt. Compare every final
   byte and result against uninterrupted execution for the same set.
   Exercise a model-requested change and a veto as separate regression
   controls. Neither can confirm acceptance or survive restart.
4. Compare actual recorded snapshots to the predicted 729 combinations.
   Check every combination against the release journal logic. Report
   host checks separately from BIOS boots. Boot the thirteen consistent
   states and representative inconsistent pairs covering both work
   disks and both review disks. Interrupted review must require a new
   confirmation and fill only missing sectors. Use fault fixtures only
   for producing interrupted storage inputs; report any instrumented
   producer separately. The receiving roles must use the pinned image.
5. Test duplicate refusal while acceptance survives, and retain the
   counterexample after both review disks are restored. Demonstrate
   the ambiguity, not a fabricated freshness guarantee. No real effects.
   If an operator knows a later acceptance existed, require an independent
   checkpoint outside the restore set or stop; never recommend retry on
   absent evidence. State what protection is and is not enforced.
6. Publish outcomes, failed runs and supported restore instructions
   with reproducible evidence. Keep the full safety, standalone boot,
   hardware and migration gates open. No live cutover.
