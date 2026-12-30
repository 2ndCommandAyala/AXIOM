; Last two sectors of the read-only data track, at linear 0xe000.
screen_text:
title43 db 'AXIOM  /  RULE SELECTION                                    SEED 43',0
boot43 db 'Checking compiler and rule...',0
label43 db 'Four synthetic backup checks per queue. No real jobs or writes.',0
guide43 db 'P  Preview     Y  Confirm     Enter  Run     R  Roll back     F10  Stop',0
gate43 db 'Unconfirmed timing bounds keep arrival order. Selection lasts one boot.',0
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
