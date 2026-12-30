# Seed 85 · one boot medium, one operator-selected role

The protected scheduler, local acceptance and recovery guests still
depend on an outside operator choosing which image to load. Remove
that choice from the host. Do not add a compiler, delivery, hardware
access, automation or model capability to do it.

## Preflight only

Build the three pinned images and run the host check:

    make -j1 build/dispatch83.img build/accept83.img build/mend84.img
    python3 -I workflows/window/layout85.py

Each existing first sector reads 16 sectors at each of three offsets.
A layout with a reserved first cylinder and three disjoint two-cylinder
slots holds all 144 payload sectors on one disposable 1.44 MiB virtual
medium. Reconstructing them preserves every byte after each original
boot sector, including padding. This does not establish that a selector
boots the roles.

## Required evidence

1. Build one read-only, reproducible, offline QEMU image. Before any
   model, worker or data write, present a local role choice including
   stop. No default role, timer selection, saved activation or host
   verdict. Require a fresh confirmation. A queued key, stale approval,
   invalid choice, escape or missing role must not launch an effect.
   Do not treat role choice as authentication or as a task grant.
2. Preserve all three existing protected payloads byte for byte.
   Confirm the intended slot, bounds and contents before entering
   exactly one role. Refuse incomplete or mismatched slots. Do not
   claim cryptographic authenticity or hardware protection. A local
   role is fixed until cold restart. No worker or proposer can make a
   role choice. Reboot never carries a confirmation or decision key.
3. Exercise the same medium across at least one full offline shift
   without switching boot files or letting the host choose a different
   disk set by role. Use only marked synthetic media in temporary
   emulation. Keep separate overlay-backed comparison runs; explicitly
   distinguish observed ownership under common attachment from the
   earlier backing-file separation. Reject unexpected writes to any
   non-owned disk, including a file protected by an overlay.
4. Compare both schedules on all eight frozen histories with the old
   roles. Require identical per-report outcomes, grant order and review
   positions, both vetoes and three actual behavior changes, stop,
   repeat refusal, dropped approval on cold restart, protected hidden
   work and no model grants in review or recovery. Include all three
   incomplete review prefixes, sealed and blank controls and a rolled-
   back work pair. No new acceptance by repair. Check complete files,
   actual write counters and guest displays, not just final notices.
5. Preserve all earlier pins, limitations and no-go. Report the role
   selection burden, dependencies removed and remaining host services.
   Do not substitute a boot menu for independent isolation, physical
   validation, a full native workload or migration qualification.
