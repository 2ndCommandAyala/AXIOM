# Seed 90 · one optional preview, no authority to answer

After reopening a complete but unaccepted incident shift, an operator
can choose to compute one detail view before asking for A or B. A
separate timed task gets only five history bits. Its answer can change
which summary worker runs first. It cannot set a budget or supply the
displayed value. The kernel checks each worker result against the
original slots, checks the journal and review progress again and never
uses the guess as the request. A miss discards the unused view.

## Try a hit, a miss and a refusal

Use the [disposable offline launcher](DEMO86.md#try-it-locally) and
replace both occurrences of `build/return86.img` with
`build/preview90.img`. Use only temporary emulated disks.

1. **1**, then **Y** selects dispatch. Leave the original schedule in
   place. Press **D**, type `4387010020091109301020102010011030110`,
   press **Enter**, then press **Space** seven times, waiting for
   confirmation each time. This is an eight-report synthetic shift.
2. When complete, press and release **F9**, wait for the prompt and
   press **F8**. Select **1**, then **Y** again. Only a reopened
   complete shift with no acceptance in progress offers this feature.
3. **D** waits for a request without starting work. **A** displays
   `A 05 03 02 0B demand`. Press **P**, type `01011`, then select
   mode **4**. Check the history and mode. **Y** approves one guess.
   Wait for *Ready* before pressing **A**. The same numbers now end in
   *hit*. Prepare the same history and mode again but request **B**:
   `B 03 01 01 0A miss`. The calculation for A cannot answer B.
4. Modes **0–4** mean demand, repeat-last, opposite, transition rule
   and learned table. Modes **5–9** are drills: invalid prediction,
   timeout, fault, incorrect summary and altered cached value. For
   mode **9** enter history `01010` and request **A** to exercise the
   stale-value refusal. **F4** restores demand only. **Esc** cancels
   an approval. **F10** stops. **F9**, then **F8** drops the role.
   Acceptance requires a separate role and a fresh local decision.

Each number is a two-digit hexadecimal byte: reports, proposed notices,
critical inputs, last observed run ID in arrival order. Count repeats,
conflicts and stale IDs as observations; the last ID need not be the
largest. Only open, escalate, update and recover count as proposals.
A hit rechecks the cached value. No preview writes a journal or sends
a notice. Media revalidation is not a proof against joint rollback.

## Frozen comparison

**Keep demand-only as the default.** The learned policy did not clear
the preset threshold of 103 additional hits over the strongest simple
predictor in each of the first two populations. The independent control
lost six hits to repeat-last, within its allowance of 103.

| 2,048 requests per sample | Repeat | Opposite | Transition | Learned | Learned minus best simple |
|---|---:|---:|---:|---:|---:|
| Persistent | 1,009 | 1,039 | 1,412 | 1,456 | +44 |
| Drift | 994 | 1,054 | 1,092 | 1,151 | +59 |
| Independent | 1,022 | 1,026 | 1,014 | 1,016 | −10 |

A hit avoids one summary task after the request. It does not avoid the
adviser or speculative work. Demand-only uses 2,048 summary grants and
nothing else per sample. Every predictor uses 2,048 adviser and 2,048
preview grants. Below: **additional demand grants / total grants**.
No scored path displayed a wrong answer or refused a valid request.

| Sample | Demand only | Repeat | Opposite | Transition | Learned |
|---|---:|---:|---:|---:|---:|
| Persistent | 2048 / 2048 | 1039 / 5135 | 1009 / 5105 | 636 / 4732 | 592 / 4688 |
| Drift | 2048 / 2048 | 1054 / 5150 | 994 / 5090 | 956 / 5052 | 897 / 4993 |
| Independent | 2048 / 2048 | 1026 / 5122 | 1022 / 5118 | 1034 / 5130 | 1032 / 5128 |

These are **6,144 offline replays**, not that many guest executions.
The guest actually ran all 320 combinations of 32 five-bit histories,
five policies and two next choices. That took 256 adviser, 256 preview
and 192 demand grants. No actual user behavior was collected. Counts of
timed invocations are not interchangeable with CPU time or latency.

## Reproduce

Use the [build prerequisites](DEMO86.md#reproduce-from-the-repository-root)
and Python with assertions enabled. From a clean source checkout run
`make -j1 preview90`. This trains the table from the fixed development
seed, boots QEMU on disposable media, regenerates all three populations
from the saved seeds and compares the results. To check the recordings
without QEMU:

    make build/triage.so
    e=evidence/rehearsal
    python3 -I workflows/window/score90.py "$e/paths90.jsonl" "$e/draw90.json" build/results90.json
    python3 -I workflows/window/recount90.py "$e/paths90.jsonl" "$e/draw90.json" build/results90.json
    cmp build/results90.json "$e/results90.json"

The live driver inspects the guest screens, return frames, revocation,
sector counters and complete disk bytes. The scorer uses a separate
SQLite monitor. The recount imports neither scorer nor trainer.
The four extra paths on stale and full histories, cancellation, rollback,
five refusals, two stops with a ready guess, restart, acceptance and
duplicate checks are controls, not scored requests.

[Criteria](TRIAL90.md) · [Task code](../../x64/predict90.inc)
· [Enforcement](../../x64/preview90.inc) · [Guest log](../../evidence/rehearsal/paths90.jsonl)
· [Draw](../../evidence/rehearsal/draw90.json) · [Results](../../evidence/rehearsal/results90.json)
