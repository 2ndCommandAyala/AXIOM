; Last two sectors of the read-only data track, at linear 0xe000.
screen_text:
%ifdef KEEP_LAB
title43 db 'AXIOM  /  BATCH RECOVERY                                     SEED 44',0
%else
title43 db 'AXIOM  /  RULE SELECTION                                    SEED 43',0
%endif
boot43 db 'Checking compiler and rule...',0
%ifdef KEEP_LAB
label43 db 'Synthetic checks. Enter commits 16 queues to a disposable test disk.',0
%else
label43 db 'Four synthetic backup checks per queue. No real jobs or writes.',0
%endif
guide43 db 'P  Preview     Y  Confirm     Enter  Run     R  Roll back     F10  Stop',0
%ifdef KEEP_LAB
gate43 db 'Restart forgets permission. R resets the rule, not saved batches.',0
%else
gate43 db 'Unconfirmed timing bounds keep arrival order. Selection lasts one boot.',0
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
