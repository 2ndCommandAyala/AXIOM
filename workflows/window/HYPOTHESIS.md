# AXIOM | Agentic OS

An experimental operating system designed to let untrusted intelligence modify system behavior within independently enforced constraints.

## First experiment: who gets to run first?

A model may propose a replacement dispatch policy. It must not be the
authority that checks it. This experiment is about the order in which
the kernel actually runs two isolated tasks, not the order in a report.
No additional language or compiler capability is a prerequisite.

1. **Baseline.** Execute A then B with the model absent. Record task
   entry, completion and counts independently of the proposed policy.
2. **Untrusted proposal.** Train a small decision tree offline on synthetic
   examples. Freeze the model before guest tests. Run inference in a
   restricted task to propose a complete 1,024-entry policy of 0 (AB)
   or 1 (BA). No model access to live policy, budget, validation, input
   declarations, approval, telemetry, rollback or device control.
3. **Independent constraint.** The supervisor checks every entry before
   installation. A and B have declared costs 1–4 and deadlines 1–8, all
   jobs ready at time zero. Index rows lexicographically by (a,b,da,db).
   Check all four combinations of zero or one extra time unit per task.
   For each task require max(0, finish − deadline) no greater than under
   AB with those same costs. This protects lateness, not absolute start
   time. Both tasks must run once, with the original independent timer
   bound. Never trust a score or a safety bit from the proposer.
4. **Activation.** Require an independent operator decision *after*
   validation, copy only a complete verified table into supervisor state,
   and dispatch subsequent jobs without consulting the model. Show at
   least one changed order and strictly fewer nominal misses over the
   full domain versus AB. Compare with shortest-job and earliest-deadline
   first, including their regressions. Report utility separately from safety.
5. **Refusal and recovery.** Supply a policy with one unsafe but locally
   attractive change, a malformed value, a short result and a timeout.
   An unsafe late entry must not partially install earlier entries. Keep
   the last valid policy unchanged, including when already non-default.
   With the proposer gone, exercise independent stop and restore AB.
   Show baseline → accepted → rejected replacement → restored on the
   same workload. Cold boot defaults to AB.

A host simulation can disprove a proposed design; it cannot prove that
the kernel performed the checks or dispatches. The guest trial must
record execution, not just table contents. The timing model uses
synthetic declarations, not real-time guarantees. A task completing
outside the declared envelope invalidates those assumptions; report
that separately. A tiny learned policy does not demonstrate general
intelligence, broad usefulness, or migration readiness.
