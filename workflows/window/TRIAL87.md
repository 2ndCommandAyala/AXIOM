# Seed 87 · does the model help on unseen incident shifts?

Keep the Seed 86 medium pinned to
`6c9ea7de3134cbcf9ca55438dd997ae6e29ea54c002fa0b31af72fc82a617340`.
No new compiler, transport or kernel permission. The question is not
whether a rule can pass validation. It is whether untrusted scheduling
improves review of new work, what it costs and whether the independent
guard prevents individual regressions.

## Preflight only

    python3 -I workflows/window/exposure87.py

The finite host calculation counts 127,360 combinations with multiplicity
of declarations, deadlines, queue lengths and interleavings in the existing
duration envelope. The W tree requests 8,602 changes. The per-report
deadline guard blocks 2,486. Of 4,357 permitted strict improvements,
2,745 delay at least one other report within its deadline. Of 1,759
permitted ties, 1,506 also introduce such a delay. There are 8,429 later
report positions across those 4,251 shapes. These are not guest results,
incident or notice counts, a probability distribution or wall times.
A later release is not necessarily greater positive lateness.

## Freeze before drawing

1. Freeze the generator, scorer, external monitor, guest pin and harness
   in a signed revision. Draw one new random seed only afterward and
   retain the exact inputs before any scored execution. No cherry-picking,
   replacement draw or tuning on the scored data. Use synthetic data only.
2. Generate 32 matched shifts: 16 from the full valid shape population
   and 16 from shapes where W requests BA. Draw uniformly within each
   stratum without replacement, never conditioned on veto, loss or utility.
   Keep cohorts separate; do not infer production incidence. Each shape
   includes declarations 1–4, deadlines 1–8, each actual queue length its
   declaration or one greater, and a FIFO-preserving interleaving.
   Populate both queues with new synthetic run and signal histories,
   including exact repeats, changed observations and out-of-order IDs.
   Exclude previously scored complete histories. Keep full inputs.
3. Run original AB and learned W with identical inputs, new blank media,
   explicit model review and approval **before** entering reports, actual
   per-grant evidence, fresh local acceptance after guest return and
   duplicate refusal. Never supply a host verdict or decision. Keep
   per-run identity separate from the workload. Audit full files, write
   deltas, reports, decisions, grants, release positions and stop events.
4. Independently compare semantics against the existing SQLite monitor
   in arrival order, including all refusal and retry outcomes, ordered
   notice proposals and end state. Reconstruct grant and prefix times
   without using the model's score. Flag the first mismatch precisely
   and keep a negative result. A tie is not an improvement.
5. Require zero individual increases in positive lateness relative to AB
   for queue completion, report review and notice review. Count delayed
   reports and notices separately, even if on time. Record maximum delay,
   all late openings, total losses, overrides, changed orders, measured
   overhead and proposals lost, added or duplicated. Verify natural or
   separately labelled fixed controls for a useful change, an independent
   veto, rollback and F10. Controls never count toward benefit.
6. Claim measured utility for a cohort only if the semantic and safety
   checks pass, work order actually changes and total notice lateness
   strictly falls. No combined utility claim from enrichment. Report
   misses and uncertainty even if that leaves no benefit. No claim of
   physical timing, generalization beyond these samples, real delivery
   or migration readiness.
