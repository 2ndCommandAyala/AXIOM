# Seed 96 · separate paired-write qualification

## Why the first image is held

The first signed image (9aacc8d) is unqualified. All three mixed
stop cases recorded (5,6,6), one worker arm and an unresolved intent.
No second worker started, but none of those submissions proved overlap
before count 6. Keep the original result and its failed assertion.
Do not redraw, pool samples, change the scorer or call it a pass.
All 227 original artifacts reproduced. The failure is a timing-evidence
gap, not evidence of excess dispatch.

A distinct inter-copy problem matters for recovery. The sender verifies
a write before returning from the device routine, but before issuing
the matching write it rechecks only the reservation and target, not
all prior evidence. A change after verification can leave a second
modified disk despite eventual refusal.

[Host adapter](split96.py): 16 appends in the eight-position example.
After the first successful simulated write invert byte zero of one
sector, separately for all five volumes and indices 0 through 20.
All 1,680 cases returned failure, but 1,312 had already written twice.
Only 368 stopped after the first write. All 16 unchanged controls
completed exactly two stores. This deterministic adapter uses synthetic
arrays, replaces ATA transfer and identification, and exercises the
journal logic, not physical storage or an emulator measurement.

## Gate for a different image

Build a new dispatch journal that validates the exact expected split
before the second store: read back the new primary sector, both prefixes
and empty tails, review volumes, markers and reservation. Match against
the protected cache and freshly encoded pending value. Stop on any
disagreement before the second write, even where the original image
would eventually refuse. No format change, repair, retry or clearing
an old slot. Additional reads cost time. They cannot prove freshness,
eliminate the gap between a read and its use, or guarantee atomicity.

Require all 1,680 stopped after one write and all 16 unchanged controls
committed twice with identical bytes. No host changes to the five
ordinary guest devices during a shift. Pin the new image and rerun
the entire [fixed matrix](TRIAL96.md) once as a separate qualification,
including the unchanged before-six timing criterion. Do not combine
the results or substitute a demonstration from a different image.
Retain old and new artifacts, observations and assertions separately.
A release also requires a separate clean archive run meeting the same
gates. An inconclusive run is not a pass. No tuning on timing data.
