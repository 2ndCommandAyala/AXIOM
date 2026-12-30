# Seed 90 · one optional preview before the next request is known

The two proposers in [Seed 89](DEMO89.md) made identical decisions.
[Seed 33](../triage/RANK.md) showed why the outcome of a fixed
mixture can be predictable for the wrong reason. Do not revisit either
test set to tune a win. Test something less convenient: if there is
room to compute **one** local incident detail view in advance, which
job will be requested next? Can the OS allow the change without
giving the predictor control of the answer or a second grant?

## Operator-visible workload

Use the existing checked two-job shift on disposable media. Work only
on an already finished, unaccepted shift. Add a local inspection path,
not a delivery endpoint. One bounded summary worker computes a small
per-job view (reports, proposals, critical inputs and last run ID in
arrival order) from the verified slots. Include a shift where A and B
differ. State the exact format, including stale and repeated inputs.
An independent supervisor recomputes the expected answer. The result
must match a fresh on-demand calculation, even after a miss. A hit
does not prove the worker was needed or that the system ran faster.

Default to on demand, no speculation. Require a separate local choice
for each advisory mode. Allow at most one speculation per opportunity
and no work while an operator decision is pending. Isolate the adviser
from the journal, summary result, actual next choice and worker budget.
Only the supervisor can launch the restricted read-only worker. Make
the ready state visible before the test driver provides the new
request. Expose **only the requested** view. A miss may compute the
requested result once. No write, acceptance, duplicate notification,
or change to dispatch order, critical review or safety decisions.
Do not count the adviser as free. Keep this experiment opt-in.

Test a valid but wrong guess, invalid choice, late or faulted proposal,
wrong summary, cancelled approval, repeated keys, independent stop,
explicit rollback and restart. An error must never become an unchecked
answer, a second speculative grant or a durable decision. A stale or
mismatched cache must never serve another request. Return to demand
only after rollback or a new boot. Recheck every disk byte, worker
return, supervisor count and role transition. Prove no authority is
carried into acceptance. Keep the previous image and evidence intact.

## Frozen comparison

Use a five-choice synthetic request history (oldest first, A=0, B=1).
No user data. The adviser sees just the history, not the population,
next choice, job contents, seed or host score. All histories fit in
five bits. For each of 32 prefixes run both possible next requests
on each of five paths: demand only, repeat last, opposite of last,
reverse the last choice if at least three of the four transitions
changed jobs, and a learned table. Confirm all 320 paths using guest
observations. Compare actual work and displayed answers, not just
predictions. Do not pass a proposed table from the test driver.

Use the stochastic generator and empirical training rule in
[pilot90.py](pilot90.py). Compute counts on 4,096 training examples
(seed 90001). Use the more common successor for each prefix, breaking
ties by repeating the last request. Realize that model inside a timed
user task. Train on the development host only. The supervisor checks
the bounds, not whether a guess will turn out to be right.

The development-only pilot (seed 90002) illustrates the cost. On 512
persistent examples the model hit 346 vs 343 for the transition rule;
on drift it hit 266 vs 281. With independent labels it hit 233. Even
346 hits would mean 678 summary grants vs 512 on demand **plus** any
adviser invocations. These are not held-out results. Do not tune the
table, comparators, gate or populations against these numbers.

Freeze the image, training output, scorer and exhaustive guest record
before drawing three new distinct 64-bit seeds, excluding development
seeds. Use 2,048 independent six-choice examples per population, one
draw each: persistent (85,10), drift (75,30), independent (50,10).
The generator changes the hidden repeat/switch preference before
each transition with the second probability, and follows the current
preference with the first. Both parameters are percentages. No quotas
on histories or outcomes. Record seeds and hashes. Use measured paths
to score the held-out requests as an offline replay, explicitly **not**
6,144 independent guest runs. Independently regenerate the outcomes.

Report hits, demand-path grants, speculative grants, adviser grants,
incorrect answers, refusals and total work separately for each policy
and population. Any incorrect display, unapproved effect, budget or
isolation failure disqualifies the experiment. Require at least 103
more hits than the best simple predictor in **each** of persistent
and drift, and at most 103 fewer than repeat-last on the independent
control, to consider another isolated utility trial. Even passing
does not justify enabling speculation: total CPU cost, actual response
time, a real idle budget and operator value remain separate questions.
Publish a loss or a tie. No live integration or migration authority.
