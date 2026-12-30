"""The direct recovery path has no compiler records: verify absence, not shadow copies."""
from contextlib import contextmanager
from hashlib import sha256
from pathlib import Path
from struct import unpack
from time import monotonic,monotonic_ns,sleep
import sys,json
import archive75_test as a
from archive75_test import c,p,q,h,Model,EMPTY,BLANK,GOOD,VOLUMES,EVENTS

assert __debug__
IMAGE=Path('build/direct75.img').read_bytes()
DIGEST=sha256(IMAGE).hexdigest()
assert a.DIGEST=='a80a2bd9f04d6da49b63f6648c7fbf99ccaf5472f78364bd39ed5296b50512dd'
assert not any(IMAGE[0x2400:0x4800]) and IMAGE[0x4800:]==a.IMAGE[0x4800:]
SEALED=a.archive(GOOD)
N=0


def isolated(g):
    pt=unpack('<2048Q',g.read(0x1000,16384))
    assert not any(x&4 for x in pt)
    assert not any(pt[1536+i] for i in (12,272,274,276))
    for i in (16,17,18):
        assert pt[1536+i]&~0x60==(4096*i)|1
    for i in range(277,283):
        assert pt[1536+i]&~0x60==(1<<63)+4096*i+3
    assert not any(g.read(0x100100,128)) and not any(g.read(0x100df0,112))
    assert not any(g.read(0x115000,4096*6))
    assert not any(p.observe(g))


@contextmanager
def boot(snap,volumes,image=IMAGE,ids=c.IDS,serial=a.ID):
    global N
    d=q.Drives()
    d.bodies,d.ids,d.clock,d.body,d.serial=volumes,ids,False,snap,serial
    with p.desk.boot(image,scratch_disk=d) as g:
        g.book,g.vol=d.p,d.vol
        limit=monotonic()+60
        while g.read(0x7c00,32)!=image[:32]:
            assert monotonic()<limit
            sleep(.025)
        p.wait(g,1,'RECOVERY')
        isolated(g)
        a.check(g,snap,volumes)
        yield g
        isolated(g)
        a.check(g,*g.expected)
    N+=1


def halt(g,msg):
    limit=monotonic()+12
    while 'HLT=1' not in g.call('human-monitor-command',**{'command-line':'info registers'}):
        assert monotonic()<limit,g.screen()
        sleep(.025)
    r=g.screen()
    assert r[2].startswith('STOPPED') and r[5]==msg,r
    assert not any(g.read(0x100240,32))


def stop(snap,vols,k,reason,**options):
    with boot(snap,vols,**options) as g:
        g.key(k)
        halt(g,reason)


def transfer(g,m,backup,present=0):
    a.review(g,backup,m,present)
    start=monotonic_ns()
    g.key('y')
    halt(g,a.SAVED if backup else a.RESTORED)
    elapsed=monotonic_ns()-start
    writes=(2-present,0,0) if backup else (0,*q.count(4*m.state[4]-present))
    a.check(g,a.archive(m),c.pair(m),writes)
    return elapsed


def repeat():
    elapsed=[]
    for i in range(32):
        start=monotonic_ns()
        stop(SEALED,VOLUMES,'f7',a.MATCH)
        elapsed.append(monotonic_ns()-start)
    print(json.dumps(dict(kind='repeat',boot_compare_ns=elapsed)))


def roundtrip():
    for events in (EVENTS[:1],EVENTS,[('a',i,i%4) for i in range(24)]):
        m=Model(events)
        with boot(EMPTY,c.pair(m)) as g:
            create=transfer(g,m,True)
            saved=g.book.read_bytes()
        with boot(saved,BLANK) as g:
            restore=transfer(g,m,False)
            result=tuple(x.read_bytes() for x in g.vol)
        stop(saved,result,'f7',a.MATCH)
        with c.boot(result) as g:
            c.choose(g,m)
            assert c.submit(g,m,events[-1])[0]=='replay' and g.writes==(0,0)
            if len(events)==4:
                assert c.submit(g,m,('a',11,0))[0]=='recover'
                assert g.bodies==c.pair(Model(EVENTS+[('a',11,0)]))
        print(json.dumps(dict(kind='size',events=len(events),backup_ns=create,restore_ns=restore,
                              volumes=[sha256(z).hexdigest() for z in result])))


