# Seed 91 · Can a restored shift tell whether it was accepted?

**Not if both review disks were rolled back.** An untouched pre-acceptance
set and a later set with both review copies restored to blank have the
same four disk images. The guest offered local acceptance again. This is
a failed freshness guarantee, not a supported retry procedure.

[Trial](TRIAL91.md) · [Recorded observations](../../evidence/rehearsal/restore91.jsonl)
· [Previous image](DEMO90.md) · [Read-only host comparison](matrix91.py)

## Reproduce

Use the Linux build tools and disposable QEMU setup described in
[the boot walkthrough](DEMO86.md#try-it-locally). From the repository root:

    make -j1 restore91
    python3 -I workflows/window/audit91.py evidence/rehearsal/restore91.jsonl

The first command builds prerequisites, checks the port model, starts
fresh emulations, then audits build/restore91.jsonl. The second checks
the saved evidence with the same built SQLite policy and medium. Keep
Python assertions enabled. This uses emulated IDE disks only. The
observations include synthetic labels, timings and dependent hashes
which change on every run. They contain no installed operating system,
real incidents, account data or messages.

To keep a fresh set of local test packages, select a new private
directory that does not already exist. After building the prerequisites:

    umask 077
    python3 -B x64/restore91_test.py build/snapshots91 > build/capture91.jsonl
    python3 -I workflows/window/audit91.py build/capture91.jsonl

Never reuse the output directory. The runner provisions blank media
and writes to temporary files only. It does not import arbitrary backups,
restore in place or support real devices. Each ordinary snapshot includes
the unmodified boot floppy and four whole 1 MiB volumes. Three separate
fault producers halt after verified writes and package those disks with
the ordinary **receiving** floppy; their own drill images are not
recovery environments. The manifest identifies the public source of
that floppy, its digest, snapshot, set label, ordered names, serials,
controller positions, lengths and per-file SHA-256. The log holds each
manifest digest outside its package. The harness verifies all files
before copying to new temporary paths, checks the copies and checks
the originals again after use. Keep the receipts separately; checksums
are not signatures, evidence of currentness or authorization.

## Restore decision

1. Stop the disposable guest with **F10**. Record only a halted set.
   Select a whole matching snapshot using the independently retained
   manifest digest. Check all five files. Do not mix versions. The
   file order BASE, KEEP, DESK, COPY maps to controller positions
   0, 2, 1, 3. Use only fresh disposable copies and the pinned boot
   image. On missing evidence, failed checks or a later known acceptance,
   **stop**. Establish the latest decision independently outside this
   restore set before considering any further action.
2. In this rehearsal only, with known synthetic provenance: select
   dispatch with **1**, then **Y**. Blank starts with the original
   policy. For the exact input see [the eight-report example](DEMO90.md).
   A locked prefix requires **R** to inspect, **Y** to confirm and
   **Space** for each remaining worker. **Esc** leaves it locked.
   A complete unaccepted shift needs no re-execution. Press **D**,
   then **A** or **B** for a checked, on-demand summary.
3. **F9**, then **F8** returns to the menu without carrying an approval.
   **2**, then **Y** opens local review; **R** inspects a complete
   batch and **Y** confirms that one local batch. Mere role selection
   cannot accept anything. An incomplete review is held here.
4. For a **known** interruption of review in this drill, choose **3**,
   then **Y**. Check the displayed progress and the history warning.
   **R** asks to fill only missing sectors. **Esc** cancels. A separate
   **Y** allows the verified repair. A sealed set needs no repair or
   acceptance. If provenance is uncertain, do not infer interruption
   from a partial record. Refused media must stay out of service.

## What the evidence measures

The ordinary medium is Seed 90, SHA-256
`a1c0d37740f2ad57c31a029fd7f86493a1d08a85b946e64a2284256882c537b9`.
Demand-only and original AB are the defaults. The monitor counted six
admitted reports out of eight: open B, open A, hold B, escalate A,
replay A, refuse a conflicting A result, hold B, recover A. Four
ordered proposals, one possible local batch acceptance, **no transport**.
The first five worker returns were hidden pending B's first report.
The first two reports appeared together at step six.

The release image ran in 34 QEMU sessions with 39 in-guest returns
(73 role visits) and 84 measured incident worker returns. Three additional
instrumented Seed 83 boots supplied the interrupted review disks only.
Nine work snapshots reached exactly the uninterrupted sealed bytes;
the seven unfinished nonempty prefixes needed fresh review. Repairs at
1/4, 2/4 and 3/4 wrote three, two and one missing sectors. All three roles
refused eight incompatible sets without writing. Sealed copies stopped a
duplicate. Replacing both review disks with their blank versions did not.
In separate regression cases the learned proposal changed AB to BA for
A09F B00C, but the kernel vetoed BA for A09C B00C. Both reset to original
policy on the next role visit. Neither accepted work.

**Host checks, not 729 BIOS boots.** Cartesian products of the recorded
work and review volumes gave 729 choices. Recompiled journal open logic
with host RAM and simulated read-only sectors tested each choice under
all three role definitions. An independent position-based audit checked
the return codes. Thirteen were whole states (one blank, seven locked,
one complete, three partial and one sealed); 716 were refused. All
thirteen and eight inconsistent examples were also booted. Truncation,
different set labels, swapped disks, old pairs, boot damage, marker
damage and the wrong receipt failed package validation. The host still
provisions the media and performs backup, restoration and observation.
No physical durability, authenticated freshness, remote delivery,
unattended recovery or migration readiness follows from this trial.
