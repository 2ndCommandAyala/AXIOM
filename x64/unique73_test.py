"""Admission checks on two disposable journals; preserve Seed 72's test unmodified."""
from contextlib import closing
from pathlib import Path
from tempfile import TemporaryDirectory
from hashlib import sha256
from time import monotonic_ns as now
import subprocess,sys
import fresh72_test as q
from fresh72_test import h,p,Model
import rehearsal as old
from rehearsal import t

assert __debug__
IMAGE=Path('build/unique73.img').read_bytes()
DIGEST=sha256(IMAGE).hexdigest()
IDS=('AXIOM73-BASE-0000001','AXIOM73-KEEP-0000001')


def boot(disks,image=IMAGE):
    return q.boot(disks,ids=IDS,image=image)


def pair(m,steps=None):
    out=[]
    for j,tag in enumerate([b'AX73EVNT',b'AX73KEEP']):
        raw=(IDS[j]+' DISPOSABLE QEMU ONLY 73').encode().ljust(512,b'\0')
        for start in range(0,len(m.log),1024):
            sector=tag+m.log[start+8:start+511]+b'\x73'
            raw+=sector+h.flip(sector)
        if steps is not None:
            raw=raw[:512*(1+q.count(steps)[j])]
        out.append(raw.ljust(1<<20,b'\0'))
    return tuple(out)


def submit(g,m,event,selected=False):
    j,k,s=event
    t0=now()
    h.enter(g,event,selected)
    _,rows=p.wait(g,6,'CHECKED' if selected else 'ORIGINAL')
    delay=now()-t0
    action='refuse' if rows[4].startswith('Conflict.') else rows[12].split()[1].lower()
    state=p.observe(g)[:10]
    conflict=any(a==j and b==k and c!=s for a,b,c in m.q.history)
    before=g.writes
    old_count=m.state[4]
    if conflict:
        assert action=='refuse' and 'No write or notice' in rows[4]
    elif k<m.state[0 if j=='a' else 2]:
        assert action=='replay' and rows[4]=='Replay. No write or notice.'
        level=m.state[1 if j=='a' else 3]
        assert state[8:]==(1,16+4*level+s)
    else:
        m.add(event)
        assert action==t.ACTIONS[m.state[6]] and state[8:]==m.state[6:]
        assert ('Local notice proposed' in rows[4])==(action in t.NOTICE)
    assert state[:8]==((1,32) if selected else (0,0))+m.state[:6]
    assert rows[12].split()[-4:]==['Events:',str(m.state[4]),'Proposals:',str(m.state[5])]
    delta=m.state[4]-old_count
    q.check(g,pair(m),tuple(n+2*delta for n in before))
    return action,delay


def fault(phase):
    with TemporaryDirectory() as temp:
        r=Path(temp)
        flags=next(z.split('=',1)[1].split() for z in Path('Makefile').read_text().splitlines()
                   if z.startswith('RECEIPT_CFLAGS '))
        subprocess.run(['cc',*flags,'-fno-pie','-fno-asynchronous-unwind-tables',
                        '-fcf-protection=none','-mgeneral-regs-only','-mno-red-zone',
                        '-DEDIT67','-DCOMPILE68','-DPOLICY70','-DHISTORY71','-DFRESH72',
                        '-DUNIQUE73','-DTEST72_CUT='+str(phase),'-c','x64/note66.c','-o',r/'x.o'],check=True)
        subprocess.run(['ld','-T','x64/history71.ld','-o',r/'x.elf',r/'x.o'],check=True)
        subprocess.run(['objcopy','-O','binary','-j','.text',r/'x.elf',r/'x.bin'],check=True)
        b=(r/'x.bin').read_bytes()
        assert len(b)<=12288 and b!=Path('build/unique73.bin').read_bytes()
        return IMAGE[:0x4800]+b[:8192]+IMAGE[0x6800:0x6c00]+b[8192:].ljust(4096,b'\0')+IMAGE[0x7c00:]


def controls():
    m=Model()
    all_ids=[(j,i,(i+int(j=='b'))%4) for i in range(10) for j in 'ab']
    with boot(pair(m)) as g:
        q.choose(g,m,True)
        for item in all_ids:
            submit(g,m,item,True)
        assert m.state[4]==20 and g.writes==(40,40)
        volumes=tuple(f.read_bytes() for f in g.vol)
    with boot(volumes) as g:
        q.choose(g,m)
        for j,k,s in reversed(all_ids):
            for candidate in range(4):
                r,_=submit(g,m,(j,k,candidate))
                assert r==('replay' if s==candidate else 'refuse')
        assert g.writes==(0,0)
        print('20 stored IDs, 20 replays, 60 conflicts, zero writes on recheck')
    saved=[('a',3,1),('b',3,0)]
    m=Model(saved)
    with boot(pair(m)) as g:
        q.choose(g,m,True)
        assert submit(g,m,('a',1,0),True)[0]=='replay'
        assert submit(g,m,('a',1,2),True)[0]=='replay'
        assert submit(g,m,('a',3,2),True)[0]=='refuse'
        assert g.writes==(0,0)
        print('ignored unseen stale IDs; refused recorded conflict on checked rule')
    for event in [('a',3,1),('a',3,0),('b',0,0)]:
        with boot(pair(Model(saved+[event]))) as g:
            g.key('f8')
            p.halt(g,q.REFUSE)
    with boot(q.pair(m)) as g:
        g.key('f8')
        p.halt(g,q.REFUSE)
    fresh=('a',4,2)
    target=Model(saved+[fresh])
    for phase in range(1,5):
        with boot(pair(m),fault(phase)) as g:
            q.choose(g,m)
            h.enter(g,fresh)
            p.halt(g,h.UNRESOLVED)
            q.check(g,pair(target,8+phase),q.count(phase))
            actual=tuple(f.read_bytes() for f in g.vol)
        with boot(actual) as g:
            q.choose(g,m if phase<4 else target)
            if phase<4:
                for k in ('a','4','v'):
                    g.key(k)
                q.review(g,fresh,phase)
                g.key('y')
                h.verify(g,target)
            q.check(g,pair(target),tuple(2-k for k in q.count(phase)))
            assert submit(g,target,fresh)[0]=='replay'
            assert submit(g,target,('a',4,0))[0]=='refuse'
        print('cut',phase,'recovered')
    with boot((pair(m)[0],pair(target)[1])) as g:
        g.key('f8')
        p.halt(g,q.REFUSE)
    with boot(pair(m)) as g:
        q.choose(g,m)
        assert submit(g,m,fresh)[0]=='escalate'
    print('single rollback refused; joint rollback still admits the same escalation')


if __name__=='__main__':
    controls()
    print('passed',q.N,DIGEST)
