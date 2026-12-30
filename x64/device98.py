"""Adapt only the new image, selector and cut images; keep the 96B matrix intact."""
from contextlib import contextmanager
from pathlib import Path
from hashlib import sha256
from time import sleep
import device96 as old
import leave96_test as prev
from device96 import r,m,trial as q,tag,quiet,halt,tick,ZERO
from record94 import volumes as one
from record83 import both

assert __debug__
IMAGE=Path('build/history98.img').read_bytes()
PIN=sha256(IMAGE).hexdigest()
assert PIN=='4674bfbfd1cacf8fc2edf73df8d5b6ae9416154da81b3501563f11d883e6fb09'
CUTS={
    'reviewCut1':'43b0615af6ccaf565cb031ffba7db2a45adfc061fbf306cc3acee0b5d7b071ae',
    'reviewCut2':'a4f515eb1bde97c0b73477a40275f6a2adcb8eb29ead1393625bc09aa676232a',
    'reviewCut3':'d5ac30d9fdf691813ee4caffd75d709d906409a04e1375d9aba484a8c07c8d08',
    'reviewCut4':'cdfcdc4d7a3bb105e16be95027c3b0f3d2294582ca2ea9a3231779480eca8c4a',
    'reviewCut5':'4e5cd37df5be3d005d75d166e1b69f80b40078192a71a5b18af1455ac160b198',
    'workCut1':'285528d3db1a05ecf0e75c897733b5a598a0292f2c1829c90ebfdb548f133fdf',
    'workCut2':'d5d6f69464743196123cdff72292af526b7651b75f57a907a34fdab312655d95',
    'workCut3':'cc9c6b5fa41cea63e4cc4c3c7bdd125c33da30f89fa20f8a446572cc392675ec',
    'workCut4':'7e76445422548d86808a17592c7a677463391345fa08f7ad47ccbe6335c5199e',
}

def fresh(g):
    z=g.wait(lambda z:'SEED 98' in z[2] and z[16].startswith(r.NEUTRAL))
    assert not any(z[17:]) and not any(g.deck.tag in row for row in z)
    assert g.read(0x41a,2)==g.read(0x41c,2)
    r.clear(g)
    r.media(g,g.bodies,g.total)


@contextmanager
def machine(t,body,cut=None):
    image=IMAGE if not cut else Path("build/"+cut+"98.img").read_bytes()
    assert sha256(image).hexdigest()==(CUTS[cut] if cut else PIN)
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
    g.wait(lambda z:'SEED 98' in z[2] and z[16].startswith(r.CANCEL))
    r.clear(g)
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
    for n,a in zip((2,18,36),(0x8000,0x10000,0x12000),strict=True):
        off=(36+72*slot+n)*512
        assert g.read(a,8192)==image[off:off+8192]
    rows=r.key(g,'y',initial)
    assert ('SHIFT '+str(lane+1)+'  SEED 98') in rows[1] and r.TITLES[role] in rows[1] and rows[5].startswith('Policy: original')
    # The bootstrap writes the E820 entry count to map_count.
    first=image[(38+72*slot)*512:][:8192]
    live=g.read(0x8000,8192)
    assert 0<int.from_bytes(live[0x282:0x284],'little')<=64
    assert live[:0x282]+live[0x284:]==first[:0x282]+first[0x284:]
    d=r.check(g,state)
    assert not d[0x218] and not any(d[0x228:0x22c]) and not any(d[0x234:0x23c])
    assert not any(d[0x400:]) and not d[0x23d]
    r.saved(g,g.bodies,ZERO)



@contextmanager
def pc(t,body):
    with machine(t,body) as g:
        yield g
        assert not g.events and not g.returns and g.fw.read_bytes().count(r.BOOT)==1


def regression():
    prev.PIN=old.PIN=PIN
    prev.IMAGE=old.IMAGE=IMAGE
    prev.pc=old.pc=pc
    prev.select=old.select=select
    prev.machine=machine
    prev.change=change
    prev.fresh=fresh
    prev.main()


from device97 import join


def pairs():
    import two97_test as prior
    prior.PIN,prior.CUTS=PIN,CUTS
    prior.select,prior.pc,prior.machine,prior.change=select,pc,machine,change
    prior.main()


if __name__=='__main__':
    import sys
    assert sys.argv[1:] in (['earlier'],['pairs'])
    (pairs if sys.argv[1]=='pairs' else regression)()
