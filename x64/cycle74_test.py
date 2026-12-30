"""Explicit cycle/run input on two disposable QEMU disks. No host services."""
from pathlib import Path
from hashlib import sha256
from tempfile import TemporaryDirectory
from time import monotonic_ns as now, sleep
import subprocess,sys
import unique73_test as u
from unique73_test import q,p,h,Model,t,old

assert __debug__
IMAGE=Path('build/cycle74.img').read_bytes()
DIGEST=sha256(IMAGE).hexdigest()
IDS=('AXIOM74-BASE-0000001','AXIOM74-KEEP-0000001')


def pair(m,steps=None):
    out=[]
    for j,tag in enumerate([b'AX74EVNT',b'AX74KEEP']):
        raw=(IDS[j]+' DISPOSABLE QEMU ONLY 74').encode().ljust(512,b'\0')
        for off in range(0,len(m.log),1024):
            sector=tag+m.log[off+8:off+511]+b'\x74'
            raw+=sector+h.flip(sector)
        if steps is not None:
            raw=raw[:512*(1+q.count(steps)[j])]
        out.append(raw.ljust(1<<20,b'\0'))
    return tuple(out)


def boot(disks,image=IMAGE):
    return q.boot(disks,ids=IDS,image=image)


def label(j,k):
    return ['Job',j.upper(),'Cycle/run:',f'{k//10}/{k%10}' if k>=0 else '-']


def verify(g,m,active=False,tail=None):
    _,r=p.wait(g,6,'CHECKED' if active else 'ORIGINAL')
    want=((1,32) if active else (0,0))+m.state[:6]+(m.state[6:] if tail is None else tail)
    assert p.observe(g)[:10]==want,(want,p.observe(g),r)
    for j,name in enumerate('ab'):
        high,level=m.state[2*j:2*j+2]
        assert r[7+2*j].split()==label(name,high-1)+[p.LEVELS[level]],r
    assert r[12].split()[-4:]==['Events:',str(m.state[4]),'Proposals:',str(m.state[5])]
    if want[-2]<7:
        assert r[12].split()[1].lower()==t.ACTIONS[want[-2]]
    return r


def choose(g,m,active=False):
    if active:
        p.match(g)
        g.key('f5')
        p.wait(g,10,'SELECT')
        g.key('y')
    else:
        g.key('f8')
    r=verify(g,m,active)
    if m.log:
        assert 'Restored history. No new proposal.'==r[4]
    q.check(g,g.bodies)
    return r


