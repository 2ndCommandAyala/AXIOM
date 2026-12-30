"""One cable set per shift. Only guest keyboard input can change roles."""
from contextlib import contextmanager
from time import sleep,monotonic_ns
from struct import unpack_from
from device96 import (r,m,IMAGE,PIN,tag,trial as q,select,bind,quiet,halt,
                      steps,tick,pc,previous,encode,record,both,UNKNOWN)
assert __debug__

MENU='MENU REQUESTED. Work saved. No active policy or grant.'
R='repeat94'
PLAN=(
    ('compat',5,'f9',False,'plain'),('compat',10,'f9',False,'plain'),
    ('compat',15,'f9',False,'plain'),('compat',5,'f9',True,'plain'),
    ('compat',10,'f9',True,'plain'),('compat',15,'f9',True,'plain'),
    (R,5,'f9+f8',False,'renew'),(R,5,'p+f9',False,'manual'),
    (R,5,'f9+p',True,'manual'),('veto',5,'f9',True,'complete'),
)


def fresh(g):
    z=g.wait(lambda z:'SEED 96' in z[2] and z[16].startswith(r.NEUTRAL))
    assert not any(z[17:]) and not any(g.deck.tag in row for row in z)
    assert g.read(0x41a,2)==g.read(0x41c,2)
    r.clear(g)
    r.media(g,g.bodies,g.total)


@contextmanager
def machine(t,body):
    with r.rig(t,body[:4],image=IMAGE) as deck:
        link=r.Ledger(deck,body)
        with r.desk.boot(IMAGE,scratch_disk=link) as g:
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
    g.wait(lambda z:'SEED 96' in z[2] and z[16].startswith(r.CANCEL))
    r.clear(g)
    r.media(g,g.bodies,g.total)
    r.emit('switch',tag=g.deck.tag,case=case,role=g.role,status=status,offer=d[0x35f],
           debits=d[0x361],arms=r.u32(d,0x234),writes=g.delta,total=g.total,
           returns=g.returns,media=m.digest(g.bodies))



def submit(g,threshold,key):
    t0=monotonic_ns()
    while True:
        a=tick(g)
        if a>=threshold:break
        assert monotonic_ns()-t0<8000000000
    g.key(key)
    b=tick(g)
    return a,b


def cut(g,threshold,key,cancel):
    grouped=g.n>=4
    count=steps.ask(g) if grouped else 1
    g.key('y' if grouped else 'spc')
    a,b=submit(g,threshold,key)
    z=r.wait(g,MENU)
    c=tick(g)
    assert threshold<=a<=b<=c and c%4==0
    k=c//4
    assert g.k<k<=g.k+count
    target,g.expected=q.volumes(*g.config,k)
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
    g.k=k
    assert not any(d[0xc00+96*k:])
    assert not any(d[0x218:0x21b]) and not any(d[0x3d0:0xc00])
    assert d[0x35c:0x363]==bytes([0,1,0,0,0,(k-1)*grouped,1])
    assert not d[0x211] and r.u32(d,0x234)==g.arms
    assert d[0xc00:0xc00+96*k]==g.history
    assert z[10].startswith('F9 again') and 'before F8' in z[12]
    r.saved(g,target,[2*k,2*k,0,0,0])
    for trial in ('f8','y','spc','b','r','w','p','1','ret'):
        g.key(trial)
        sleep(.045)
        assert q.data(g)==d and g.screen()==z
    assert not g.events
    r.media(g,target,g.delta)
    r.emit('park',key=key,counts=[a,b,c],threshold=threshold,frames=frames,
           arms=g.arms,checks=r.u32(d,0x238),flags=d[0x35c:0x363].hex(),
           status=z[3],state=g.expected.hex(),display=z[16:21],
           writes=g.delta,media=m.digest(target))
    if cancel:
        text=q.PAUSED if k<g.n else r.COMPLETE
        r.key(g,'esc',text)
        after=q.data(g)
        assert not after[0x362] and after[0x35d]==int(k<g.n)
        for blocked in ('spc','y','b'):
            g.key(blocked)
            sleep(.05)
            assert q.data(g)==after
        assert not after[0x218] and not after[0x360]
        r.check(g,g.expected)
        r.media(g,target,g.delta)
    return k


def no_credit(g,state):
    for key in ('y','b','y','spc'):
        g.key(key)
        sleep(.06)
        d=r.check(g,state)
        assert not d[0x218] and not any(d[0x35d:0x363])
        assert not r.u32(d,0x234) and not d[0x23d]
        r.media(g,g.bodies,g.total)


def shift(t,name,n,key,cancel,choice):
    learned=name!='compat'
    r.emit('fixed',tag=t,name=name,choice=choice,cancel=cancel)
    with machine(t,q.volumes(t,name,learned,0)[0]) as g:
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
        end=(m.sets(t,'veto',step=5)[0] if name=='veto' else
             q.volumes(t,name,learned,size,manual,True)[0])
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


def priority(t,keys):
    # Second worker spins until the timer fires. Ask for a menu in the
    # intent sequence. F10 must still win. No issued command is undone.
    body,empty=m.sets(t,k=0)
    pair,state=record('compat',3,lab=5)
    parts=[]
    for b,p in zip(body[:2],pair,strict=True):
        dst=bytearray(b)
        for i in (512,1024,1536):
            dst[i:i+512]=both(b'AX83LOG1'+p[i+8:i+192]+t.encode()+p[i+200:i+256])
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
    previous.visit(t,saved,0,UNKNOWN if c==6 else r.REFUSE,state if c==6 else r.ZERO,'cold-priority')


def controls():
    for keys in ('f9','f9+f10','f10+f9','p+f9+f10'):priority(tag(),keys)
    # Idle chord must not restart; no external reset command is available.
    for keys in ('f9+f8','f9+y'):
        t=tag()
        with pc(t,m.sets(t,k=0)[0]) as g:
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


def main():
    bind()
    r.emit('start',pin=PIN)
    controls()
    for args in PLAN:shift(tag(),*args)
    r.emit('earlier')
    steps.controls()
    steps.timeout()
    steps.timed()
    steps.pause()
    steps.compare()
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
