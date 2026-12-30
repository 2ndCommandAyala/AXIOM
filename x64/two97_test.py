"""Real guest controls. The harness changes no attachments inside a pair."""
from time import monotonic,sleep
from device97 import (PIN,CUTS,r,m,q,tag,tick,quiet,halt,select,machine,pc,change,join,one,prev)
from brake93_test import PROMPT,intake,UNKNOWN
from contextlib import contextmanager

assert __debug__
PAIRS=[('plain','renew'),('manual','plain'),('veto','manual'),('veto','veto')]
FULL=[0,0,2,2,1]


@contextmanager
def mapping(first):
    # Reuse every original worker/privilege/status check, changing only
    # the expected physical disk layout and the explicit menu selector.
    choose,fixture=q.select,q.volumes
    def physical(*args,**kwargs):
        body,s=one(*args,**kwargs)
        return join(first,body),s
    q.select,q.volumes=select,physical
    try:yield
    finally:q.select,q.volumes=choose,fixture


def close(g,body,writes,arms=0):
    g.key('f10')
    receipt=halt(g,body,writes,arms)
    return receipt


def pair(t,cases):
    empty=m.sets(t,k=0)[0]
    r.emit('pair',tag=t,cases=cases)
    with machine(t,empty) as g:
        prior=None
        states=[]
        for lane,op in enumerate(cases):
            g.lane=lane
            if lane:
                # Cancel the second selection, try to reuse Y and F8,
                # and enter partial input before leaving that role.
                g.key('4')
                g.wait(lambda z:z[16].startswith('Start DISPATCH? Shift 2.'))
                g.key('esc')
                g.wait(lambda z:z[16].startswith(r.CANCEL))
                for k in ('y','f8','r','7'):
                    g.key(k)
                    sleep(.05)
                    assert g.screen()[16].startswith(r.CANCEL)
                    r.clear(g)
                    r.media(g,g.bodies,g.total)
                select(g,0,r.READY,r.ZERO)
                r.key(g,'d','Enter header')
                g.type('1141')
                g.wait(lambda z:z[14]=='Input: 1141')
                r.saved(g,prior,r.NONE)
                change(g,'partial-input')
            name='veto' if op=='veto' else 'timing'
            n=2 if name=='veto' else 3
            learned=op!='plain'
            with mapping(prior):
                q.start(g,t,name,learned)
                prev.no_credit(g,r.ZERO)
                assert '1141' not in g.screen()[14]
                if learned:q.propose(g,0)
                q.grant(g,1,0,int(learned))
                q.pause(g)
                active=q.resume(g,op if op!='veto' else 'renew',1)
                manual=2 if op=='manual' else 0
                for j in range(2,n+1):q.grant(g,j,manual,active)
                states.append(g.expected)
                change(g,'work')
            select(g,0,r.COMPLETE,g.expected)
            q.demand(g,g.expected)
            change(g,'details')
            select(g,1,r.old.OFFER,g.expected)
            r.key(g,'r',m.ASK)
            quiet(g,g.expected)
            change(g,'pending')
            select(g,1,r.old.OFFER,g.expected)
            prev.no_credit(g,g.expected)
            r.key(g,'r',m.ASK)
            quiet(g,g.expected)
            r.key(g,'y',r.old.LOCAL)
            raw=m.sets(t,'veto',step=5)[0] if op=='veto' else one(t,name,learned,n,manual,True)[0]
            target=join(prior,raw)
            r.check(g,g.expected)
            r.saved(g,target,FULL)
            change(g,'accepted')
            if not lane:prior=g.bodies
        for lane in (0,1):
            g.lane=lane
            for role in (0,2,1):
                text=r.SEALED if role==2 else r.old.KNOWN
                select(g,role,text,states[lane])
                r.key(g,'r',text)
                prev.no_credit(g,states[lane])
                if not lane or role!=1:change(g,'closed')
        # This final halt has zero current writes, but cumulative counters.
        g.key('f10')
        r.wait(g,'STOPPED. Cold boot required.')
        sleep(.06)
        assert 'HLT=1' in g.call('human-monitor-command',**{'command-line':'info registers'})
        r.safe(g)
        assert not any(g.read(0x114000,12288))
        d=q.data(g)
        assert not any(d[:0x211]) and d[0x211]==2 and not any(d[0x212:])
        r.media(g,g.bodies,g.total)
        g.terminal=True
        r.emit('sealed',tag=t,returns=g.returns,total=g.total,media=m.digest(g.bodies))

