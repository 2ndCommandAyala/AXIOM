"""All nine cuts and coordinated rollback on the source-aware format."""
from time import monotonic,sleep
from device99 import (PIN,CUTS,r,m,q,tag,quiet,select,machine,pc,change,join,fixture,volume,both)
from brake93_test import PROMPT,intake,UNKNOWN
from two97_test import close,FULL
from history98_test import comparison,TITLE
assert __debug__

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
            base=fixture(t,step=5)[0]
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
    base=fixture(t,step=5)[0]
    case=('review' if role else 'work')+'Cut'+str(n)
    start,state=fixture(t,k=None if role else 0)
    body=join(base,start)
    if role:
        end=join(base,fixture(t,step=n)[0])
        writes=[0,0,n//2,(n-1)//2,1]
    else:
        done=fixture(t,k=1)[0]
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
            raw=observed[0][21*512+24:21*512+192]
            assert raw[26:30]==bytes([3,0,0,0])
            state=raw[:26]+bytes(4)+raw[30:]
            visit(t,observed,0,UNKNOWN,state,case)
        elif n==4:visit(t,observed,0,r.LOCK,fixture(t,k=1)[1],case)
        else:visit(t,observed,0,r.REFUSE,r.ZERO,case)
    elif n==1:
        for j in range(3):visit(t,observed,j,r.REFUSE,r.ZERO,case)
    else:
        if n<5:
            visit(t,observed,1,r.HOLD,state,case)
            observed=visit(t,observed,2,r.PART,state,case,level=n)
        visit(t,observed,1,r.old.KNOWN,state,case)
    visit(t,observed,1,r.old.KNOWN,state=fixture(t)[1],case='first-retained',lane=0)


def controls(t):
    base,state=fixture(t,step=5)
    before=join(base,fixture(t)[0])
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
    other=fixture(t,'other',step=5)[0]
    assert other[4][656:696]==base[4][656:696] and other[4]!=base[4]
    def replace(first):return tuple(a[:10752]+b[10752:] for a,b in zip(first,both,strict=True))
    damaged=bytearray(both[4])
    for j in (200,456):damaged[21*512+j]^=1
    partial=replace(fixture(t,step=4)[0])
    for case,body in [('predecessor',replace(other)),('incomplete',partial),
                      ('complement',both[:4]+(bytes(damaged),)),
                      ('keep-reservation',before[:4]+both[4:]),
                      ('missing-first',fixture(t,k=0)[0])]:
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


def negative(t):
    base,state=volume('Www',t,'timing',True,3,0,True)
    direct,_=volume('Ggg',t,'timing',True,3,0,True)
    full=join(base,base)
    substitute=tuple(g[:10752]+v[10752:] for g,v in zip(direct,full,strict=True))
    r.emit('damage',tag=t)
    for role in (0,1,2):
        visit(t,substitute,role,r.REFUSE,r.ZERO,'source-only')
    # Same old format is supported by its own pinned image, not this one.
    from device97 import join as legacy
    from record94 import volumes
    old=volumes(t,'timing',True,3,0,True)[0]
    visit(t,old,1,r.REFUSE,r.ZERO,'legacy',lane=0)
    visit(t,legacy(old,old),1,r.REFUSE,r.ZERO,'legacy-pair')
    visit(t,full[:2]+legacy(old,old)[2:],1,r.REFUSE,r.ZERO,'mixed')
    for label,ids,n,b,mask in (
        ('unknown',(0,1),21,50,6),('empty',(0,1),21,50,1),('continued-first',(0,1),21,50,4),
        ('future',(0,1),21,51,128),('crossed',(0,1),23,50,3),('intent-differs',(0,1),22,50,3),
        ('review',(2,3),21,195,1),('ack',(2,3),22,195,1),('reservation',(4,),21,195,1),
        ('mirror',(1,),26,306,1),('prefix',(0,1),21,204,1)):
        v=list(full)
        for j in ids:
            disk=bytearray(v[j])
            at=n*512+b
            disk[at]^=mask
            if b<256:disk[at+256]^=mask
            v[j]=bytes(disk)
        visit(t,tuple(v),1,r.REFUSE,r.ZERO,label)
    for name,key,target in [('prior','esc',join(direct,base)),('current','c',join(base,direct))]:
        with pc(t,full) as g:
            g.lane=1
            select(g,1,TITLE,state)
            z=comparison(g,state)
            for j,v in enumerate(target):
                if v==full[j]:continue
                p=g.deck.vol[j] if j<4 else g.deck.point
                with p.open('r+b',buffering=0) as stream:assert stream.write(v)==len(v)
            r.media(g,target,r.NONE)
            g.bodies=target
            out=r.key(g,key,r.REFUSE)
            d=r.check(g,r.ZERO)
            assert not any(d[0x391:]) and not any(g.read(0x114000,12288))
            assert not any('Source by grant' in a or 'late steps' in a for a in out)
            for k in ('c','r','y','esc'):
                g.key(k)
                sleep(.05)
                assert g.screen()==out
            receipt=close(g,target,r.NONE)
            r.emit('changed',case=name,tag=t,screen=z,status=out[3],receipt=receipt,key=key,
                   before=m.digest(full),after=m.digest(target),writes=g.total)


if __name__=='__main__':
    r.emit('begin',pin=PIN)
    for role,limit in enumerate((4,5)):
        for n in range(1,limit+1):interrupted(tag(),role,n)
    controls(tag())
    negative(tag())
    r.emit('end')
