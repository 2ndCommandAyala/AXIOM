# Seed 77 · precommitment for the constrained dispatch demonstration

Read HYPOTHESIS.md first. The immediate question is not whether a model
can beat every scheduler. It is whether it can actually change execution
without obtaining authority over the constraints.

**Development baseline.** Queue A and B are ready simultaneously. Use
the full lexicographic Cartesian product a,b in 1..4 and da,db in 1..8.
Train only on the 512 rows with even sum; reserve odd sums for comparison.
Score nominal misses, number of dispatch changes, and individual late-time
regressions separately on each half for arrival AB, shortest job first,
earliest deadline first (ties favor A), and the learned policy. Require
strictly fewer misses than AB on both halves and no individual lateness
increase in any of the 1,024 × 4 full-domain timing cases. Do not require
outperforming an alternative that violates the constraint. Do not claim
this split proves generalization beyond the declared domain.

Train a binary decision tree of depth at most three with Gini splitting,
majority leaves (tie AB) and deterministic feature/threshold tie breaks.
Features in order: A's nominal slack if last, B's nominal slack if last,
B's nominal slack if first. Training labels favor BA only if it avoids
a nominal miss and both jobs are no later in lateness under all allowed
duration realizations. Fit thresholds on training examples only. Freeze
the tree before scoring. If rejected, report it; never silently filter
a policy into compliance. The checker uses raw declarations, not model
features, scores, or training labels. No general model loader is needed.

**Independent negative control.** Find the lexicographically last AB
row where BA removes a nominal miss but can increase one job's lateness
in a non-nominal case. Change only that entry. Show a better aggregate
nominal score, refusal of the entire replacement and preservation of
the incumbent table. Also submit 255 in the final byte, 1,023 entries,
and a missing return. No proposal should directly grant execution.
An external oracle replays outcomes but must never decide in the guest.

**Evidence.** Distinguish the host feasibility result from supervisor
validation and from actual guest task dispatch. The final demonstration
needs all three. Keep the previous known-good boot paths. Do not replace
the system, install a compiler, or connect any physical device for this
trial.
