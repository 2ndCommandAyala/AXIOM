"""Offline PC. Only synthetic keys, physical-memory reads and observed disk counters."""
from contextlib import contextmanager
from pathlib import Path
from hashlib import sha256
from secrets import token_hex
from time import monotonic_ns as now,sleep
import re
from outside92_test import r,m,C,PROMPT,intake,quiet,work,demand,acceptance,encode,NEW
from record82 import record
from record83 import both

assert __debug__
IMAGE=Path('build/brake93.img').read_bytes()
PIN=sha256(IMAGE).hexdigest()
assert PIN=='45c49a2d790caf13cfe7397129ab19eeeb87f534e6a87fe4b76bf0d443f954dd'
ZERO=r.NONE
VERIFY='Verified sectors this boot: '
STOP='STOPPED. Cold boot required.'
UNKNOWN='UNCERTAIN grant.'
SPIN=2
def tag():return token_hex(4).upper()


@contextmanager
def pc(t,body):
    with r.rig(t,body[:4],image=IMAGE) as deck:
        link=r.Ledger(deck,body)
        with r.desk.boot(IMAGE,scratch_disk=link) as g:
            g.pid,g.connection,g.deck,g.fw=g.proc.pid,g.sock,deck,link.fw
            g.total,g.returns,g.terminal,g.bodies=ZERO,0,False,body
            r.observe(g)
            g.wait(lambda rows:'SEED 93' in rows[2] and rows[16].startswith(r.NEUTRAL))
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
    assert 'SEED 93' in rows[1] and r.TITLES[role] in rows[1] and rows[5].startswith('Policy: original')
    # The bootstrap writes the E820 entry count to map_count.
    first=IMAGE[(38+72*role)*512:][:8192]
    live=g.read(0x8000,8192)
    assert 0<int.from_bytes(live[0x282:0x284],'little')<=64
    assert live[:0x282]+live[0x284:]==first[:0x282]+first[0x284:]
    d=r.check(g,state)
    assert not d[0x218] and not any(d[0x228:0x22c]) and not any(d[0x234:0x23c])
    assert not any(d[0x400:]) and not d[0x23d]
    r.saved(g,g.bodies,ZERO)


def regs(g):
    return g.call('human-monitor-command',**{'command-line':'info registers'})


def halt(g,vols,writes,arms):
    g.wait(lambda rows:rows[3]==STOP)
    sleep(.02)
    def inspect():
        s=regs(g)
        assert 'HLT=1' in s and 'CPL=0' in s
        rows=g.screen()
        assert rows[3]==STOP and rows[5]==VERIFY+('%02d'%sum(writes)) and rows[7],rows[:8]
        r.safe(g)
        assert not any(g.read(0x114000,12288))
        d=g.read(0x100000,4096)
        vec=r.u32(d,0x100)
        expected=bytearray(4096)
        expected[0x100:0x104]=vec.to_bytes(4,'little')
        expected[0x104:0x106]=d[0x104:0x106]
        expected[0x211]=2
        expected[0x234:0x238]=arms.to_bytes(4,'little')
        expected[0x23d]=sum(writes)
        assert d==expected
        r.media(g,vols,writes)
        return [vec,arms,d[0x23d],rows[7],*d[0x104:0x106]]
    receipt=inspect()
    for k in ('f8','y','spc','r','y','f9','f8'):g.key(k)
    sleep(.04)
    assert inspect()==receipt
    g.terminal,g.bodies,g.total=True,r.actual(g),writes
    return receipt


def stage(g,role,state):
    select(g,role,(r.READY,r.old.OFFER,r.PART)[role],state)
    if role:
        r.key(g,'r',m.ASK if role==1 else PROMPT)
    else:intake(g,C)