def enter(g,item,active=False):
    j,k,s=item
    assert 0<=k<=99
    for key,state in zip([j,str(k//10),str(k%10)],(7,12,8)):
        g.key(key)
        _,rows=p.wait(g,state,'CHECKED' if active else 'ORIGINAL')
    assert rows[18].split()==['Entry:',j.upper(),label(j,k)[-1]],rows
    g.key('vfcd'[s])


def review(g,m,item,phase=0):
    j,k,s=item
    if phase:
        g.key('f7')
    _,r=p.wait(g,11 if phase else 13,'PENDING' if phase else 'NEW CYCLE')
    off=2*(j=='b')
    assert r[6].split()==label(j,k)
    assert r[8].startswith(p.SIGNALS[s].upper()) and r[10].split()[-1]==str(phase)
    assert r[13].split()==label(j,m.state[off]-1)+[p.LEVELS[m.state[off+1]]]
    assert p.observe(g)[2:8]==m.state[:6]
    q.check(g,g.bodies,g.writes)


def submit(g,m,item,active=False):
    j,k,s=item
    off=2*(j=='b')
    high=m.state[off]-1
    conflict=any(a==j and b==k and c!=s for a,b,c in m.q.history)
    advance=k>high and k//10>max(high,0)//10
    before=g.writes
    initial=p.observe(g)[8:10]
    start=now()
    enter(g,item,active)
    if advance:
        assert high%10==9 and k==high+1 and high!=-1
        review(g,m,item)
        g.key('y')
    _,rows=p.wait(g,6,'CHECKED' if active else 'ORIGINAL')
    elapsed=now()-start
    action='refuse' if rows[4].startswith('Conflict.') else rows[12].split()[1].lower()
    if conflict:
        assert action=='refuse' and 'No write or notice.' in rows[4]
        verify(g,m,active,initial)
    elif k<=high:
        assert action=='replay' and rows[4]=='Replay. No write or notice.'
        verify(g,m,active,(1,16+4*m.state[off+1]+s))
    else:
        m.add(item)
        assert action==t.ACTIONS[m.state[6]] and action!='replay'
        assert rows[4]==('Local notice proposed. Not sent.' if action in t.NOTICE else 'No new proposal.')
        verify(g,m,active)
    q.check(g,pair(m),tuple(x+2*(k>high) for x in before))
    return action,elapsed,advance


def boundary():
    for checked in (False,True):
        n=0
        for prev in range(4):
            for signal in range(4):
                m=Model([('a',9,prev),('b',9,prev)])
                with boot(pair(m)) as g:
                    choose(g,m,checked)
                    for j in 'ab':
                        _,_,advance=submit(g,m,(j,10,signal),checked)
                        assert advance
                        assert m.state[1+2*(j=='b')]==(signal if signal<3 else prev)
                        n+=1
                    assert g.writes==(4,4)
            print('prior',prev,'checked',checked,'passed',n)
        assert n==32


def gates():
    m=Model([('a',0,1),('a',9,1),('b',8,2)])
    item=('a',10,2)
    with boot(pair(m)) as g:
        choose(g,m,True)
        # Neither the next cycle for a job still at 8 nor a skipped cycle is legal.
        for e in (('a',11,0),('a',20,2),('b',10,0),('b',99,0)):
            enter(g,e,True)
            assert verify(g,m,True)[4].startswith('Cycle refused.')
            q.check(g,pair(m))
        for key,state in [('a',7),('1',12),('v',6)]:
            g.key(key)
            p.wait(g,state,'CHECKED')
        assert verify(g,m,True)[4].startswith('Invalid entry.')
        for key in ('esc','n','f4'):
            enter(g,item,True)
            review(g,m,item)
            g.key(key)
            r=verify(g,m,key!='f4')
            assert r[4].startswith('Rolled back.' if key=='f4' else 'Cycle cancelled.')
            q.check(g,pair(m))
        enter(g,item)
        review(g,m,item)
        p.stop(g)
    with boot(pair(m)) as g:
        choose(g,m,True)
        enter(g,item,True)
        review(g,m,item)
        sleep(.15)
        g.capture('cycle74-review')
        disks=tuple(v.read_bytes() for v in g.vol)
    with boot(disks) as g:
        choose(g,m)
        g.key('y')
        assert verify(g,m)[4].startswith('Invalid entry.')
        q.check(g,pair(m))
        assert submit(g,m,item)[0]=='escalate'
        assert submit(g,m,('a',0,1))[0]=='replay'
        assert submit(g,m,('a',0,0))[0]=='refuse'
        assert submit(g,m,('a',7,0))[0]=='replay'
        assert submit(g,m,('b',9,3))[0]=='hold'
        assert submit(g,m,('b',10,3))[0]=='hold'
        assert m.state[:4]==(11,2,11,2)
        sleep(.15)
        g.capture('cycle74-hold')
    print('invalid digits, gaps, Esc, non-Y, F4, F10, abandoned prompt, old reports and hold passed')


def limit():
    m=Model()
    with boot(pair(m)) as g:
        choose(g,m)
        enter(g,('a',10,0))
        assert verify(g,m)[4].startswith('Cycle refused.')
        for n in (0,9,*[v for c in range(1,10) for v in (c*10,c*10+9)]):
            submit(g,m,('a',n,1))
        assert m.state[:2]==(100,1) and m.state[4]==20
        assert submit(g,m,('a',0,0))[0]=='refuse'
        assert submit(g,m,('a',1,0))[0]=='replay'
        for i in range(4):
            submit(g,m,('b',i,2))
        assert m.state[4]==24
        disks=tuple(v.read_bytes() for v in g.vol)
    with boot(disks) as g:
        assert 'History full' in choose(g,m,True)[15]
        enter(g,('b',4,0),True)
        assert verify(g,m,True)[4]=='History full. Not saved.'
        for j,k,s in reversed(m.q.history):
            for x in range(4):
                assert submit(g,m,(j,k,x),True)[0]==('replay' if x==s else 'refuse')
        assert g.writes==(0,0)
    print('through 99; full journal refused entry 25, 24 exact and 72 conflicting repeats, zero writes')


def fault(kind,phase):
    with TemporaryDirectory() as tmp:
        r=Path(tmp)
        flags=next(z.split('=',1)[1].split() for z in Path('Makefile').read_text().splitlines()
                   if z.startswith('RECEIPT_CFLAGS '))
        subprocess.run(['cc',*flags,'-fno-pie','-fno-asynchronous-unwind-tables',
                        '-fcf-protection=none','-mgeneral-regs-only','-mno-red-zone',
                        '-DEDIT67','-DCOMPILE68','-DPOLICY70','-DHISTORY71','-DFRESH72',
                        '-DUNIQUE73','-DCYCLE74',f'-DTEST72_{kind}={phase}',
                        '-c','x64/note66.c','-o',r/'x.o'],check=True)
        subprocess.run(['ld','-T','x64/history71.ld','-o',r/'x.elf',r/'x.o'],check=True)
        subprocess.run(['objcopy','-O','binary','-j','.text',r/'x.elf',r/'x.bin'],check=True)
        b=(r/'x.bin').read_bytes()
        assert 8192<len(b)<=12288 and b!=Path('build/cycle74.bin').read_bytes()
        return IMAGE[:0x4800]+b[:8192]+IMAGE[0x6800:0x6c00]+b[8192:].ljust(4096,b'\0')+IMAGE[0x7c00:]


PREFIX=[('b',0,2),('a',9,1),('b',9,3)]
ITEM=('a',10,2)


def cuts():
    m=Model(PREFIX)
    target=Model(PREFIX+[ITEM])
    for kind in ('CUT','VERIFY'):
        for phase in range(1,5):
            with boot(pair(m),fault(kind,phase)) as g:
                choose(g,m,True)
                enter(g,ITEM,True)
                review(g,m,ITEM)
                g.key('y')
                p.halt(g,h.UNRESOLVED)
                assert p.observe(g)[2:10]==m.state
                q.check(g,pair(target,12+phase),q.count(phase))
                actual=tuple(f.read_bytes() for f in g.vol)
            with boot(actual) as g:
                choose(g,m if phase<4 else target)
                if phase<4:
                    for k in ('a','1','0','v','y'):
                        g.key(k)
                    review(g,m,ITEM,phase)
                    g.key('esc')
                    assert 'Incomplete event' in verify(g,m)[15]
                    q.check(g,actual)
                    review(g,m,ITEM,phase)
                    g.key('y')
                    verify(g,target)
                q.check(g,pair(target),tuple(2-k for k in q.count(phase)))
                assert submit(g,target,ITEM)[0]=='replay'
                assert submit(g,target,('a',10,0))[0]=='refuse'
            print(kind,phase,'recovered; remaining writes',4-phase)


def reject(bodies):
    with boot(bodies) as g:
        g.key('f8')
        p.halt(g,q.REFUSE)


def recovery():
    m=Model(PREFIX)
    target=Model(PREFIX+[ITEM])
    for items in [[ITEM],[('a',8,1),ITEM],PREFIX+[('a',20,0)],PREFIX+[('a',11,0)],
                  PREFIX+[('a',9,1)],PREFIX+[('b',8,1)],PREFIX+[('a',100,1)]]:
        bad=Model(items)
        for phase in range(1,5):
            reject(pair(bad,(len(items)-1)*4+phase))
    reject(u.pair(m))
    print('28 impossible histories and previous format refused')
    current=pair(target)
    prior=pair(m)
    reject((current[0],prior[1]))
    reject((prior[0],current[1]))
    for phase in range(4):
        alt=pair(Model([('b',1,2),*PREFIX[1:],ITEM]),12+phase)
        for affected in [(0,),(1,),(0,1)]:
            with boot(pair(target,12+phase)) as g:
                choose(g,m)
                if not phase:
                    enter(g,ITEM)
                review(g,m,ITEM,phase)
                for d in affected:
                    assert g.bodies[d]!=alt[d]
                    q.swapped(g,d,alt[d])
                g.key('y')
                p.halt(g,h.UNRESOLVED)
                assert p.observe(g)[2:10]==m.state
    print('2 single restores, 12 live substitutions stopped')
    for _ in range(2):
        with boot(prior) as g:
            fork=Model(PREFIX)
            choose(g,fork)
            assert submit(g,fork,ITEM)[0]=='escalate' and g.bodies==current
    print('joint rollback + fresh confirmation still duplicates escalation')


GROUPS={'gates':gates,'boundary':boundary,'limit':limit,'cuts':cuts,'recovery':recovery}
if __name__=='__main__':
    for name in sys.argv[1:] or GROUPS:
        start=q.N
        GROUPS[name]()
        print('passed',name,q.N-start,DIGEST)
