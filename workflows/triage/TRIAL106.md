# Seed 106 · how much work continues after F10?

[Ordinary boot](DEMO105.md) stops at prompts. During a chain of user
tasks the keyboard is not an interrupt. Test whether an operator can
stop further dispatch while the chain is still in progress. This is a
supervisor control, not a model decision or a replacement for the PIT.

## Exploratory baseline, frozen before the run

Use the unmodified normal Seed 105 sender with the signed reference
hash, ordinary-clock QEMU, no NIC, child-only I/O restriction and the
same disposable six-event, three-acceptance, two-receipt set. Review
the compiler, build the rule, approve the test and send one F10 at
each of three targets in separate boots: 2, 8 and 16 completed rows.
No handoff. No slow worker or guest instrumentation. No redraw.

Record submission count, prompt, test state and completed rows just
before and just after QMP key delivery, and at halt. Count overlap
only when **both** reads show the ongoing test (state 0x7032), no
prompt and a completed count at or above target but below 32. Other
arrivals are inconclusive. Report each one, including any machine
failure. The submission counter includes one build, then one per row;
subtract the post-input reading from the retained halt reading to
count subsequently submitted evaluations. Do not conflate submission,
actual launch, keyboard sampling and wall-clock latency.

## Candidate requirements

* Check stop at supervisor boundaries before another user dispatch,
  including bootstrap, the two source builds and the independent
  32-row test. Do not let buffered confirmation authorize a later
  choice. Preserve task deadlines, revocation, the first failure
  reason and separate inspection and original-policy choices.
* Count actual dispatches separately from submissions. Compare both
  key orders at initial confirmation, source build, test and selection.
  Require at least one confirmed in-progress sample at each claimed
  boundary. Separate ordinary-image measurements from instrumented
  worker controls. Report timing misses instead of redrawing.
* Do not claim a running task is interrupted by a keyboard poll.
  Once F10 is observed, no further user launch, write, wire traffic,
  grant, fallback or retry. Verify CPU halt, page permissions,
  products, counters, immutable media and later-key behavior. Reopen
  the same files at cold inspection. Exercise a genuine timer expiry
  as well, including stop queued while the worker is active.
* Repeat the ordinary original and checked shifts, lost-reply
  continuation and joint-restore counterexample. Pin and rebuild
  all earlier images. Freeze the candidate, trial counts and an
  independent scorer before the fresh qualification run.
* Keep I/O interruption, automatic recovery, reliable wall-clock
  bounds, hardware qualification and migration as separate gates.

## Exploratory result, not qualification

The three predeclared normal-image samples all overlapped the test.
The completed-row counts bracketing F10 were 2→3, 8→11 and 17→18.
The submission counter just after the key read 5, 13 and 20. All
three halted only at the selection screen with 33 submissions, so
**28, 20 and 13 additional evaluations were submitted**. No policy
was selected, and there was no disk write or transmission. This fails
the desired stop behavior even though the eventual halt was clean.

A disposable assembly probe checked for queued keyboard input before
each launch, revoked all user pages, cleared the products and stopped
on any pending byte. It recorded the first queued byte and counted
dispatch immediately before IRET, separately from submission. It kept
the original supervisor, compiler payload, timer and existing prompts.
This conservative probe still reports the generic safety-stop message;
it is not an operating candidate.

At the same targets the completed rows bracketing F10 were 2→4, 8→10
and 16→17. Both samples in each pair showed active testing. Launch
counts after the key and at halt were 9→9, 16→16 and 23→23. The
submission counts were 6→6, 12→13 and 19→20. The latter two submitted
a new test but did not launch it. No further launches *after the
post-input sample* does not mean zero work after physical keypress.
The probe recorded byte 0x44, remained halted after additional keys
and left no user-accessible page. The uninterrupted control reached
32/32, 33 submissions and 37 launches. Each of the four cold returns
reached inspection and selected original without the rule drive, with
no writes or transmissions across these eight boots.

Before qualification, give a distinct operator reason, separate F10
from other busy input, protect the original timer failure reason and
confirm the exact point where a pending submission becomes a launch.
Keep the full candidate requirements above, including negative controls
and the two end-to-end shifts. No release or migration claim.

## Frozen qualification schedule

On one uninstrumented sender with counters in the release image, use
one group per key order (F10+Y and Y+F10, both down before release)
at compiler launch, source approval, test approval and selection. These
are chords, not evidence of stopping already confirmed work. No change
in submission or dispatch count is allowed. Use three separate normal
boots to target bootstrap after its first launch, three for translation
after launch four and one per transition threshold (2, 8, 16). Send
unexpected A and buffered Y in two more tests at threshold 8. Require
a busy stop, never a grant. Observe six later keys after every stop.

Freeze three **separate** spin images: first bootstrap, first source
translation and last evaluation. One unprompted expiry and two F10
attempts on each. Require the real timer vector, identical deadline
and timeout reason, not a key-stop receipt. Claim a confirmed worker
overlap only with CPL 3 on both sides and the targeted invocation
armed in both supervisor snapshots. In ordinary trials measure the
chain, not CPL: both reads must show no prompt or stop, within launches
1–2 for startup, 4 for source or unfinished testing at/above the row
target. Late observations stay inconclusive. Report counts per stage
even if no timing claim is possible. Never substitute an instrumented
result for a missing normal overlap. Stop observations are not input
delivery timestamps. Report additional post-key launches independently.

The retained dispatch count cannot advance after a queue observation.
Stop means HLT, no user grant or task pages, erased work buffers, no
extra effect and no state change after later keys. Reboot each of the
28 stop cases on the same files; verify inspection, original policy
without a rule drive, and F10. Then run both ordinary shifts, loss and
fresh recovery of reply three, separate rescue checks, and three
restore rounds. 31 records, 72 boots per full run. No reroll of a
miss. Score fresh runs separately. A failed run is never a precursor
silently omitted from reported results.

## Candidate A rejected; candidate B frozen

In case 24 the first candidate exposed stop cause 2 (busy) before
writing 1 (F10) to the same word. At both reads the first byte was
0x44, submission count 7 and dispatch count 10. No extra launch or
write followed detection, but the scorer correctly rejected this
contradiction. Keep the entire failed trial separate. The second
candidate classifies in a register and publishes one aligned word.
Same task payloads, driver and audit logic; only the four image
identifiers change. Repeat the complete schedule on new files.
