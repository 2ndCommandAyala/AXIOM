"""Adapt only the new image, selector and cut images; keep the 96B matrix intact."""
from contextlib import contextmanager
from pathlib import Path
from hashlib import sha256
from time import sleep
import device96 as old
import leave96_test as prev
from device96 import r,m,trial as q,tag,quiet,halt,tick,ZERO
from record99 import volume,join,fixture
from record83 import both

assert __debug__
IMAGE=Path('build/source99.img').read_bytes()
PIN=sha256(IMAGE).hexdigest()
assert PIN=='b2c28caeabb2317940a76715079b1a0d96258084e36811af8c7c8422ee7daa0b'
CUTS={
    'reviewCut1':'7f0dd5fb63a1f37a0d4913b262c967736f6981b66806794139ba06b5a3909b83',
    'reviewCut2':'fa1d1053a500bf00623270c441d766abfb9fa2b21a0ee41181aa715d77f03b36',
    'reviewCut3':'8a9d0d43c643c5e103d0f94120aec16cc578213ad7e87e57b56f11c2e7c00e34',
    'reviewCut4':'947879514c491392202cd68e67fced640d45ad1ca2700687f4255dd54d662394',
    'reviewCut5':'fa829bb5240044f39e1ea168baf51f6f2018fadd659b7a2b72cf8a3a7856cbc2',
    'workCut1':'c93ee28b541ec07a16549bd147f78d4b24f88162e48bb34f5de39de35c11b817',
    'workCut2':'bf394b729c5fe61ad045bf60b45bec566135e61bc0bf6f459ef085e0b96ad08f',
    'workCut3':'1d9cf69761e7091c66a5f474155ae07cf74f48f4199f0e09d74620728116340a',
    'workCut4':'611df8ac8fcc8e7aca3e2b00cdf5ec9a6b4ef6f2c6d762c150d5a36c5b6d2e53',
}

def fresh(g):
    z=g.wait(lambda z:'SEED 99' in z[2] and z[16].startswith(r.NEUTRAL))
    assert not any(z[17:]) and not any(g.deck.tag in row for row in z)
    assert g.read(0x41a,2)==g.read(0x41c,2)
    r.clear(g)
    r.media(g,g.bodies,g.total)


@contextmanager
def machine(t,body,cut=None):
    image=IMAGE if not cut else Path("build/"+cut+"99.img").read_bytes()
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
    g.wait(lambda z:'SEED 99' in z[2] and z[16].startswith(r.CANCEL))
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
    assert ('SHIFT '+str(lane+1)+'  SEED 99') in rows[1] and r.TITLES[role] in rows[1] and rows[5].startswith('Policy: original')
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


@contextmanager
def mapping(first,path):
    select0,volumes0=q.select,q.volumes
    def physical(*args,**kwargs):
        body,s=volume(path,*args,**kwargs)
        return join(first,body),s
    q.select,q.volumes=select,physical
    try:yield
    finally:q.select,q.volumes=select0,volumes0


def grant_source(g,key,paused=0):
    from struct import unpack_from
    code,name,file={'W':(16,'Learned','learned89.bin'),'G':(8,'Direct','rule89.bin')}[key]
    prog=Path('build',file).read_bytes()
    assert prog in IMAGE
    r.key(g,key.lower(),r.POLICY)
    g.models+=1
    g.arms+=1
    d=q.verify(g,1,0,paused)
    assert d[0x219]==code==r.u32(d,0x204)
    vec,err,ip,cs,flags,sp,ss,value=unpack_from('<8Q',d,0x100)
    off=ip-0x110000
    assert (vec,err,cs,ss,value)==(32,0,51,59,1024)
    assert 2<=off<=len(prog) and prog[off-2:off]==bytes([205,32])
    assert g.screen()[6].startswith('Proposal: '+name.lower()+' '+key)
    r.key(g,'y',name+' policy active.')
    d=q.verify(g,0,1,paused)
    assert d[0x21a]==code
    r.emit('active',code=code,program=sha256(prog).hexdigest(),offset=off,checks=r.u32(d,0x238),
           status=g.screen()[5],table=sha256(d[0x400:0x800]).hexdigest())
