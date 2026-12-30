"""Exercise Seed 96 with the same queued, timed and worker trials as Seed 93."""
from contextlib import contextmanager
from pathlib import Path
from hashlib import sha256
from time import monotonic_ns as now,sleep
import re
from brake93_test import (r,m,C,PROMPT,intake,quiet,encode,NEW,record,both,ZERO,
                          SPIN,UNKNOWN,tag,halt,regs)

assert __debug__
IMAGE=Path('build/leave96.img').read_bytes()
PIN=sha256(IMAGE).hexdigest()
assert PIN=='2a8bda578aab15a6f076cf1a393ed8db3512f5cd6408e3a256f1d15605555201'


@contextmanager
def pc(t,body):
    with r.rig(t,body[:4],image=IMAGE) as deck:
        link=r.Ledger(deck,body)
        with r.desk.boot(IMAGE,scratch_disk=link) as g:
            g.pid,g.connection,g.deck,g.fw=g.proc.pid,g.sock,deck,link.fw
            g.total,g.returns,g.terminal,g.bodies=ZERO,0,False,body
            r.observe(g)
            g.wait(lambda rows:'SEED 96' in rows[2] and rows[16].startswith(r.NEUTRAL))
            r.clear(g)
            r.media(g,body,ZERO)
            assert not g.events and g.fw.read_bytes().count(r.BOOT)==1
            yield g
            assert g.terminal and not g.events and g.fw.read_bytes().count(r.BOOT)==1
            r.media(g,g.bodies,g.total)
            deck.bodies=g.bodies[:4]


def select(g,role,initial,state):
    g.role,g.review,g.frames,g.preview=role,role!=0,[],0
    g.key(str(role+1))
    g.wait(lambda rows:rows[16].startswith(r.ASK[role]))
    r.clear(g)
    for n,a in zip((2,18,36),(0x8000,0x10000,0x12000),strict=True):
        off=(36+72*role+n)*512
        assert g.read(a,8192)==IMAGE[off:off+8192]
    rows=r.key(g,'y',initial)
    assert 'SEED 96' in rows[1] and r.TITLES[role] in rows[1] and rows[5].startswith('Policy: original')
    # The bootstrap writes the E820 entry count to map_count.
    first=IMAGE[(38+72*role)*512:][:8192]
    live=g.read(0x8000,8192)
    assert 0<int.from_bytes(live[0x282:0x284],'little')<=64
    assert live[:0x282]+live[0x284:]==first[:0x282]+first[0x284:]
    d=r.check(g,state)
    assert not d[0x218] and not any(d[0x228:0x22c]) and not any(d[0x234:0x23c])
    assert not any(d[0x400:]) and not d[0x23d]
    r.saved(g,g.bodies,ZERO)



# Run the previous workload on this boot medium and new loader. Keep its
# checks on grants, activation, memory, disk counters and halts unmodified.
import device94 as previous
import pause94_test as trial
from device94 import tick,visit

import run95_test as steps

def bind():
    assert trial.pc is previous.pc and trial.select is previous.select
    trial.pc=previous.pc=pc
    trial.select=previous.select=select

    steps.pc=pc
    steps.select=select
