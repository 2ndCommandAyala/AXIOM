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
IMAGE=Path('build/two97.img').read_bytes()
PIN=sha256(IMAGE).hexdigest()
assert PIN=='98ad09c1b77b35e4eab2d116b8d3c876fcfa6296180e5cb5a99add86b6dac308'
CUTS={
    'reviewCut1':'a51973b50f1ad9cebc627f24c4724a6d6fde6279279cf73cf1ac4ba225b928af',
    'reviewCut2':'bb664523d42887ac2bd897c4bbd5e781f0a423f58f52dfc33de32cd3c9ce7ed9',
    'reviewCut3':'228b65b862e1d8d4ff947b0d09deb33bd11648e3e28560d55c00c53f0dc297a0',
    'reviewCut4':'5241c934a6667e852f53eede8bfd25e617307fec117bb9d3e091479da1d6dcbe',
    'reviewCut5':'5b9ae4d4ec7a240cb5855a9a72b9c488deff728923a69408662006a7ed675c38',
    'workCut1':'5e37246c407856e7c590a0c46d7cd0c5b49e8477189a39efc9512f9bebc8ea7c',
    'workCut2':'1465ab03a172f5b3d1694e98b1a19a104ee4f661be51d76a6d142985727983e7',
    'workCut3':'72d3518a04d7b86a3af3f1b4623871a253d5e3e772372276911c5510daadb6db',
    'workCut4':'7bad3af39baca550a149910629d83e30b2aec419de4f60b2141d615cd47fb6b5',
}

def fresh(g):
    z=g.wait(lambda z:'SEED 97' in z[2] and z[16].startswith(r.NEUTRAL))
    assert not any(z[17:]) and not any(g.deck.tag in row for row in z)
    assert g.read(0x41a,2)==g.read(0x41c,2)
    r.clear(g)
    r.media(g,g.bodies,g.total)


@contextmanager
def machine(t,body,cut=None):
    image=IMAGE if not cut else Path("build/"+cut+"97.img").read_bytes()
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
    g.wait(lambda z:'SEED 97' in z[2] and z[16].startswith(r.CANCEL))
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
    assert ('SHIFT '+str(lane+1)+'  SEED 97') in rows[1] and r.TITLES[role] in rows[1] and rows[5].startswith('Policy: original')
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


def join(first,second):
    if first is None:return second
    proof=first[4][512:768]
    assert proof[:8]==b'AX92USE1'
    stamp=b'AX97NEXT'+proof[18:19]+proof[34:39]+proof[41:42]+proof[184:185]
    stamp+=b''.join(proof[j:j+3] for j in range(48,128,8))+proof[185:195]
    assert len(stamp)==56
    result=[]
    for a,b in zip(first,second,strict=True):
        assert a[:512]==b[:512] and not any(a[10752:]) and not any(b[10752:])
        out=bytearray(a)
        for n in range(1,21):
            raw=b[512*n:512*(n+1)]
            if not any(raw):continue
            assert raw==both(raw[:256]) and not any(raw[200:256])
            out[(20+n)*512:(21+n)*512]=both(raw[:200]+stamp)
        result.append(bytes(out))
    return tuple(result)


if __name__=='__main__':regression()
