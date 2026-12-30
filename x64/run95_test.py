"""Only synthetic keyboard inputs, read-only observation and disposable drives."""
from struct import unpack_from
from time import sleep,monotonic_ns
from contextlib import contextmanager
from device95 import (bind,pc,r,m,trial as q,PIN,tag,tick,halt,visit,select,
                      UNKNOWN,record,both,encode)

assert __debug__
R='repeat94'
FIXTURES=('compat',R,'timing','veto')


@contextmanager
def begin(case,name=R):
    t=tag()
    learned=name!='compat'
    r.emit('case',tag=t,case=case,name=name)
    with pc(t,q.volumes(t,name,learned,0)[0]) as g:
        q.start(g,t,name,learned)
        if learned:q.propose(g,0)
        q.grant(g,1,0,int(learned))
        g.n=len(m.CASES[name][1].split())
        g.spent=0
        yield g


def idle(g,offer=0):
    d=q.data(g)
    assert d[0x35d:0x362]==bytes([0,0,offer,0,g.spent])
    assert g.k==d[0x2a4] and r.u32(d,0x234)==g.arms
    r.media(g,g.result,g.delta)


def ask(g):
    n=min(4,g.n-g.k)
    assert n>=3
    old=q.data(g)
    prompt=f'Run {n} more reports? Y starts. Esc cancels. P pauses. F10 stops.'
    status=r.key(g,'b',prompt,g.k)[3]
    assert status==prompt
    idle(g,n)
    d=q.data(g)
    assert d==old[:0x35f]+bytes([n])+old[0x360:]
    r.emit('offer',k=g.k,count=n,status=status,arms=g.arms,spent=g.spent,
           writes=g.delta,media=m.digest(g.result))
    return n


def run(g,group,manual=0,active=1,cut=None):
    n=ask(g) if group else 1
    t0=monotonic_ns()
    g.key('y' if group else 'spc')
    k=g.k+n
    samples=[]
    if cut:
        while True:
            a=tick(g)
            if a>=cut:break
            assert monotonic_ns()-t0<8000000000
        g.key('p')
        b=tick(g)
        # The unit-one status remains painted until the second return.
        # Never treat that old screen as the response to this P.
        z=g.wait(lambda z:z[3].startswith((q.PAUSED,r.COMPLETE,r.STEP))
                 and z[15].partition(': ')[2].split()[:1] not in ([],['1']))
        k=int(z[15].split(': ')[1].split()[0],16)
        samples=[a,b,tick(g)]
        assert z[3].startswith(q.PAUSED) and g.k<k<=g.k+n
        active=0
    else:
        r.wait(g,r.COMPLETE if k==g.n else r.STEP,k)
    # No fresh key during this interval. Ensure budget exhaustion is stable.
    sleep(.12)
    body,g.expected=q.volumes(*g.config,k,manual)
    d=r.check(g,g.expected)
    frames=[]
    for i in range(g.k,k):
        off=0xc00+i*96
        f=d[off:off+96]
        vec,err,ip,cs,flags,sp,ss,val,code,stack,ticks,job,pos,arg,ok,late,arm=unpack_from('<10QHBBIBB2xI',f)
        g.arms+=1
        assert (vec,err,cs,ss,sp,ok,late,arm)==(32,0,51,59,0x113000,1,0,g.arms)
        assert 0x110000<=ip<0x111000 and flags&0x3000==0 and 0<ticks<=59659
        assert code&~0x60==0x110005 and stack&~0x60==(1<<63)|0x112007
        assert g.expected[36+pos*8]==i+1
        frames.append([pos,job,arg,val,ticks,arm])
        g.history+=f
        g.spent+=int(group)
    g.k=k
    assert not any(d[0xc00+96*k:])
    r.saved(g,body,[2*(k-g.start)]*2+[0,0,0])
    q.verify(g,0 if cut else 6 if k==g.n else 5,active,int(bool(cut)))
    assert d[0x35d:0x362]==bytes([int(bool(cut)),0,0,0,g.spent])
    z=g.screen()
    r.emit('run',key='y' if group else 'spc',k=k,threshold=cut,counts=samples,
           frames=frames,spent=g.spent,arms=g.arms,checks=r.u32(d,0x238),
           active=d[0x218],paused=d[0x35d],manual=d[0x23f],status=z[3],
           display=z[16:21],state=g.expected.hex(),writes=g.delta,media=m.digest(body))


def compare():
    for _ in range(2):
        for name in FIXTURES:
            for grouped in (False,True):
                with begin('limited' if grouped else 'single',name) as g:
                    while g.k<g.n:
                        run(g,grouped and g.n-g.k>=3,active=int(name!='compat'))
                    q.close(g)


def pause():
    for _ in range(2):
        for grouped in (False,True):
            for n in (5,6,7):
                with begin('latch' if grouped else 'step-p') as g:
                    run(g,grouped,cut=n)
                    before=q.data(g)
                    for key in ('spc','y','b','ret'):
                        g.key(key)
                        sleep(.06)
                        assert q.data(g)==before
                    choice='manual' if n==5 else 'renew'
                    active=q.resume(g,choice,1)
                    manual=g.k+1 if not active else 0
                    idle(g)
                    while g.k<g.n:run(g,g.n-g.k>=3,manual,active)
                    q.close(g)


