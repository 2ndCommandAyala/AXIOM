# Seed 98 · can the same delay hide a different result?

One late notice by two steps and two late notices by one step have the
same total. This experiment makes the distinction visible on the guest
itself. No host scoring, new policy decision or external delivery is
involved in opening the comparison.

## Try it with the keyboard

Build with `make -j1 ready98`. Use the [five-disk launcher](DEMO92.md)
with `build/history98.img` in place of `build/outside92.img`. Use only
the ordinary read-only boot image and five disposable virtual disks.
Keep them attached. Check for **SEED 98**. Press and release keys
separately, waiting for each prompt. To return to the menu, use **F9**
and then **F8** at the restart question. **F10** stops, not undoes.

1. Choose dispatch **1**, **Y**. Use **W**, **Y** to request and
   activate a learned policy. Press **D**, type `114200003101110200033`
   and press **Enter**. The fictional inputs are A00D B01F B02V A03D.
   After the first report, press **P**. Withdraw the request for the
   remaining reports with **F4**, **Y**. Press **Space** three times,
   waiting for each result. Check completion and return to the menu.
2. Choose local review **2**, **Y**. Check the shift. Use **R**, then
   **Y** to accept. Wait for confirmation and return to the menu.
3. Choose dispatch **4**, **Y**. Repeat **W**, **Y**, **D**, the same
   digits and **Enter**. Pause with **P** after one. This time use
   **R** to read the revalidation prompt, then **W**, **Y**, **R**, **Y**
   to renew and resume. As before, three separate presses of **Space**
   finish the work. Return to the menu.
4. Choose **5**, **Y**. Review, then **R**, **Y** to accept locally.
   Wait for confirmation. Return to the menu. Do not retry acceptance.
5. Reopen **5**, **Y**. Only a second review that was already sealed
   when opened offers **C**. Press **C** to compare. **C** again
   refreshes. **Esc** closes. **F9** leaves the role. A new role
   does not inherit the comparison or permission to start work.

## Read the two rows

| Shift | Order | Manual | Veto | Swap requested | Notices | Late | Total late steps |
|---|---|---|---|---|---|---|---|
| 1 | 2143 | 02 | 00 | 01 | 02 | 01 | 02 |
| 2 | 2314 | 00 | 00 | 01 | 02 | 02 | 02 |

Order uses one-based input positions (A means ten). Manual marks the
first position under withdrawal. Veto marks the first violating input.
00 means neither change was recorded in that field. A requested swap
does not prove execution or identify its proposer. The current policy
is original, separate from either history.

Job B's deadline is two. Its two notices appeared at steps two and
four in the first shift and both at three in the second. A notice must
wait for all earlier inputs to be processed. Count completed reports at
release, subtract that job's deadline and floor at zero. This measures
neither elapsed time nor general scheduling utility. The two totals
tie. The second shift had **more** late notices.

## Limits and recovery

A valid pair with different inputs shows no comparison, even if its
notices match. A failed journal check or a changed bound history stops
inspection. The guest checks on demand, not continuously. Do not change
media, retry a lone intent or treat refusal as an empty disk. Follow
the [two-shift recovery limits](DEMO97.md). Restoring a whole matching
history together with its reservation can still allow repetition.
This is a bounded two-shift emulator trial, not authenticated storage,
a production scheduler or evidence that learning beats a direct rule.

## Reproduce and check

Run fresh tests on disposable media, then check the saved synthetic
observations separately using the same ordinary image. Keep assertions
enabled. See the [frozen cases](TRIAL98.md) for the older baseline,
timing qualifications and interpretation.

    make -j1 history98 regression98
    python3 -I workflows/window/audit98.py evidence/rehearsal/history98.jsonl
    python3 -I workflows/window/keyboard_audit98.py evidence/rehearsal/keyboard98.jsonl
    python3 -I workflows/window/pairs98.py evidence/rehearsal/pairs98.jsonl
    python3 -I workflows/window/earlier98.py evidence/rehearsal/earlier98.jsonl