def queue(t,role,first):
    step=2 if role==2 else 0
    body,state=m.sets(t,k=0 if role in (0,3) else None,step=step)
    with pc(t,body) as g:
        if role<=2:
            stage(g,role,state)
            confirm='y' if role else 'ret'
        elif role==3:
            select(g,0,r.READY,state)
            r.key(g,'w',r.POLICY)
            assert g.read(0x100800,1024)==NEW
            confirm='y'
        else:
            select(g,0,r.COMPLETE,state)
            r.key(g,'d','Ready. Request A or B.')
            confirm='a'
        arms=int(role==3)
        assert r.u32(g.read(0x100234,4),0)==arms
        r.media(g,body,ZERO)
        keys=('f10+'+confirm) if first else (confirm+'+f10')
        g.key(keys)
        receipt=halt(g,body,ZERO,arms)
        r.emit('queued',tag=t,role=role,keys=keys,media=m.digest(body),receipt=receipt)
        saved=g.bodies
    visit(t,saved,role if role<3 else 0,(r.READY,r.old.OFFER,r.PART,r.READY,r.COMPLETE)[role],state,'cold')


def tick(g):return g.read(0x10023d,1)[0]


def timed(t,role,n):
    step=0 if role==1 else 2
    body,state=m.sets(t,step=step)
    with pc(t,body) as g:
        stage(g,role,state)
        r.media(g,body,ZERO)
        start=now()
        g.key('y')
        while True:
            before=tick(g)
            if before>=n:break
            assert now()-start<6000000000
        t0=now()
        g.key('f10')
        after=tick(g)
        t1=now()
        r.wait(g,'STOPPED.')
        t2=now()
        end=tick(g)
        assert n<=before<=after<=end<=5-step
        level=step+end
        target=m.sets(t,step=level)[0]
        writes=[0,0,level//2-step//2,(level-1)//2,int(not step)]
        receipt=halt(g,target,writes,0)
        r.emit('timed',tag=t,role=role,threshold=n,counts=[before,after,end],writes=writes,
               observed_us=[(u-start)//1000 for u in (t0,t1,t2)],receipt=receipt,
               before=m.digest(body),after=m.digest(g.bodies))
        return g.bodies,level


def spin(t,interrupt):
    body,state=m.sets(t,k=0)
    row,raw,_=m.CASES[C]
    text=row+str(SPIN)+encode(raw.split())
    pair,_=record(C,1,lab=SPIN)
    end=[]
    for b,p in zip(body[:2],pair,strict=True):
        sector=b'AX83LOG1'+p[520:704]+t.encode()+p[712:768]
        end.append(b[:512]+both(sector)+b[1024:])
    target=tuple(end)+body[2:]
    with pc(t,body) as g:
        select(g,0,r.READY,state)
        r.key(g,'d','Enter header')
        g.type(text)
        g.wait(lambda rows:rows[14]=='Input: '+text)
        start=now()
        g.key('ret')
        def sample():
            d=g.read(0x100234,10)
            return [r.u32(d,0),d[9]]
        while sample()[0]<1:assert now()-start<6000000000
        def user():
            s=regs(g)
            return 'CPL=3' in s and bool(re.search(r'RIP=0*110[0-9a-f]{3}\b',s))
        pre=user()
        a=sample()
        t0=now()
        if interrupt:g.key('f10')
        b=sample()
        t1=now()
        post=user()
        if not interrupt:
            r.wait(g,'Worker stopped.')
            assert 'HLT=0' in regs(g)
            g.key('f10')
        r.wait(g,'STOPPED.')
        t2=now()
        delta=[1,1,0,0,0]
        receipt=halt(g,target,delta,1)
        r.emit('worker',tag=t,interrupt=interrupt,counts=[a,b],in_user=[pre,post],
               observed_us=[(u-start)//1000 for u in (t0,t1,t2)],receipt=receipt,
               writes=delta,before=m.digest(body),after=m.digest(g.bodies))
        return g.bodies


def finish(g,case,arms=0):
    end,writes=g.result,g.delta
    screen=g.screen()[3]
    g.key('f10')
    receipt=halt(g,end,writes,arms)
    r.emit('visit',case=case,tag=g.deck.tag,role=g.role,screen=screen,receipt=receipt,
           writes=writes,before=m.digest(g.start),after=m.digest(end))
    return g.bodies


def visit(t,body,role,status,state,case,action=None,arms=0):
    with pc(t,body) as g:
        g.start=body
        select(g,role,status,state)
        if action:action(g)
        else:
            for k in ('y','spc'):g.key(k)
            quiet(g,state)
        return finish(g,case,arms)


def recover(t,body,level):
    state=m.sets(t)[1]
    if level==1:
        for role in range(3):
            visit(t,body,role,r.REFUSE,r.ZERO,'orphan')
        return
    if level<5:
        visit(t,body,1,r.HOLD,state,'hold')
        def mend(g):
            assert f'At boot: {level-1}/4' in g.screen()[11]
            g.key('y')
            quiet(g,state)
            r.key(g,'r',PROMPT)
            r.key(g,'esc',r.PART)
            quiet(g,state)
            r.key(g,'r',PROMPT)
            quiet(g,state)
            r.key(g,'y',r.DONE)
            r.check(g,state)
            r.saved(g,m.sets(t,step=5)[0],[0,0,2-level//2,2-(level-1)//2,0])
        body=visit(t,body,2,r.PART,state,'mend',mend)
    visit(t,body,1,r.old.KNOWN,state,'closed')


def regress(t):
    empty,_=m.sets(t,k=0)
    half,h=m.sets(t,k=5)
    base,s=m.sets(t)
    def begin(g):
        intake(g,C)
        work(g,C,0,5)
        assert not any(g.screen()[16:21])
    assert visit(t,empty,0,r.READY,r.ZERO,'start',begin,5)==half
    def resume(g):
        g.key('spc')
        quiet(g,h)
        r.key(g,'r','Resume this checked')
        r.key(g,'esc',r.LOCK)
        quiet(g,h)
        r.key(g,'r','Resume this checked')
        r.key(g,'y',r.CONFIRM)
        quiet(g,h)
        work(g,C,5,8)
    assert visit(t,half,0,r.LOCK,h,'resume',resume,3)==base
    def ask(g):
        r.key(g,'d','Ready. Request A or B.')
        r.key(g,'esc','Restored. Demand only.')
        quiet(g,s)
        demand(g,s)
    visit(t,base,0,r.COMPLETE,s,'demand',ask,2)
    def accept(g):
        r.key(g,'r',m.ASK)
        r.key(g,'esc',r.old.OFFER)
        quiet(g,s)
        acceptance(g,s)
    closed=visit(t,base,1,r.old.OFFER,s,'accept',accept)
    assert closed==m.sets(t,step=5)[0]
    recover(t,closed,5)
    for role in range(3):
        visit(t,closed[:2]+empty[2:4]+closed[4:],role,r.REFUSE,r.ZERO,'rewind-review')
    assert visit(t,closed[:2]+base[2:],1,r.old.OFFER,s,'rewind-all',accept)==closed
    def cancel(g):
        r.key(g,'w',r.POLICY)
        assert g.read(0x100800,1024)==NEW
        r.key(g,'esc','Cancelled. No change.')
        g.key('y')
        sleep(.04)
        d=r.check(g,r.ZERO)
        assert not any(d[0x400:]) and not d[0x218]
    visit(t,empty,0,r.READY,r.ZERO,'cancel',cancel,1)
    for name in ('allow','veto'):
        u=tag()
        def propose(g):
            r.key(g,'w',r.POLICY)
            assert g.read(0x100800,1024)==NEW
            r.key(g,'y','Learned policy active.')
            assert g.read(0x100400,1024)==NEW
            intake(g,name)
            work(g,name,0,2)
            assert g.frames==([1,0] if name=='allow' else [0,1])
        out=visit(u,m.sets(u,name,k=0)[0],0,r.READY,r.ZERO,name,propose,3)
        visit(u,out,0,r.COMPLETE,m.sets(u,name)[1],name+'-reopen')


def main():
    r.emit('start',pin=PIN)
    for _ in range(2):
        for role in range(5):
            for first in (True,False):queue(tag(),role,first)
    for _ in range(2):
        for role,limit in ((1,5),(2,3)):
            for n in range(1,limit):
                t=tag()
                recover(t,*timed(t,role,n))
    for interrupt in (True,True,False):
        t=tag()
        body=spin(t,interrupt)
        visit(t,body,0,UNKNOWN,record(C,1,lab=SPIN)[1],'uncertain')
    regress(tag())
    r.emit('end')


if __name__=='__main__':main()
