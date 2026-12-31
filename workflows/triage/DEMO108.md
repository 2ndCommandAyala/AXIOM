# Which side needs to act after a stop?

**Preserve the whole set and inspect both sides.** F10 is not undo.
The sender can know what was published without knowing what the
recipient already accepted. An acceptance is not a receipt and
neither proves that anything happened outside these two guests.

[Trial plan](TRIAL108.md) · [Recorded cases](../../evidence/rehearsal/handoff108.jsonl) ·
[Incident recovery](DEMO107.md) · [Direct link](DEMO103.md)

## Recover notice three

Use send108 for the ordinary sender and peer108 for the recipient.
Keep the incident disks and rule book with the sender. The recipient
has only the cooperative mailbox and its own private record. Use the
original104 rescue image to inspect the sender without a compiler or
rule book. Do not swap a valid disk for a backup just to clear a stop.
If identity, history or freshness is uncertain, halt and reconcile
with an independent record. Never retry automatically.

On the ordinary sender inspect first. F8 then Y chooses original
policy on this boot; F3 then Y instead starts a compiler, not a grant.
F2 opens the outbox. Space refreshes; no approval carries across a
reboot. Check the shift and notice identity on both screens.

* **Incomplete offer:** sender T reviews the offer. Y writes only
  what is missing. Refresh the recipient before review.
* **Offer sealed:** recipient R reviews. With no private decision,
  ACCEPT requires Y. Intent only is not acceptance: FINISH requires
  another review and Y before sealing. If a private seal survives,
  PUBLISH writes the missing shared copy, not a second private seal.
* **Acceptance visible:** sender R requests a reply. Recipient R
  reviews REPLY ONLY and Y sends it, without changing either disk.
  Only then should the sender confirm with Y. Even if the first
  receipt sector is present, approval without a matching reply must
  leave the receipt incomplete. Reconnect and request a new reply.
* **Receipt complete:** inspect the counts and next notice. Do not
  repeat a completed decision because a success screen was missing.

The keyboard is checked before issuing a new write, not between
the words of an issued command. A pending Y or A at this boundary
is not approval. A stop may come after a completed write or a sent
request. These checks do not establish a physical stop time or
cancel traffic. Request numbers restart at boot; this is not an
authenticated transport. Restoring both acceptance records together
can still repeat a private acceptance.

## Repeat the synthetic test

Use [the offline prerequisites](DEMO105.md) with assertions enabled,
in an empty source archive. No NIC, physical disk, live incident,
infrastructure or host reply relay. Use disposable regular files.
Keep stderr and failed trials separate. Never operate with the
eight cut images or the three stall images: these are test fixtures.

    make -sj1 ready108
    python3 -IB workflows/triage/audit108.py evidence/rehearsal/handoff108.jsonl
    python3 -Bu x64/handoff108_test.py >build/fresh108.jsonl
    python3 -IB workflows/triage/audit108.py build/fresh108.jsonl

The recorded run used the ordinary QEMU clock, an isolated test
environment without io_uring_setup and separate core placement
(driver CPUs 0,2; QEMU 1,3). For equivalent placement on a matching
machine, use taskset for the driver and a QEMU wrapper that runs the
real emulator under taskset on the other core. Do not assume a
different machine has that topology. The two reads bracket host key
submission, not guest observation. Report actual overlap for each
position and all misses, even when the functional audit passes.
