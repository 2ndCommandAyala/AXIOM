# Does F10 stop the next task?

[Plan and baseline](TRIAL106.md) · [Rejected run](../../evidence/rehearsal/rejected106.jsonl)
· [Second candidate](../../evidence/rehearsal/stop106.jsonl)
· [Ordinary operating path](DEMO105.md)

In the earlier guest, F10 cancelled selection but did not stop
evaluation. The supervisor submitted another 28, 20 and 13 evaluations
after three post-key observations. A keyboard event is not a CPU
interrupt in this experiment. The running task still has to return
or reach its hardware timer.

## Reproduce

Use the [ordinary boot prerequisites](DEMO105.md), an empty build
directory, Python assertions enabled and private synthetic regular
files only. The operating guest has no network adapter. Do not attach
physical storage. Keep stderr and any partial output, run one test at
a time and stop on error. In the isolated trials only the child
processes were denied io_uring_setup. No virtual clock scaling.

    make -sj1 ready106
    python3 -IB workflows/triage/audit106.py evidence/rehearsal/stop106.jsonl
    python3 -Bu x64/stop106_test.py >build/fresh106.jsonl
    python3 -IB workflows/triage/audit106.py build/fresh106.jsonl

The second candidate is the reproducible one. The rejected trace
comes from a different image. Inspect record 24 there: the second
sample under window reports cause 2, but result reports cause 1.
The sender first wrote "busy" and then changed it to "F10" after
recognizing the key. The fixed sender calculates the reason before
publishing it. The same predeclared scorer is used with the new
image hashes. Never combine the failed trace with a successful one.

## What the operator sees

Use the **stop106** image for normal work. Review original policy
with F8, or compiler startup with F3. Y confirms that choice only.
The operating, acceptance and recovery decisions from the previous
walkthrough stay separate. Do not use start106, source106 or last106
for work. Those images intentionally stall one worker.

* **F10 stop.** A prompt or the supervisor between tasks received the
  stop key. No automatic retry. At a dispatch boundary the supervisor
  clears the task pages and products instead of launching another job.
* **Busy keyboard.** An unexpected byte was queued before a task.
  It cannot authorize a new action, even if it is Y. A stop request
  behind another byte is not evidence of which key arrived first.
* **Compiler timeout.** or **Rule timeout.** The PIT ended a worker.
  A queued F10 must not change the first failure into a successful
  keyboard stop. Other refusals, including invalid outputs, remain
  distinct from this timer result.
* After a stop, inspect the same media from a cold boot. Do not assume
  a completed or failed message, or reuse prior authority. Missing
  acceptance evidence is a reason to reconcile, not repeat.

## Read the evidence

Each snapshot has ten integers: submissions, prompt, policy gate,
completed transitions, dispatches, first pending scan byte with
controller status in the high byte, dispatches at queue observation,
cause, phase and latest timer disposition. Cause 0 means no key-stop
receipt, 1 F10 and 2 busy. A prompt stop does not need a queue record.
The counter immediately before IRET counts launches, not completed
tasks. One build submission covers two translations. Bootstrap has
three launches before any submission. The uninterrupted checked path
therefore has 37 launches for 33 submissions. A submission can be
stopped before launch.

The first two window snapshots bracket emulator input delivery, not
the instant a human presses a physical key. For stall controls the
third field contains separate privilege checks. Count an overlap
only under the frozen rules. An inconclusive arrival stays in the
denominator. It cannot prove either immediate stopping or a missed
stop. A fresh run may land at different points. The stop receipt,
timer, later-key behavior, disk contents and traffic must still pass.

These checks cover task dispatch, not a pending sector write, UART
transmission, device timeouts, power loss or a physical emergency
stop. They do not solve compiler timing reliability, repeated
acceptance after joint restore, message authentication or migration.

## Recorded second candidate

The 72 boots produced 378 observations. Eight key-order groups stopped
before confirmation. All 28 cold returns started at inspection and
used original policy without a rule drive. Both end-to-end shifts
still recovered reply three without a new acceptance. Rewinding both
acceptance records still permitted a repeat.

All nine ordinary F10 probes showed zero more launches after the
post-input read. That does **not** mean zero after a keypress. Both
reads confirmed an ongoing chain for 3/3 starts and 2/3 source builds.
For all three rule checks, the stop had already been recorded by the
second read. Dispatch counts moved 8→9, 14→15 and 22→24 between
observations. No ordinary rule-check overlap was established under
the frozen test. The two unexpected-input samples also ended too
early to establish overlap. They stopped without granting anything.

On the deliberately stalled images all nine expiry checks stopped
with vector 40 at the unchanged programmed count 59,659. All six
key attempts there were bracketed by observed worker execution.
Those forced cases cannot qualify normal timing.
