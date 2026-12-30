"""Keyboard-only guest trial. Fault fixtures park after one verified write."""
from pathlib import Path
from time import sleep,monotonic
from struct import unpack_from
import secrets,sys
import device92 as r
import record92 as m
from matrix92 import run as matrix
from arrival80_test import encode
from replace79_test import NEW

assert __debug__
C=m.C
PROMPT='Fill missing sectors only?'
WRITES=[0,0,2,2,1]


def quiet(g,state):
    sleep(.05)
    d=r.check(g,state)
    assert not d[0x218] and not r.u32(d,0x234) and not d[0x23d]
    r.saved(g,g.bodies,r.NONE)


def acceptance(g,state):
    r.key(g,'r',m.ASK)
    quiet(g,state)
    r.key(g,'y',r.old.LOCAL)
    r.check(g,state)
    r.saved(g,m.sets(g.deck.tag,step=5)[0],WRITES)


def produce(tag,base,n):
    with r.machine(tag,base,park=n) as g:
        end,state=m.sets(tag,step=n)
        assert 'LOCAL ACCEPTANCE ONLY' in g.screen()[1]
        r.wait(g,r.old.OFFER)
        code=Path('build/review92.bin').read_bytes()
        assert g.read(0x12000,len(code))==code
        r.check(g,state)
        r.key(g,'r',r.old.ASK)
        r.media(g,base,r.NONE)
        g.key('y')
        deadline=monotonic()+6
        while g.read(0x10023e,1)!=bytes([1]):
            assert monotonic()<deadline
            sleep(.01)
        regs=g.call('human-monitor-command',**{'command-line':'info registers'})
        assert 'HLT=1' in regs
        d=r.check(g,state)
        assert d[0x23d]==n and not r.u32(d,0x234)
        g.bodies=r.actual(g)
        assert g.bodies==end
        g.total=[0,0,n//2,(n-1)//2,1]
        r.media(g,end,g.total)
        g.terminal=True
        r.emit('cut',index=n,pin=m.PARK[n-1],writes=g.total,before=m.digest(base),
               after=m.digest(g.bodies),arms=0,halted=True)
        return g.bodies


def refuse(tag,case,volumes,serial=m.SERIAL):
    with r.machine(tag,volumes,serial=serial) as g:
        for i in range(3):
            with r.visit(g,case+'/'+str(i),i,r.REFUSE,r.ZERO,'stop' if i==2 else 'f8'):
                for k in ('w','y','r','y','d','spc'):g.key(k)
                quiet(g,r.ZERO)
                if serial=='read-failure':
                    stats={q['device']:q['stats'] for q in g.call('query-blockstats') if q.get('device')}
                    assert stats['check']['failed_rd_operations']>=i+1
                    r.emit('read-error',role=i,failed=stats['check']['failed_rd_operations'])


def cuts(tag,base):
    sealed,state=m.sets(tag,step=5)
    for n in range(1,6):
        parked=produce(tag,base,n)
        if n==1:
            refuse(tag,'orphan',parked)
            continue
        with r.machine(tag,parked) as g:
            if n<5:
                with r.visit(g,f'hold{n}',1,r.HOLD,state):
                    g.key('r')
                    g.key('y')
                    quiet(g,state)
                with r.visit(g,f'repair{n}',2,r.PART,state):
                    assert f'At boot: {n-1}/4' in g.screen()[11]
                    g.key('y')
                    quiet(g,state)
                    r.key(g,'r',PROMPT)
                    r.key(g,'esc',r.PART)
                    quiet(g,state)
                    r.key(g,'r',PROMPT)
                    quiet(g,state)
                    r.key(g,'y',r.DONE)
                    r.check(g,state)
                    r.saved(g,sealed,[0,0,2-n//2,2-(n-1)//2,0])
            with r.visit(g,f'closed{n}',1,r.old.KNOWN,state,'stop'):
                g.key('r')
                g.key('y')
                quiet(g,state)
            assert r.actual(g)==sealed



def intake(g,name):
    row,raw,_=m.CASES[name]
    text=row+'0'+encode(raw.split())
    r.key(g,'d','Enter header')
    g.type(text)
    g.wait(lambda screen:screen[14]=='Input: '+text)
    r.saved(g,g.bodies,r.NONE)


def work(g,name,start,end):
    for k in range(start+1,end+1):
        r.grant(g,name,m.CASES[name][2],k,start)
        d=g.read(0x100000,4096)
        vec,err,ip,cs,flags,sp,ss,val,code,stack,ticks,job,pos,arg,ok,late,arm=unpack_from(
            '<10QHBBIBB2xI',d,0xc00+(k-1)*96)
        assert (err,cs,ss,sp)==(0,51,59,0x113000)
        assert 0x110000<=ip<0x111000 and flags&0x3000==0
        assert code&~0x60==0x110005 and stack&~0x60==(1<<63)|0x112007
        r.emit('grant',name=name,k=k,start=start,frame=[pos,job,arg,vec,val,ok,late,arm,ticks],
               display=g.screen()[16:21],state=d[0x2a0:0x348].hex(),writes=d[0x23d])


def demand(g,state):
    for j in range(2):
        if j:r.key(g,'f4','Restored. Demand only.')
        r.key(g,'d','Ready. Request A or B.')
        assert r.u32(r.check(g,state),0x234)==j
        rows=r.key(g,'ab'[j],'Checked detail.')
        g.preview+=1
        d=r.check(g,state)
        assert d[0x3d0]==5 and d[0x3e0]==1 and not any(d[0x400:0xd00])
        assert r.u32(d,0x234)==j+1
        vec,err,ip,cs,flags,sp,ss,val,code,stack=unpack_from('<10Q',d,0xd00)
        arg,role,late,ticks,arm=unpack_from('<IBBHI',d,0xd70)
        assert (vec,err,cs,ss,sp,role,late,arm)==(32,0,51,59,0x113000,5,0,j+1)
        assert val==r.u32(d,0x3dc) and 0<ticks<=59659
        r.emit('demand',job=j,answer=rows[22],value=val,count=arg,ticks=ticks,arm=arm)
        r.saved(g,g.bodies,r.NONE)


def shift(tag):
    blank=m.sets(tag,k=0)[0]
    partly,h=m.sets(tag,k=5)
    clean,s=m.sets(tag)
    sealed=m.sets(tag,step=5)[0]
    with r.machine(tag,blank) as g:
        with r.visit(g,'begin',0,r.READY):
            intake(g,C)
            work(g,C,0,5)
            assert not any(g.screen()[16:21])
        with r.visit(g,'locked',0,r.LOCK,h):
            g.key('spc')
            quiet(g,h)
            r.key(g,'r','Resume this checked')
            r.key(g,'esc',r.LOCK)
            quiet(g,h)
            r.key(g,'r','Resume this checked')
            r.key(g,'y',r.CONFIRM)
            quiet(g,h)
            work(g,C,5,8)
        assert r.actual(g)==clean
        with r.visit(g,'demand',0,r.COMPLETE,s):demand(g,s)
        with r.visit(g,'abandon',1,r.old.OFFER,s):
            r.key(g,'r',m.ASK)
            quiet(g,s)
        with r.visit(g,'confirm',1,r.old.OFFER,s):
            g.key('y')
            quiet(g,s)
            r.key(g,'r',m.ASK)
            r.key(g,'esc',r.old.OFFER)
            quiet(g,s)
            acceptance(g,s)
        assert r.actual(g)==sealed
        for i,status in enumerate((r.old.KNOWN,r.old.KNOWN,r.SEALED)):
            with r.visit(g,'known'+str(i),i,status,s,'stop' if i==2 else 'f8'):
                g.key('r')
                g.key('y')
                quiet(g,s)
        captured=r.actual(g)
    # Capture pre-acceptance progress in a second uninterrupted shift.
    with r.machine(tag,blank) as g:
        with r.visit(g,'unbroken',0,r.READY):
            intake(g,C)
            work(g,C,0,8)
        base=r.actual(g)
        assert base==clean
        with r.visit(g,'once',1,r.old.OFFER,s,'stop'):acceptance(g,s)
        assert r.actual(g)==captured
    assert captured[:2]+blank[2:4]+captured[4:]==base[:4]+captured[4:]
    assert captured[:2]+blank[2:]==base
    return base,captured


def policy(tag,name):
    a=m.sets(tag,name,k=0)[0]
    c,s=m.sets(tag,name)
    with r.machine(tag,a) as g:
        with r.visit(g,name,0,r.READY):
            r.key(g,'w',r.POLICY)
            assert g.read(0x100800,1024)==NEW
            r.key(g,'y','Learned policy active.')
            assert g.read(0x100400,1024)==NEW
            intake(g,name)
            work(g,name,0,2)
            assert g.frames==([1,0] if name=='allow' else [0,1])
        with r.visit(g,name+'-reopen',0,r.COMPLETE,s):
            quiet(g,s)
        with r.visit(g,name+'-review',1,r.old.OFFER,s,'stop'):
            g.key('y')
            quiet(g,s)
        assert r.actual(g)==c


def exchange(tag,case,role,body,state,point):
    with r.machine(tag,body) as g:
        status=(r.READY,r.old.OFFER,r.PART)[role]
        with r.visit(g,case,role,status,state,'stop'):
            if role:r.key(g,'r',m.ASK if role==1 else PROMPT)
            else:intake(g,C)
            quiet(g,state)
            # Fault injector: substitute the checkpoint sector in the temporary
            # file only. The guest must independently read it before writing.
            assert point[512:1024]!=body[4][512:1024]
            with g.deck.point.open('r+b',buffering=0) as f:
                f.seek(512)
                assert f.write(point[512:1024])==512
            changed=body[:4]+(point,)
            r.media(g,changed,r.NONE)
            r.key(g,'y' if role else 'ret',r.REFUSE)
            r.check(g,r.ZERO)
            r.saved(g,changed,r.NONE)


def main():
    tags=[secrets.token_hex(4).upper() for _ in range(3)]
    assert len(set(tags))==3
    tag=tags[0]
    r.emit('start',pin=m.PIN,tags=tags)
    r.emit('matrix',results=matrix(tag))
    base,captured=shift(tag)
    cuts(tag,base)
    for label,volumes,serial in m.invalid(tag):
        if label=='lost-review':
            assert volumes==captured[:2]+base[2:4]+captured[4:]
        refuse(tag,label,volumes,serial)
    for args in m.changes(tag):exchange(tag,*args)
    # Negative control only: a coordinated rewind removes the reservation too.
    with r.machine(tag,captured[:2]+base[2:]) as g:
        state=m.sets(tag)[1]
        with r.visit(g,'rewind-all',1,r.old.OFFER,state,'stop'):acceptance(g,state)
        assert r.actual(g)==captured
    for t,name in zip(tags[1:],('allow','veto'),strict=True):policy(t,name)
    r.emit('passed',visits=r.N)


if __name__=='__main__':main()