def visit(t,body,role,text,state,case,lane=1,level=0):
    with pc(t,body) as g:
        g.lane=lane
        select(g,role,text,state)
        for key in ('y','spc','b','y'):
            g.key(key)
            sleep(.05)
        quiet(g,state)
        after,writes=body,r.NONE
        if level:
            assert role==2 and 2<=level<=4
            assert f'At boot: {level-1}/4' in g.screen()[11]
            r.key(g,'r',PROMPT)
            r.key(g,'esc',r.PART)
            quiet(g,state)
            r.key(g,'r',PROMPT)
            quiet(g,state)
            r.key(g,'y',r.DONE)
            r.check(g,state)
            base=m.sets(t,step=5)[0]
            after=join(base,base)
            writes=[0,0,2-level//2,2-(level-1)//2,0]
            r.saved(g,after,writes)
        if text==r.REFUSE:
            for key in ('r','y','w','y','d','spc'):g.key(key)
            quiet(g,state)
        status=g.screen()[3]
        receipt=close(g,after,writes)
        r.emit('open',tag=t,lane=lane,role=role,case=case,screen=status,before=m.digest(body),
               after=m.digest(after),writes=writes,receipt=receipt)
    return after


def interrupted(t,role,n):
    base=m.sets(t,step=5)[0]
    case=('review' if role else 'work')+'Cut'+str(n)
    start,state=m.sets(t,k=None if role else 0)
    body=join(base,start)
    if role:
        end=join(base,m.sets(t,step=n)[0])
        writes=[0,0,n//2,(n-1)//2,1]
    else:
        done=m.sets(t,k=1)[0]
        writes=[(n+1)//2,n//2,0,0,0]
        files=tuple(d[:(w+1)*512]+b[(w+1)*512:] for w,d,b in zip(writes,done,start,strict=True))
        end=join(base,files)
    with machine(t,body,case) as g:
        g.lane=1
        select(g,role,r.old.OFFER if role else r.READY,state)
        if role:
            r.key(g,'r',m.ASK)
            quiet(g,state)
        else:intake(g,'compat')
        g.key('y' if role else 'ret')
        stop=monotonic()+8
        while g.read(0x10023e,1)!=b'\x01':
            assert monotonic()<stop
            sleep(.01)
        assert 'HLT=1' in g.call('human-monitor-command',**{'command-line':'info registers'})
        d=q.data(g)
        arms=r.u32(d,0x234)
        assert d[0x23d]==n and not d[0x35c] and arms==int(not role and n>=3)
        r.media(g,end,writes)
        g.bodies,g.total,g.terminal=r.actual(g),writes,True
        r.emit('cut',tag=t,case=case,pin=CUTS[case],before=m.digest(body),
               after=m.digest(g.bodies),arms=arms,writes=writes)
        observed=g.bodies
    if not role:
        if n==2:
            state=observed[0][21*512+24:21*512+192]
            visit(t,observed,0,UNKNOWN,state,case)
        elif n==4:visit(t,observed,0,r.LOCK,m.sets(t,k=1)[1],case)
        else:visit(t,observed,0,r.REFUSE,r.ZERO,case)
    elif n==1:
        for j in range(3):visit(t,observed,j,r.REFUSE,r.ZERO,case)
    else:
        if n<5:
            visit(t,observed,1,r.HOLD,state,case)
            observed=visit(t,observed,2,r.PART,state,case,level=n)
        visit(t,observed,1,r.old.KNOWN,state,case)
    visit(t,observed,1,r.old.KNOWN,state=m.sets(t)[1],case='first-retained',lane=0)


def controls(t):
    base,state=m.sets(t,step=5)
    before=join(base,m.sets(t)[0])
    both=join(base,base)
    # Menu F10 while waiting for confirmation must never start the role.
    with pc(t,base) as g:
        g.key('4')
        g.wait(lambda z:z[16].startswith('Start DISPATCH? Shift 2.'))
        g.key('f10')
        g.wait(lambda z:z[16].startswith('STOPPED. Restart required.'))
        g.key('y')
        sleep(.06)
        assert 'HLT=1' in g.call('human-monitor-command',**{'command-line':'info registers'})
        r.clear(g)
        r.media(g,base,r.NONE)
        g.terminal=True
        r.emit('transition',tag=t,media=m.digest(base),writes=r.NONE)
    visit(t,base,0,r.READY,r.ZERO,'transition')
    other=m.sets(t,'other',step=5)[0]
    assert other[4][656:696]==base[4][656:696] and other[4]!=base[4]
    def replace(first):return tuple(a[:10752]+b[10752:] for a,b in zip(first,both,strict=True))
    damaged=bytearray(both[4])
    for j in (200,456):damaged[21*512+j]^=1
    partial=replace(m.sets(t,step=4)[0])
    for case,body in [('predecessor',replace(other)),('incomplete',partial),
                      ('complement',both[:4]+(bytes(damaged),)),
                      ('keep-reservation',before[:4]+both[4:]),
                      ('missing-first',m.sets(t,k=0)[0])]:
        for j in range(3):visit(t,body,j,r.REFUSE,r.ZERO,case)
    for j in range(3):visit(t,partial,j,r.REFUSE,r.ZERO,'surviving-second',lane=0)
    visit(t,both,1,r.old.KNOWN,state,'sealed')
    # Coordinated rewind of second work, reviews and reservation only.
    visit(t,base,0,r.READY,r.ZERO,'rewind-empty')
    with pc(t,before) as g:
        g.lane=1
        select(g,1,r.old.OFFER,state)
        r.key(g,'r',m.ASK)
        quiet(g,state)
        r.key(g,'y',r.old.LOCAL)
        r.saved(g,both,FULL)
        receipt=close(g,both,FULL)
        r.emit('repeat',tag=t,before=m.digest(before),after=m.digest(both),writes=FULL,receipt=receipt)


def main():
    r.emit('begin',pin=PIN)
    for cases in PAIRS:pair(tag(),cases)
    for role,limit in enumerate((4,5)):
        for n in range(1,limit+1):interrupted(tag(),role,n)
    controls(tag())
    r.emit('end')


if __name__=='__main__':main()
