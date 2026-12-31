"""Fixed five-volume rig from Seed 99 with a new immutable program identity."""
from contextlib import contextmanager
from hashlib import sha256
from pathlib import Path
from struct import unpack_from
from time import monotonic_ns as now
from device96 import r,m,trial as q,tag,quiet,ZERO
from record99 import fixture
from sources99_test import end
from propose89_test import packed,NEW,EMPTY,KEYS,MESSAGES,FAULTS,CODES,NAMES,TIE,RESTORE
assert __debug__
IMAGE=Path('build/cost100.img').read_bytes()
PIN='4cafa6c22bbd47208541e43d429a3810189e825de958692943855b83e996dc56'
PROGS={p:Path('build',file).read_bytes() for p,file in [('w','learned89.bin'),('g','compact100.bin')]}
assert [sha256(x).hexdigest() for x in PROGS.values()]==[
    'f6b589e9e9f630ac739780f89b6d2015215c1d4208bc2f2c2f2443f66ab9f93d',
    '54f9c541872580d5b5d3bae9dc617fd9ec8de979f1c3d6b28b10bf78e5387207']
assert all(IMAGE.count(blob)==2 for blob in PROGS.values())

def fresh(g):
    z=g.wait(lambda z:'SEED 100' in z[2] and z[16].startswith(r.NEUTRAL))
    assert not any(z[17:]) and not any(g.deck.tag in row for row in z)
    assert g.read(0x41a,2)==g.read(0x41c,2)
    r.clear(g)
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
    g.wait(lambda z:'SEED 100' in z[2] and z[16].startswith(r.CANCEL))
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
    assert ('SHIFT '+str(lane+1)+' SEED 100') in rows[1] and r.TITLES[role] in rows[1] and rows[5].startswith('Policy: original')
    # The bootstrap writes the E820 entry count to map_count.
    first=image[(38+72*slot)*512:][:8192]
    live=g.read(0x8000,8192)
    assert 0<int.from_bytes(live[0x282:0x284],'little')<=64
    assert live[:0x282]+live[0x284:]==first[:0x282]+first[0x284:]
    d=r.check(g,state)
    assert not d[0x218] and not any(d[0x228:0x22c]) and not any(d[0x234:0x23c])
    assert not any(d[0x400:]) and not d[0x23d]
    r.saved(g,g.bodies,ZERO)



def propose(g,p,inc='',fault=0,cancel=False):
    """Observe a real bounded return and both snapshots. No host verdict."""
    before=q.verify(g,0,int(bool(inc)),0)
    if inc:assert before[0x21a]==CODES[inc]
    checks=r.u32(before,0x238)
    expected=TIE if inc and not fault else MESSAGES[fault]
    key=KEYS[p][fault]
    t=now()
    r.key(g,key,expected)
    elapsed=(now()-t)//1000
    g.arms+=1
    g.models+=1
    pending=int(not fault and not inc)
    d=q.verify(g,pending,int(bool(inc)),0)
    assert d[0x219]==CODES[p] and r.u32(d,0x204)==CODES[p]+fault
    vec,err,rip,cs,flags,sp,ss,val=unpack_from('<8Q',d,0x100)
    code,stack=unpack_from('<2Q',d,0x160)
    ticks=unpack_from('<H',d,0x232)[0]
    assert (err,cs,ss,sp)==(0,51,59,0x113000) and not flags&0x3000
    assert code&~0x60==0x110005 and stack&~0x60==(1<<63)|0x112007
    ip=rip-0x110000
    assert 0<=ip<len(PROGS[p]) and vec==(40 if fault==4 else 32)
    if fault!=4:
        assert val==1024-(fault==3) and 0<ticks<=59659
        assert PROGS[p][ip-2:ip]==b'\xcd\x20'
    reason=r.u32(d,0x220)
    assert reason==(1027 if inc and not fault else FAULTS[fault])
    assert r.u32(d,0x238)==checks+int(fault<3)
    who=inc
    if pending:
        assert g.screen()[6].startswith('Proposal: '+NAMES[p]+' '+p.upper())
        if cancel:r.key(g,'esc','Cancelled.')
        else:
            r.key(g,'y',NAMES[p].capitalize()+' policy active.')
            who=p
    out=q.verify(g,0,int(bool(who)),0)
    if who:assert out[0x21a]==CODES[who]
    assert r.u32(out,0x238)==checks+int(fault<3)+int(pending and not cancel)
    r.emit('advice',source=p,inc=inc,installed=who,code=d[0x219],offset=ip,reason=reason,
           fault=fault,cancel=cancel,vector=vec,length=None if fault==4 else val,
           ticks=None if fault==4 else ticks,us=elapsed,program=sha256(PROGS[p]).hexdigest(),
           staged=packed(d[0x800:0xc00]),table=packed(out[0x400:0x800]),
           arms=g.arms,models=g.models,checks=r.u32(out,0x238),writes=g.delta)


def blank(g):
    g.expected=bytes(168)
    g.k=g.start=g.arms=g.models=0
    g.history=b''
    select(g,0,r.READY,g.expected)
