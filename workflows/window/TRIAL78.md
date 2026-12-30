# Seed 78 · proposed live-input test of the same dispatch constraint

Build on the Seed 77 boot path. Keep the signed tree, supervisor
predicate, training/held-out split and time limit unchanged. Do not
expand the compiler, mailbox or model architecture for this test.

## What the previous result cannot show

Two fixed keyboard cases and distinct return markers show actual order.
They do not show useful bounded work on new inputs, or withdrawal when
cost assumptions fail. Nominal scores are not measured completion time.
Do not describe a new queue as an unseen model feature vector: the
validator deliberately enumerates the entire finite domain.

## Test boundary

- Make the decision to activate before the operator supplies either
  workload or its data. Test from a read-only image with no attached
  writable disk, network, live account or host controller. Use local
  keyboard input. Confirm actual data-dependent guest outputs, both
  privilege transitions, absence of an extra proposer call, the state
  of the active table and exact job counts. Never infer execution from
  an on-screen order alone.
- Every job operates on synthetic data not known at build time. A unit
  of work is one supervisor-dispatched bounded block. Record completed
  units separately from elapsed emulated time and host wall time.
  Count units in the supervisor, not from a task's claimed counter.
  Independently validate the result of each unit before it can contribute
  to a completion. The host reference may inspect results and drive
  keys, but must never authorize the guest, compute guest work or select
  its dispatch order.
- For an in-range job permit the declared number of units or exactly
  one extra. Require the independent hardware timer on every dispatch.
  A second extra unit, bad result, fault or timeout must stop the pair
  before another dispatch, preserve an explicit incomplete result and
  withdraw the learned policy. Do not undo completed work by silently
  rerunning a job. An operator must explicitly clear the stopped state;
  never grant resumption automatically. F10 must win over a pending
  proposal or input and must not be consumed as a rejection only.
- Freeze the candidate and the input generator before drawing nonces.
  Exercise all four in-range combinations for both a changed and an
  unchanged order from each split. Include the 4,4,8,7 counterexample.
  Compare the same data under original, approved, rejected replacement
  and restored original. Include malformed input, cancellation, first-
  and second-job overruns, loss of the proposer, stop and cold reset.
- A pass requires zero unauthorized activations, wrong results, missing
  or duplicate units or lateness regressions within the declared bound.
  Show at least one avoided deadline miss in counted work and report
  wall-time results separately, including negative results. Do not
  silently adjust the bound, discard stops or change the frozen tests.
  A successful experiment does not qualify physical or production use.
