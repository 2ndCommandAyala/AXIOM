"""Run on the ordinary image. Only keys select, propose, confirm or resume."""
from device94 import (r,m,pc,select,halt,tag,stops,visit,PIN,ZERO,intake,NEW,quiet)
from brake93_test import demand
from cases94 import CASES94,NEGATIVE
from record94 import volumes
from struct import unpack_from
from time import sleep

assert __debug__
PAUSED='PAUSED. Progress kept.'
ASK='AB remainder may delay review.'
REVIEW='Resume this checked'
LEARNED='Learned policy active.'
BANNED=('spc','y','ret','2','3','d','g','p','esc')


def data(g):return g.read(0x100000,4096)


def verify(g,mode,active,paused):
    d=r.check(g,g.expected)
    assert [d[0x211],d[0x218],d[0x35d]]==[mode,active,paused]
    assert d[0x400:0x800]==(NEW if active else bytes(1024))
    assert d[0x800:0xc00]==(NEW if mode==1 else bytes(1024))
    assert not any(d[0x3d0:0x400])
    assert r.u32(d,0x228)==g.models and r.u32(d,0x234)==g.arms
    assert d[0x23d]==sum(g.delta)
    assert not any(d[0xc00:0xc00+g.start*96])
    assert d[0xc00+g.start*96:0xc00+g.k*96]==g.history
    if paused:
        assert 'Paused.' in g.screen()[12] and 'F10 stop' in g.screen()[10]
    if paused and not active and mode!=1:assert not any(d[0x219:0x21b])
    if mode==5:assert 'P pause' in g.screen()[10]
    r.saved(g,g.result,g.delta)
    return d


def log(g,action,mode,active,paused,frame=None):
    d=verify(g,mode,active,paused)
    rows=g.screen()
    r.emit('event',action=action,k=g.k,mode=d[0x211],active=d[0x218],paused=d[0x35d],
           manual=d[0x23f],models=r.u32(d,0x228),arms=r.u32(d,0x234),checks=r.u32(d,0x238),
           writes=g.delta,status=rows[3],frame=frame,display=rows[16:21],
           state=d[0x2a0:0x348].hex(),media=m.digest(g.result))


def start(g,t,name,learned,k=0,manual=0):
    body,g.expected=volumes(t,name,learned,k,manual)
    assert body==g.bodies
    g.k=g.start=k
    g.history=b''
    g.arms=g.models=0
    g.config=(t,name,learned)
    select(g,0,r.LOCK if k else r.READY,g.expected)
    log(g,'boot',0,0,0)


def propose(g,paused):
    r.key(g,'w',r.POLICY)
    g.models+=1
    g.arms+=1
    log(g,'proposal',1,0,paused)
    r.key(g,'y',LEARNED)
    log(g,'activate',0,1,paused)


def grant(g,k,manual,active):
    if k==1:intake(g,g.config[1])
    end,g.expected=volumes(*g.config,k,manual)
    r.key(g,'ret' if k==1 else 'spc',r.COMPLETE if g.expected[0]==2 else r.STEP,k)
    d=data(g)
    g.arms+=1
    off=0xc00+96*(k-1)
    frame=d[off:off+96]
    vec,err,ip,cs,flags,sp,ss,val,code,stack,ticks,job,pos,arg,ok,late,arm=unpack_from('<10QHBBIBB2xI',frame)
    assert (vec,err,cs,ss,sp,ok,late,arm)==(32,0,51,59,0x113000,1,0,g.arms)
    assert 0x110000<=ip<0x111000 and flags&0x3000==0 and 0<ticks<=59659
    assert code&~0x60==0x110005 and stack&~0x60==(1<<63)|0x112007
    assert not any(d[off+96:]) and pos==g.expected[6]
    g.k=k
    g.history+=frame
    r.saved(g,end,[2*(k-g.start)]*2+[0,0,0])
    log(g,'grant',6 if g.expected[0]==2 else 5,active,0,[pos,job,arg,val,ticks,arm])


def pause(g,challenge=False):
    r.key(g,'p',PAUSED)
    d=verify(g,0,0,1)
    if challenge:
        for key in BANNED:
            g.key(key)
            sleep(.045)
            assert data(g)==d,key
        r.key(g,'f4+y',ASK)
        sleep(.05)
        verify(g,8,0,1)
        r.key(g,'esc',PAUSED)
        assert data(g)==d
        # Earlier Y together with the request must not even start it.
        g.key('y+f4')
        sleep(.05)
        assert data(g)==d
    log(g,'challenge' if challenge else 'pause',0,0,1)


