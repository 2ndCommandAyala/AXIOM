; Last two sectors of the read-only data track, at linear 0xe000.
screen_text:
%ifdef KEEPER_LAB
%ifdef BATCH62
title43 db 'AXIOM  /  RECIPIENT + ACCEPTANCE LOG                         SEED 62',0
%else
title43 db 'AXIOM  /  RECIPIENT + ACCEPTANCE LOG                         SEED 51',0
%endif
%elifdef HANDOFF_LAB
%ifdef BATCH62
title43 db 'AXIOM  /  SCHEDULED REVIEWS + LOCAL HANDOFF                 SEED 62',0
%else
title43 db 'AXIOM  /  SCHEDULED REVIEWS + LOCAL HANDOFF                 SEED 60',0
%endif
%elifdef PROGRESS59_LAB
title43 db 'AXIOM  /  REVIEW QUEUE + SEPARATE RECORD                    SEED 59',0
%elifdef REUSE_LAB
title43 db 'AXIOM  /  REUSABLE REVIEW QUEUE                             SEED 58',0
%elifdef SHARED_LAB
title43 db 'AXIOM  /  LOCAL REVIEW QUEUE                                SEED 57',0
%elifdef PAIR_LAB
title43 db 'AXIOM  /  TWO LOCAL REVIEWS                                 SEED 56',0
%elifdef IDLE_LAB
title43 db 'AXIOM  /  INTERRUPT WAIT                                    SEED 55',0
%elifdef DUE_LAB
title43 db 'AXIOM  /  SCHEDULED LOCAL REVIEW                            SEED 54',0
%elifdef ROUTE_LAB
title43 db 'AXIOM  /  LOCAL WORK AND RECEIPTS                            SEED 53',0
%elifdef LINK_LAB
%ifdef PEER_LAB
title43 db 'AXIOM  /  LOCAL RECIPIENT                                    SEED 50',0
%else
title43 db 'AXIOM  /  LOCAL SENDER                                       SEED 50',0
%endif
%elifdef LEDGER_LAB
title43 db 'AXIOM  /  SAVED BACKUP CHECKS + LOCAL PROPOSALS              SEED 49',0
%elifdef FLOW_LAB
title43 db 'AXIOM  /  BACKUP CHECKS + LOCAL NOTICE REVIEW                SEED 48',0
%elifdef CLOCK_LAB
title43 db 'AXIOM  /  DEADLINE CHECK                                     SEED 47',0
%elifdef TWIN_LAB
title43 db 'AXIOM  /  LOCAL QUEUE + SEPARATE RECEIPTS                    SEED 46',0
%elifdef INBOX_LAB
title43 db 'AXIOM  /  LOCAL QUEUE                                        SEED 45',0
%elifdef KEEP_LAB
title43 db 'AXIOM  /  BATCH RECOVERY                                     SEED 44',0
%else
title43 db 'AXIOM  /  RULE SELECTION                                    SEED 43',0
%endif
boot43 db 'Checking compiler and rule...',0
%ifdef HANDOFF_LAB
label43 db 'Simulation only. Private serial link. No network or real accounts.',0
%elifdef PAIR_LAB
label43 db 'Disposable simulation. No messages or network.',0
%elifdef ROUTE_LAB
label43 db 'Simulation only. After eight reviews: Esc then F2 for local sender.',0
%elifdef LINK_LAB
label43 db 'Simulation only. Private serial link. No network or real accounts.',0
%elifdef INBOX_LAB
label43 db 'Synthetic only. ID 01-99, four duration (1-8) / deadline (01-20) pairs.',0
%elifdef KEEP_LAB
label43 db 'Synthetic checks. Enter commits 16 queues to a disposable test disk.',0
%else
label43 db 'Four synthetic backup checks per queue. No real jobs or writes.',0
%endif
%ifdef INBOX_LAB
%ifdef FLOW_LAB
guide43 db 'N New   P/Y Select   G Run   R Arrival   O Outcomes   F10 Stop',0
%else
guide43 db 'N New    P Preview    Y Confirm    G Run    R Arrival    F10 Stop',0
%endif
gate43 db 'Format: ID T DD T DD T DD T DD B     B: 0 unknown, 1 qualified, 2 high',0
%else
guide43 db 'P  Preview     Y  Confirm     Enter  Run     R  Roll back     F10  Stop',0
%ifdef KEEP_LAB
gate43 db 'Restart forgets permission. R resets the rule, not saved batches.',0
%else
gate43 db 'Unconfirmed timing bounds keep arrival order. Selection lasts one boot.',0
%endif
%endif
arrival43 db 'ARRIVAL   /   1 2 3 4',0
preview43 db 'PREVIEW   /   protected order pending; Y confirms, Esc cancels',0
active43 db 'PROTECTED   /   checked locally before release',0
locked43 db 'ARRIVAL ONLY   /   proposal failed; disabled until reboot',0
halt43 db 'STOPPED   /   no further output; reboot to restart',0
empty43 db 'No batch output.',0
work43 db 'Checking batch...',0
first43 db 'First order: ',0
counts43 db 'Queues:          Changed:          Bound fallback:',0
batch43 db 'Batch complete.  ',0
times 1024-($-screen_text) db 0
