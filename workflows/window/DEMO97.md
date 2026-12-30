# Seed 97 · two shifts, two local decisions

Use a disposable, offline emulator only. Build with `make -j1 ready97`.
Use the [five-disk launcher](DEMO92.md) with the read-only floppy path
changed from `build/outside92.img` to `build/two97.img`. Do not use the
interruption images. Keep the same five virtual disks attached. The
menu says **SEED 97**. Wait for each prompt; press and release each
key separately.

* **1 / 2 / 3** select dispatch, local review or repair for shift 1.
* **4 / 5 / 6** select those roles for shift 2. A sealed first shift
  is required. Each role needs a fresh **Y**. Check the shift number.
* At an idle prompt **F9** ends the role. **F8** at the return question
  goes through firmware. During work [F9 requests a menu](DEMO96.md).
  **P** pauses; **F10** requests [halt](DEMO93.md), not undo.

## Compare two orders on identical input

1. Choose **1**, **Y**. Press **D**, type `12510100210100091`, press
   **Enter**. This is a fictional critical report, a recovery and
   a report on another job. The original order handles job A first.
   Press **P** after the first result. Press **R**, then **Y** to
   confirm resumption. Space runs one report; press twice, waiting
   between presses. Check that the shift is complete.
2. Return with **F9**, then **F8**. Choose **1**, **Y** for inspection.
   **D**, **A** shows the A detail. **F4**, **D**, **B** shows B.
   Expected hex summaries: A `01 01 00 09`, B `02 02 01 01`.
3. Return to the menu. Choose **2**, **Y**, then **R**. Leave the
   pending question via **F9**, then **F8**. Reopen with **2**, **Y**.
   No acceptance occurred. Now **R** and a fresh **Y** record one
   local decision. Wait for confirmation before returning.
4. Choose **4**, **Y**. Check **SHIFT 2** and the original policy.
   Press **W** for a learned proposal, then **Y** to activate. Use
   **D**, the same digits and **Enter**. This time B runs first.
   Press **P**. To renew, press **R** and read the revalidation message,
   then **W**, **Y**, **R**, **Y**. To withdraw instead, use **F4** and
   **Y** at the pause. Neither confirmation launches a report. Complete
   the remaining two using Space. The release order can differ even
   though both final summaries match.
5. Inspect through **4** and review through **5**. Each needs its own
   confirmation. Reopen **2** and **5**: both should read already
   accepted. Selecting **3** or **6** does not start another shift.

## Stop and recovery

Do not retry a lone intent, a reservation without a review record,
disagreeing copies or a refused set. A complete matching work record
and checked partial review may offer local repair via **3** or **6**.
Check the shift and displayed progress before **R**, **Y**. Repair
fills only the missing review sectors. It never supplies a new
reservation. This is not a physical disk recovery tool.

The first 20 data sectors stay in place. The second 20 carry the
first shift's original inputs and order, not its permissions. A
missing first history or changed binding blocks the second. The
record is not authentication. Restoring all five second areas together
can make the shift appear unused or ready for another local decision.
No third area exists. No real message, real user data or hardware
action is involved.

## Reproduce

See the [prerequisites](DEMO86.md), [frozen matrix](TRIAL97.md),
[guest tests](../../x64/two97_test.py) and [independent scorer](audit97.py).
Run with Python assertions enabled.

    make -j1 two97 earlier97
    python3 -I workflows/window/audit97.py evidence/rehearsal/two97.jsonl
    python3 -I workflows/window/earlier97.py evidence/rehearsal/earlier97.jsonl

The first command runs fresh pairs, interruption and rollback controls,
then the prior suite on the new image. The next commands score the
archived observations. Keep cold starts separate from firmware resets.
Do not count late input as verified overlap or substitute a new timing
sample for an inconclusive one. An unqualified live-worker result
does not pass the release gate.