def resume(g,choice,paused):
    if choice=='renew':
        r.key(g,'r','Revalidate the requested order')
        verify(g,0,0,paused)
        propose(g,paused)
    active=int(choice=='renew')
    manual=choice=='manual'
    r.key(g,'f4' if manual else 'r',ASK if manual else REVIEW)
    log(g,'ask-'+choice,8 if manual else 7,active,paused)
    r.key(g,'y',r.CONFIRM)
    log(g,'resume-'+choice,5,active,0)
    return active


def close(g,how='f10'):
    g.key(how)
    receipt=halt(g,g.result,g.delta,g.arms)
    r.emit('halt',key=how,receipt=receipt)
    return g.bodies


def run(t,case,name,learned,choices):
    r.emit('shift',tag=t,case=case)
    body=volumes(t,name,learned,0)[0]
    n=len(m.CASES[name][1].split())
    k=manual=0
    while k<n:
        with pc(t,body) as g:
            start(g,t,name,learned,k,manual)
            if not k:
                if learned:propose(g,0)
                active=int(learned)
            else:
                choice=choices[k]
                active=resume(g,'renew' if choice in ('cold-renew','pending') else 'manual',0)
                if not active and not manual:manual=k+1
            while k<n:
                k+=1
                grant(g,k,manual,active)
                if k not in choices:continue
                choice=choices[k]
                pause(g,case in ('withdraw','plain-pause','veto','conflict'))
                if choice.startswith('cold-'):break
                if choice=='pending':
                    resume(g,'manual',1)
                    break
                active=resume(g,choice,1)
                if not active and choice=='manual' and not manual:manual=k+1
            body=close(g)
    return body


def handoff(t,base):
    sealed,s=volumes(t,'timing',True,3,2,True)
    def summaries(g):demand(g,s)
    visit(t,base,0,r.COMPLETE,s,'summary',summaries,2)
    def yes(g):
        r.key(g,'r',m.ASK)
        quiet(g,s)
        r.key(g,'y',r.old.LOCAL)
        r.check(g,s)
        r.saved(g,sealed,[0,0,2,2,1])
    closed=visit(t,base,1,r.old.OFFER,s,'review',yes)
    assert closed==sealed
    visit(t,closed,1,r.old.KNOWN,s,'sealed')
    for role in range(3):
        visit(t,base[:4]+closed[4:],role,r.REFUSE,r.ZERO,'rollback-review')
    assert visit(t,closed[:2]+base[2:],1,r.old.OFFER,s,'rollback-all',yes)==closed


def negative(t,case):
    r.emit('negative',case=case,tag=t)
    with pc(t,volumes(t,'timing',True,0)[0]) as g:
        start(g,t,'timing',True)
        propose(g,0)
        grant(g,1,0,1)
        pause(g)
        if case=='stop':close(g);return
        if case=='stop-model':
            r.key(g,'w',r.POLICY)
            g.arms+=1
            g.models+=1
            log(g,'proposal',1,0,1)
            close(g,'y+f10')
            return
        if case=='stop-resume':
            propose(g,1)
            r.key(g,'r',REVIEW)
            log(g,'ask-renew',7,1,1)
            close(g,'y+f10')
            return
        if case=='change-after':resume(g,'manual',1)
        elif case!='change-model':
            r.key(g,'f4',ASK)
            log(g,'ask-manual',8,0,1)
        if case=='stop-manual':close(g,'f10+y');return
        # One changed sector in a disposable backing file, never real media.
        unit={'change-work':1,'change-review':2}.get(case,4)
        path=g.deck.vol[unit] if unit<4 else g.deck.point
        target=list(g.result)
        old=target[unit]
        new=old[:512]+bytes([old[512]^1])+old[513:]
        with path.open('r+b',buffering=0) as f:
            f.seek(512)
            assert f.write(new[512:1024])==512
        target[unit]=new
        r.saved(g,tuple(target),g.delta)
        key={'change-after':'spc','change-model':'w'}.get(case,'y')
        r.key(g,key,r.REFUSE)
        d=r.check(g,r.ZERO)
        assert not any(d[0x3d0:]) and not d[0x218] and r.u32(d,0x234)==2 and d[0x23d]==4
        r.emit('refuse',unit=unit,key=key,media=m.digest(g.result),writes=g.delta)
        close(g)


def main():
    r.emit('start',pin=PIN)
    for args in CASES94:
        t=tag()
        body=run(t,*args)
        if args[0]=='withdraw':handoff(t,body)
    for name in NEGATIVE:negative(tag(),name)
    r.emit('controls')
    stops()
    r.emit('end')


if __name__=='__main__':main()
