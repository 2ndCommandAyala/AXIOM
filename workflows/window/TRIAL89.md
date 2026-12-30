# Seed 89 · can we tell the learned policy from a simple rule?

Seed 88 established an independent constraint and a cost, not an
advantage attributable to learning. Treat the learned and hand-written
proposers as equally untrusted. Do not add another compiler stage.

## Prediction and its scope

Run `python3 -I workflows/window/equiv89.py`. This is a host prediction,
not an observed guest result. W proposes 161 swaps in 1,024 entries.
A rule that simulates both orders for each of four duration pairs, never
increases either job's positive lateness and requires some strict gain
proposes exactly the same 161 swaps, including on the 512 rows not used
for fitting. The training labels themselves came from a known rule.

Why this happens: when A moves behind B, it cannot finish earlier. With
positive durations its lateness can stay unchanged for every duration
only if A can still meet its deadline at maximum combined duration.
Moving B first never hurts B. It strictly reduces B's lateness in at
least one case exactly when B would miss its deadline at that maximum.
That is exactly what the two thresholds in W test. In this domain
matching unseen rows is not evidence that learning is necessary.

## Required comparison

1. Keep Seed 88 and its results intact. On one new read-only emulated
   medium offer W and a clearly identified direct alternative. Run each
   in a separate, equally bounded user invocation, with no host verdict,
   model data in the rule, or supervisor policy read by either task.
   Compute the direct table inside the guest; do not embed a lookup of
   expected answers. Keep both independent supervisor checks and the
   operator's final decision unchanged. Check the actual bytes executed.
2. Capture all 1,024 proposal entries before approval and the installed
   entries afterwards. Require no active changes or writes on proposal
   alone or cancellation. Check repeat proposals of an equivalent table
   against a non-default incumbent in both directions. Distinguish
   provenance during review without attributing a saved table to an
   author that the journal cannot identify.
3. Challenge both paths with a late unsafe entry, a malformed value,
   a short return and a timeout. Keep the incumbent and media intact.
   Verify grant counts, independent timer use, task revocation, F10 and
   original-order restore. Show that even a table meeting queue limits
   can lose a requested swap at the critical-review check.
4. Compare actual grant order, each worker return, arrival decisions,
   review positions, total loss, notice stream, checked journal contents,
   acceptance and refusal of duplicates using the frozen Seed 88 shifts.
   Cover broad and requested samples separately, plus a known gain,
   critical veto and rollback. Account for label-dependent bytes by
   independently rebuilding each expected disk. A matching hash alone
   is insufficient. Retain the independent SQLite comparison.
5. Report proposer size and measured cost separately from behavior.
   Do not treat emulated timings as a physical guarantee. Disclose any
   mismatches, rejected inputs or interrupted runs. Equal outcomes mean
   **no demonstrated advantage from learning here**, not that a model
   could never help or that the supervisor is unnecessary.

Use only disposable virtual storage and synthetic inputs. No changes to
running integrations, no new communication, no claim of readiness. If
the policies tie, do not tune on these samples to claim a win. Move to a
workload with genuinely uncertain outcomes and an independent comparator.
