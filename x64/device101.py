"""Fixed five-volume rig from Seed 99 with a new immutable program identity."""
from contextlib import contextmanager
from hashlib import sha256
from pathlib import Path
from struct import unpack_from
from time import monotonic_ns as now
from device96 import r,m,trial as q,tag,quiet,ZERO
from record99 import fixture
from sources99_test import end
from replace79_test import RESTORE
assert __debug__
IMAGE=Path('build/native101.img').read_bytes()
PIN='29ff04c98ceef2c82b142c52b20ce51e27227e3fb1f45f84833122ea854e4962'
def fresh(g):
    z=g.wait(lambda z:'SEED 101' in z[2] and z[16].startswith(r.NEUTRAL))
    assert not any(z[17:]) and not any(g.deck.tag in row for row in z)
    assert g.read(0x41a,2)==g.read(0x41c,2)
    r.clear(g)
    assert not any(g.read(0x18000,8192))
    r.media(g,g.bodies,g.total)


@contextmanager
def machine(t,body):
    image=IMAGE
    assert sha256(image).hexdigest()==PIN
    with r.rig(t,body[:4],image=image) as deck:
        link=r.Ledger(deck,body)
        with r.desk.boot(image,scratch_disk=link) as g:
            g.pid,g.connection,g.deck,g.fw=g.proc.pid,g.sock,deck,link.fw
            g.total,g.returns,g.terminal,g.bodies=r.NONE,0,False,body
            r.observe(g)
            fresh(g)
            assert not g.events and g.fw.read_bytes().count(r.BOOT)==1
            yield g
            assert g.terminal and len(g.events)==2*g.returns
            r.media(g,g.bodies,g.total)
            deck.bodies=g.bodies[:4]


def change(g,case):
    before=g.fw.read_bytes()
    assert before.count(r.BOOT)==1+g.returns and len(g.events)==g.returns*2
    d=q.data(g)
    assert sum(g.delta)==d[0x23d]
    status=g.screen()[3]
    r.safe(g)
    g.bodies=g.result
    g.total=[a+b for a,b in zip(g.total,g.delta,strict=True)]
    r.key(g,'f9',r.QUESTION)
    r.clear(g)
    assert not any(g.read(0x18000,8192))
    r.media(g,g.bodies,g.total)
    g.key('f8')
    fresh(g)
    g.returns+=1
    after=g.fw.read_bytes()
    assert after.startswith(before)
    extra=after[len(before):]
    assert all(extra.count(s)==1 for s in (r.RESUME,r.HARD,r.BOOT))
    assert extra.index(r.RESUME)<extra.index(r.HARD)<extra.index(r.BOOT)
    assert g.events==[r.RESET,r.RESET]*g.returns
    g.key('y')
    g.wait(lambda z:'SEED 101' in z[2] and z[16].startswith(r.CANCEL))
    r.clear(g)
    assert not any(g.read(0x18000,8192))
    r.media(g,g.bodies,g.total)
    if hasattr(g,'lane'):r.emit('area',index=g.lane)
    r.emit('switch',tag=g.deck.tag,case=case,role=g.role,status=status,offer=d[0x35f],
           debits=d[0x361],arms=r.u32(d,0x234),writes=g.delta,total=g.total,
           returns=g.returns,media=m.digest(g.bodies))



def select(g,role,initial,state):
    g.role,g.review,g.frames,g.preview=role,role!=0,[],0
    lane=getattr(g,'lane',0)
    slot=lane*3+role
    image=g.deck.image
    g.key(str(slot+1))
    g.wait(lambda rows:rows[16].startswith(r.ASK[role]+' Shift '+str(lane+1)+'.'))
    r.clear(g)
    assert not any(g.read(0x18000,8192))
    for n,a in zip((2,18,36,54),(0x8000,0x10000,0x12000,0x14000),strict=True):
        off=(36+72*slot+n)*512
        assert g.read(a,8192)==image[off:off+8192]
    rows=r.key(g,'y',initial)
    assert ('SHIFT '+str(lane+1)+' SEED 101') in rows[1] and r.TITLES[role] in rows[1] and rows[5].startswith('Policy: original')
    # The bootstrap writes the E820 entry count to map_count.
    first=image[(38+72*slot)*512:][:8192]
    live=g.read(0x8000,8192)
    assert 0<int.from_bytes(live[0x282:0x284],'little')<=64
    assert live[:0x282]+live[0x284:]==first[:0x282]+first[0x284:]
    d=r.check(g,state)
    assert not d[0x218] and not any(d[0x228:0x22c]) and not any(d[0x234:0x23c])
    assert not any(d[0x400:]) and not d[0x23d]
    r.saved(g,g.bodies,ZERO)



def blank(g):
    g.expected=bytes(168)
    g.k=g.start=g.arms=g.models=0
    g.history=b''
    select(g,0,r.READY,g.expected)
