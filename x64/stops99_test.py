"""Versioned media for the Seed 94 stop and 96B fixed-menu matrices.
Separate from the new source and interruption suites. No retry loop.
"""
from device99 import (q,r,m,tag,pc,select,change,machine,fixture,volume,halt,PIN,quiet,both,ZERO,mapping)
from brake93_test import C,PROMPT,intake,encode,NEW,record,SPIN,UNKNOWN,regs
from leave96_test import PLAN,steps,cut,no_credit,submit
from time import monotonic_ns as now,sleep
import re
assert __debug__

def stage(g,role,state):
    select(g,role,(r.READY,r.old.OFFER,r.PART)[role],state)
    if role:
        r.key(g,'r',m.ASK if role==1 else PROMPT)
    else:intake(g,C)


def queue(t,role,first):
    step=2 if role==2 else 0
    body,state=fixture(t,k=0 if role in (0,3) else None,step=step)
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
    body,state=fixture(t,step=step)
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
        target=fixture(t,step=level)[0]
        writes=[0,0,level//2-step//2,(level-1)//2,int(not step)]
        receipt=halt(g,target,writes,0)
        r.emit('timed',tag=t,role=role,threshold=n,counts=[before,after,end],writes=writes,
               observed_us=[(u-start)//1000 for u in (t0,t1,t2)],receipt=receipt,
               before=m.digest(body),after=m.digest(g.bodies))
        return g.bodies,level


def spin(t,interrupt):
    body,state=fixture(t,k=0)
    row,raw,_=m.CASES[C]
    text=row+str(SPIN)+encode(raw.split())
    pair,_=record(C,1,lab=SPIN)
    end=[]
    for b,p in zip(body[:2],pair,strict=True):
        sector=b'AX99LOG1'+p[520:562]+bytes([3,0,0,0])+p[566:704]+t.encode()+p[712:768]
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
    state=fixture(t)[1]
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
            r.saved(g,fixture(t,step=5)[0],[0,0,2-level//2,2-(level-1)//2,0])
        body=visit(t,body,2,r.PART,state,'mend',mend)
    visit(t,body,1,r.old.KNOWN,state,'closed')


def stops():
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


def priority(t,keys):
    # Second worker spins until the timer fires. Ask for a menu in the
    # intent sequence. F10 must still win. No issued command is undone.
    body,empty=fixture(t,k=0)
    pair,state=record('compat',3,lab=5)
    parts=[]
    for b,p in zip(body[:2],pair,strict=True):
        dst=bytearray(b)
        for i in (512,1024,1536):
            source=3 if i<1536 else 27
            dst[i:i+512]=both(b'AX99LOG1'+p[i+8:i+50]+bytes([source,0,0,0])+p[i+54:i+192]+t.encode()+p[i+200:i+256])
        parts.append(bytes(dst))
    with pc(t,body) as g:
        select(g,0,r.READY,empty)
        row,raw,_=m.CASES['compat']
        text=row+'5'+encode(raw.split())
        r.key(g,'d','Enter header')
        g.type(text)
        g.wait(lambda z:z[14]=='Input: '+text)
        r.key(g,'ret',r.STEP,1)
        r.key(g,'b','Run 4 more reports?')
        g.key('y')
        a,b=submit(g,5,keys)
        if keys=='f9':
            r.wait(g,'Worker stopped.')
            d=q.data(g)
            assert d[0x2a1]==4 and not d[0x362] and d[0x211]==6
            for key in ('f8','spc','b','y'):
                g.key(key)
                sleep(.05)
                assert q.data(g)==d
            g.key('f10')
        r.wait(g,'STOPPED.')
        c=tick(g)
        assert 5<=a<=b<=c<=6
        arms=r.u32(g.read(0x100234,4),0)
        writes=[3,c-3,0,0,0]
        end=tuple(x[:512*(n+1)]+y[512*(n+1):] for x,y,n in
                  zip(parts,body[:2],writes[:2],strict=True))+body[2:]
        receipt=halt(g,end,writes,arms)
        r.emit('priority',tag=t,keys=keys,counts=[a,b,c],writes=writes,
               receipt=receipt,media=m.digest(end))
        saved=g.bodies
    visit(t,saved,0,UNKNOWN if c==6 else r.REFUSE,state if c==6 else r.ZERO,'cold-priority')


def controls():
    for keys in ('f9','f9+f10','f10+f9','p+f9+f10'):priority(tag(),keys)
    # Idle chord must not restart; no external reset command is available.
    for keys in ('f9+f8','f9+y'):
        t=tag()
        with pc(t,fixture(t,k=0)[0]) as g:
            select(g,0,r.READY,r.ZERO)
            g.key(keys)
            r.wait(g,'STOPPED. Cold boot required.')
            g.key('f8')
            g.key('y')
            sleep(.08)
            assert 'HLT=1' in g.call('human-monitor-command',**{'command-line':'info registers'})
            r.clear(g)
            r.media(g,g.bodies,r.NONE)
            assert not g.events
            g.terminal=True
            r.emit('chord',tag=t,keys=keys,media=m.digest(g.bodies),writes=g.total)


def shift(t,name,n,key,cancel,choice):
    learned=name!='compat'
    r.emit('fixed',tag=t,name=name,choice=choice,cancel=cancel)
    path=list('W'+'w'*9 if learned else 'O'*10)
    with machine(t,fixture(t,k=0)[0]) as g, mapping(None,path):
        q.start(g,t,name,learned)
        if learned:q.propose(g,0)
        g.n=len(m.CASES[name][1].split())
        g.spent=0
        q.grant(g,1,0,int(learned))
        k=cut(g,n,key,cancel)
        size=g.n
        change(g,'work')
        manual=0
        if k<size:
            q.start(g,t,name,learned,k)
            no_credit(g,g.expected)
            active=q.resume(g,choice,0)
            if choice=='renew':path[k]='W'
            if choice=='manual':path[k:]=['M']*(len(path)-k)
            if choice=='manual':manual=k+1
            assert not any(q.data(g)[0x35d:0x363])
            for i in range(k+1,size+1):q.grant(g,i,manual,active)
            change(g,'complete')
        body,state=q.volumes(t,name,learned,size,manual)
        assert body==g.bodies
        select(g,0,r.COMPLETE,state)
        q.demand(g,state)
        change(g,'inspection')
        select(g,2,r.HOLD,state)
        no_credit(g,state)
        change(g,'no-repair')
        select(g,1,r.old.OFFER,state)
        r.key(g,'r',m.ASK)
        quiet(g,state)
        change(g,'pending')
        select(g,1,r.old.OFFER,state)
        no_credit(g,state)
        r.key(g,'r',m.ASK)
        quiet(g,state)
        r.key(g,'y',r.old.LOCAL)
        r.check(g,state)
        end=q.volumes(t,name,learned,size,manual,True)[0]
        r.saved(g,end,[0,0,2,2,1])
        change(g,'accepted')
        for role in (0,2,1):
            select(g,role,r.SEALED if role==2 else r.old.KNOWN,state)
            no_credit(g,state)
            r.key(g,'r',r.SEALED if role==2 else r.old.KNOWN)
            no_credit(g,state)
            if role!=1:change(g,'closed')
        assert g.total==[2*size,2*size,2,2,1]
        g.key('f10')
        r.wait(g,'STOPPED. Cold boot required.')
        sleep(.06)
        assert 'HLT=1' in g.call('human-monitor-command',**{'command-line':'info registers'})
        r.safe(g)
        assert not any(g.read(0x114000,12288))
        d=q.data(g)
        assert not any(d[:0x211]) and d[0x211]==2 and not any(d[0x212:])
        g.terminal=True
        r.emit('closed',tag=t,returns=g.returns,total=g.total,media=m.digest(g.bodies))



if __name__=='__main__':
    r.emit('start',pin=PIN)
    controls()
    for args in PLAN:shift(tag(),*args)
    r.emit('controls')
    stops()
    r.emit('end')