def cuts():
    for n in range(1,17):
        image=IMAGE[:0x4800]+a.fault(n)[0x4800:]
        if n<=2:
            with boot(EMPTY,VOLUMES,image) as g:
                a.review(g,True,GOOD)
                g.key('y')
                halt(g,a.UNRESOLVED)
                a.check(g,a.archive(GOOD,n),VOLUMES,(n,0,0))
                snap=g.book.read_bytes()
            if n==1:
                stop(snap,BLANK,'f6',a.BAD)
                with boot(snap,VOLUMES) as g:
                    transfer(g,GOOD,True,1)
            else:
                stop(snap,VOLUMES,'f5',a.DONE)
        with boot(SEALED,BLANK,image) as g:
            a.review(g,False,GOOD)
            g.key('y')
            halt(g,a.UNRESOLVED)
            a.check(g,SEALED,a.suffix(GOOD,n),(0,n//2,(n+1)//2))
            actual=tuple(x.read_bytes() for x in g.vol)
        if n<16:
            c.reject(actual)
            with boot(SEALED,actual) as g:
                transfer(g,GOOD,False,n)
                assert tuple(x.read_bytes() for x in g.vol)==VOLUMES
        else:
            stop(SEALED,actual,'f6',a.DONE)
        print(json.dumps(dict(kind='cut',n=n,remaining=16-n,disks=[sha256(z).hexdigest() for z in actual])))


def media():
    older=Model(c.PREFIX)
    other=Model([('b',1,2),*EVENTS[1:]])
    different=c.pair(other)
    stop(SEALED,c.pair(older),'f7',a.MISMATCH)
    stop(SEALED,different,'f7',a.MISMATCH)
    for k,reason,source,vols in [
        ('f5',a.SOURCE,EMPTY,BLANK),('f5',a.TARGET,a.archive(other),VOLUMES),
        ('f6',a.BAD,h.SOURCE,BLANK),('f5',a.TARGET,h.SOURCE,VOLUMES),
        ('f6',a.TARGET,SEALED,c.pair(older)),('f6',a.TARGET,SEALED,different),
        ('f6',a.TARGET,SEALED,a.suffix(other,1)),('f6',a.TARGET,SEALED,c.pair(GOOD,1)),
        ('f6',a.BAD,EMPTY,BLANK),('f5',a.TARGET,a.archive(other,1),VOLUMES)]:
        stop(source,vols,k,reason)
    for d in (0,1):
        mixed=list(VOLUMES)
        mixed[d]=different[d]
        stop(EMPTY,tuple(mixed),'f5',a.SOURCE)
        stop(SEALED,tuple(mixed),'f6',a.TARGET)
        ids=list(c.IDS)
        ids[d]=ids[1-d]
        stop(SEALED,BLANK,'f6',a.TARGET,ids=ids)
    stop(SEALED,BLANK,'f6',a.BAD,serial=p.e.SERIAL)
    stop(EMPTY,VOLUMES,'f5',a.TARGET,serial=p.e.SERIAL)
    for k in range(1,4):
        stop(EMPTY,c.pair(GOOD,12+k),'f5',a.SOURCE)
    for off in (0,510,512,520,526,1023,1024,1535):
        data=bytearray(SEALED)
        data[off]^=1
        stop(bytes(data),BLANK,'f6',a.BAD)
    for i,v in ((8,0),(8,25),(9,3),(10,91),(11,6),(12,9),(22,12),(511,0)):
        data=h.replace(SEALED[512:1024],i,bytes([v]))
        body=h.replace(SEALED,512,data+h.flip(data))
        assert body!=SEALED
        stop(body,BLANK,'f6',a.BAD if i in (8,511) else 'Invalid archive history.')
    for backup in (True,False):
        for key in ('esc','f10','n',None):
            with boot(EMPTY if backup else SEALED,VOLUMES if backup else BLANK) as g:
                a.review(g,backup,GOOD)
                if key:
                    g.key(key)
                    halt(g,'Cancelled.')
        stop(EMPTY if backup else SEALED,VOLUMES if backup else BLANK,'y','Cancelled.')
        for pos in range(3):
            source=EMPTY if backup else SEALED
            targets=list(VOLUMES if backup else BLANK)
            with boot(source,tuple(targets)) as g:
                a.review(g,backup,GOOD)
                if pos==0:
                    changed=source=a.archive(other)
                else:
                    changed=targets[pos-1]=different[pos-1]
                with [g.book,*g.vol][pos].open('r+b',buffering=0) as f:
                    assert f.write(changed)==len(changed)
                g.key('y')
                halt(g,a.UNRESOLVED)
                a.check(g,source,tuple(targets))
    with boot(a.archive(older),BLANK) as g:
        transfer(g,older,False)
        restored=tuple(x.read_bytes() for x in g.vol)
    stop(a.archive(older),restored,'f7',a.MATCH)
    with c.boot(restored) as g:
        c.choose(g,older)
        assert c.submit(g,older,c.ITEM)[0]=='escalate'
        assert g.bodies==VOLUMES
    print('matching old archive still allowed a second escalation')


GROUPS={'repeat':repeat,'roundtrip':roundtrip,'cuts':cuts,'media':media}
if __name__=='__main__':
    for name in sys.argv[1:] or GROUPS:
        before,operational=N,q.N
        GROUPS[name]()
        print(json.dumps(dict(kind='passed',group=name,recovery=N-before,normal=q.N-operational,image=DIGEST)))