def controls():
    with begin('cancel') as g:
        for combo in ('y+b','b+y','esc','y','b','esc','y','b','spc'):
            g.key(combo)
            sleep(.12)
            offer=q.data(g)[0x35f]
            assert offer==(4 if combo in ('b+y','b') else 0)
            idle(g,offer)
            r.emit('input',key=combo,offer=offer,state=q.data(g)[0x35d:0x362].hex(),
                   arms=g.arms,writes=g.delta,media=m.digest(g.result))
        ask(g)
        r.key(g,'p',q.PAUSED)
        q.log(g,'pause',0,0,1)
        assert not any(q.data(g)[0x35e:0x362])
        q.close(g)
    for name in ('timing','veto'):
        with begin('short',name) as g:
            for key in ('b','y'):
                r.key(g,key,r.STEP)
                sleep(.08)
                idle(g)
            q.close(g)
    for combo in ('y+f10','f10+y','y+p+f10'):
        with begin('queued-'+combo) as g:
            ask(g)
            q.close(g,combo)
    with begin('cold','compat') as g:
        run(g,True,active=0)
        t=g.config[0]
        body=q.close(g)
    with pc(t,body) as g:
        q.start(g,t,'compat',False,5)
        g.spent=0
        g.n=8
        for key in ('b','y','spc'):
            g.key(key)
            sleep(.08)
            idle(g)
        q.resume(g,'plain',0)
        idle(g)
        run(g,True,active=0)
        q.close(g)
    for unit in (0,2,4):
        with begin('change-'+str(unit)) as g:
            ask(g)
            p=g.deck.vol[unit] if unit<4 else g.deck.point
            body=list(g.result)
            old=body[unit]
            body[unit]=old[:512]+bytes([old[512]^1])+old[513:]
            with p.open('r+b',buffering=0) as f:
                f.seek(512)
                assert f.write(body[unit][512:1024])==512
            r.key(g,'y',r.REFUSE)
            d=r.check(g,r.ZERO)
            assert not any(d[0x35d:]) and not d[0x218] and r.u32(d,0x234)==2
            r.saved(g,tuple(body),g.delta)
            r.emit('refuse',unit=unit,key='y',media=m.digest(g.result),writes=g.delta)
            q.close(g)


def timed():
    for _ in range(2):
        for n in (5,6,7):
            with begin('brake') as g:
                t=g.config[0]
                ask(g)
                start=monotonic_ns()
                g.key('y')
                while True:
                    d=g.read(0x10023d,0x125)
                    a=d[0]
                    if a>=n:break
                    assert monotonic_ns()-start<8000000000
                g.key('f10')
                b=tick(g)
                r.wait(g,'STOPPED.')
                c=tick(g)
                assert n<=a<=b<=c<=20
                arms=r.u32(g.read(0x100234,4),0)
                writes=[(c+1)//2,c//2,0,0,0]
                full=q.volumes(t,R,True,5)[0]
                end=tuple(x[:512*(w+1)]+y[512*(w+1):] for x,y,w in zip(full,g.bodies,writes,strict=True))
                receipt=halt(g,end,writes,arms)
                r.emit('brake',threshold=n,counts=[a,b,c],credit=d[-2],debits=d[-1],
                       receipt=receipt,writes=writes,media=m.digest(end))
                body=g.bodies
            if c%2:status,state=r.REFUSE,r.ZERO
            else:
                status=UNKNOWN if c%4 else r.COMPLETE if c==20 else r.LOCK
                state=body[0][c//2*512+24:c//2*512+192]
            visit(t,body,0,status,state,'cold-stop')


def timeout():
    # Lab 5 loops on the second worker only. No result for that intent.
    t=tag()
    name='compat'
    body,empty=m.sets(t,k=0)
    def at(count):
        pair,state=record(name,count,lab=5)
        parts=[]
        for b,p in zip(body[:2],pair,strict=True):
            s=bytearray(b)
            for i in range(512,512*(count+1),512):
                s[i:i+512]=both(b'AX83LOG1'+p[i+8:i+192]+t.encode()+p[i+200:i+256])
            parts.append(bytes(s))
        return tuple(parts)+body[2:],state
    with pc(t,body) as g:
        select(g,0,r.READY,empty)
        row,raw,_=m.CASES[name]
        text=row+'5'+encode(raw.split())
        r.key(g,'d','Enter header')
        g.type(text)
        g.wait(lambda z:z[14]=='Input: '+text)
        r.key(g,'ret',r.STEP,1)
        first,state=at(2)
        r.check(g,state)
        r.saved(g,first,[2,2,0,0,0])
        r.key(g,'b','Run 4 more reports?')
        r.key(g,'y','Worker stopped.')
        d=q.data(g)
        assert d[0x35d:0x362]==bytes([0,0,0,0,1]) and d[0x2a1]==4
        assert r.u32(d,0x234)==2 and d[0x23d]==6
        for key in ('y','b','spc'):
            g.key(key)
            sleep(.06)
            assert q.data(g)==d
        end,state=at(3)
        g.key('f10')
        receipt=halt(g,end,[3,3,0,0,0],2)
        r.emit('timeout',tag=t,credit=d[0x360],debits=d[0x361],receipt=receipt,media=m.digest(end))
        body=g.bodies
    visit(t,body,0,UNKNOWN,state,'cold-timeout')


def main():
    bind()
    r.emit('start',pin=PIN)
    controls()
    timeout()
    timed()
    pause()
    compare()
    r.emit('regression')
    for args in q.CASES94:
        t=tag()
        body=q.run(t,*args)
        if args[0]=='withdraw':q.handoff(t,body)
    for name in q.NEGATIVE:q.negative(tag(),name)
    r.emit('controls')
    q.stops()
    r.emit('end')


if __name__=='__main__':main()
