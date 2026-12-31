# Seed 103 · a receipt without a host byte relay

An experiment in communication continuity, not a transport for live
messages. Work only on synthetic data, two network-disabled emulated
PCs, disposable marked files and a Unix-domain socket in a private
temporary directory. No host serial port, IP listener, remote endpoint,
user data or real recipient. Keep the Seed 76 and 102 baselines.
The shared mailbox and virtual wire remain host-provisioned. This does
not yet combine the newer grouped policymaker with this older exchange.

## Preflight observations

The [earlier trial](../../x64/shift76_test.py) used a Python relay. Removing it while
keeping the two guest programs fixed did **not** work in one continuous
boot. Acceptance was durable. An early automatic reply was refused.
A fresh reply-only request was also refused. With local emulator UART
tracing the sender saw 0x58 and 0x36 as first bytes on the two reads;
the expected start was 0x41. The sender wrote no receipt. This shows a
framing problem; the exact buffering cause is not established. Do not
treat acceptance or seeing the peer emit a reply as delivery.

A subsequent rehearsal kept the same mailbox file after a missing
receipt, shut down both guests and reconnected on a fresh virtual
wire. It obtained a new reply with **zero additional acceptance
writes** and closed the first notice. Another feasibility run used a
changed recipient which sealed acceptance without immediately
transmitting. Explicitly requesting its reply after the sender opened
review completed four notices without a restart. The sender wrote
16 sectors and the recipient eight. The preloaded synthetic sender
history, absence of separate recipient progress and absence of
interruption tests make this a feasibility check only, not a pass.

## Required test

* Keep the sender's private rule and incident files inaccessible to
  the recipient. Build both guests from reviewed source; confirm the
  image hashes and no NIC. The host may enter synthetic keys and
  observe status and disk bytes. Connect the emulated UARTs directly.
  Never read and reinject the application frame. Distinguish bytes
  on the wire from the mailbox record and either party's local state.
* Make the fresh offer, local acceptance, fresh reply and sender
  receipt different decisions. No role may write another role's
  sectors. Check the exact transfer prefix and marker for each rank,
  and prove the no-wire case cannot create a sender receipt.
  Start with actual synthetic keyboard intake on original and checked
  schedules, not just a pre-populated outbox. Prohibit silent retry.
* Give the recipient a private retained progress volume outside
  sender and shared-mailbox rollback. Require exact agreement and
  visible operator review before reconciliation. Describe and test
  the unavoidable ambiguity when **all** evidence is rewound.
  Include stale, conflicting, blank and missing media, and rejection
  of an old protocol. No export to a network or external device.
* Check normal exchange, cancellation, F10, stale/early bytes, loss
  after acceptance and after reply, cold restart and interrupted
  writes at each new transition. Detect duplicate acceptance and
  premature closure independently. Drop the third of four replies
  with a genuine disconnect or a documented guest fault fixture.
  Require new authorization before a reply after reconnection.
* Independently reconstruct exact disk-state transitions, visible
  progress and per-role write counts. Include every failure. Compare
  the baseline relay and the direct link; measure operator actions,
  boots, waits and bytes rather than claiming communication parity.
  No promotion, live migration or claim of physical validation.

## Development failure, before the signed full run

The ordinary TCG rehearsal produced 37 complete records. During the
next case (notice 2, cut 5), the ordinary sender on restart showed
"Safety stop." instead of the initial selection screen. The six
control words were zero. The first saved user frame had vector 32
(task return, **not** IRQ0), IP 0x110013 and result 0; the five
remaining frames were zero. No clock receipt or end-of-boot counters
were sampled for the failed start. Cause unknown. Do not infer a
timeout, a successful recovery or zero writes from this partial case.
Complete development records SHA-256:
`ce5a8050aafbb7e9a21efe1a5c229dfeb834d7b52087beb46ca0b0b2b29ab22a`.
A draft offline check originally expected the disconnected sockets
even after the prescribed reconnect. The actual sequence to verify
is disconnected sender and peer, then connected sender and peer.
The first 37 records were rechecked without regenerating them.

Retain the ordinary clock, unchanged images and scheduler limits for
the signed test. Log raw startup clock records on a repeat stop.
Require all four ranks at all eight cut boundaries, four complete
keyboard shifts, all refusal and control paths, and an independent
public archive run. Do not retry a failed delivery or omit failed
runs. An exploratory instruction-count-clock check is not an ordinary
clock pass. A complete functional run cannot qualify reliability.
