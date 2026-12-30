"""Recovery media on disposable regular files. No network, serial, or live data."""
from contextlib import contextmanager
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
from time import monotonic,sleep,monotonic_ns
import json,subprocess,sys
import cycle74_test as c
from cycle74_test import p,q,h,Model

assert __debug__
assert c.DIGEST=='10d7f61b922eb72d3ff4ce89f6ad029d385f1cb3e333031f12314f2f97fd2840'
IMAGE=Path('build/archive75.img').read_bytes()
DIGEST=sha256(IMAGE).hexdigest()
ID='AXIOM75-SAFE-0000001'
EMPTY=(ID+' DISPOSABLE QEMU ONLY 75').encode().ljust(1<<20,b'\0')
BLANK=c.pair(Model())
EVENTS=c.PREFIX+[c.ITEM]
GOOD=Model(EVENTS)
VOLUMES=c.pair(GOOD)
SAVED='Backup verified. Detach the archive.'
RESTORED='Restore verified. Reboot and compare.'
MATCH='Match. Freshness not established.'
MISMATCH='Mismatch. Preserve all media.'
BAD='Archive refused.'
TARGET='Target refused. Preserve all media.'
SOURCE='Need a complete nonempty source pair.'
DONE='Already complete. No writes.'
UNRESOLVED='Unresolved. Reboot recovery and compare.'
N=0


def archive(m,steps=2):
    assert 0<len(m.q.history)<=24
    sec=b'AX75SAFE'+m.log[-1016:-513]+b'\x75'
    assert len(sec)==512
    return (EMPTY[:512]+(sec+h.flip(sec))[:512*steps]).ljust(1<<20,b'\0')


def suffix(m,done):
    n=4*m.state[4]
    assert 0<=done<=n
    return tuple(x[:512]+bytes(512*k)+x[512*(1+k):] for x,k in zip(c.pair(m),q.count(n-done)))


def check(g,snapshot,volumes,writes=(0,0,0)):
    stats={item['device']:item['stats'] for item in g.call('query-blockstats') if item.get('device')}
    for i,(key,body,path) in enumerate(zip(('book','vol0','vol1'),(snapshot,*volumes),(g.book,*g.vol))):
        assert path.is_file() and not path.is_symlink() and path.read_bytes()==body,(key,writes)
        assert (stats[key]['wr_operations'],stats[key]['wr_bytes'])==(writes[i],512*writes[i]),(key,writes,stats[key])
    assert not any(p.observe(g))
    g.expected=(snapshot,volumes,writes)


@contextmanager
def boot(snapshot,volumes,image=IMAGE,ids=c.IDS,serial=ID):
    global N
    d=q.Drives()
    d.bodies,d.ids,d.clock,d.body,d.serial=volumes,ids,False,snapshot,serial
    with p.desk.boot(image,scratch_disk=d) as g:
        g.book,g.vol,g.stale=d.p,d.vol,False
        end=monotonic()+60
        while g.read(0x7c00,32)!=image[:32]:
            assert monotonic()<end
            sleep(.04)
        p.wait(g,1,'RECOVERY')
        p.inspect(g)
        check(g,snapshot,volumes)
        yield g
        check(g,*g.expected)
    N+=1


def review(g,backup,m,present=0):
    g.key('f5' if backup else 'f6')
    _,r=p.wait(g,2,'BACKUP' if backup else 'RESTORE')
    assert r[5].split()==['Events:',str(m.state[4]),'Sectors','already','present:',str(present)],r
    for j,name in enumerate('ab'):
        high,level=m.state[2*j:2*j+2]
        assert r[7+2*j].split()==c.label(name,high-1)+[p.LEVELS[level]],r
    check(g,*g.expected)


def success(g,m,backup,present=0,capture=False):
    review(g,backup,m,present)
    if capture:
        sleep(.16)
        g.capture('archive75-restore')
    start=monotonic_ns()
    g.key('y')
    p.halt(g,SAVED if backup else RESTORED)
    elapsed=monotonic_ns()-start
    writes=(2-present,0,0) if backup else (0,*q.count(4*m.state[4]-present))
    check(g,archive(m),c.pair(m),writes)
    return elapsed


def compare(snapshot,volumes,reason=MATCH):
    with boot(snapshot,volumes) as g:
        g.key('f7')
        p.halt(g,reason)


def end_to_end():
    m=Model()
    following=('a',11,0)
    with c.boot(BLANK) as g:
        c.choose(g,m,True)
        for item in EVENTS:
            c.submit(g,m,item,True)
        original=tuple(x.read_bytes() for x in g.vol)
        assert original==VOLUMES and m.state==GOOD.state
        assert c.submit(g,m,following,True)[0]=='recover'
        reference=tuple(x.read_bytes() for x in g.vol)
    with boot(EMPTY,original) as g:
        backup_ns=success(g,GOOD,True)
        snapshot=g.book.read_bytes()
    with boot(snapshot,BLANK) as g:
        restore_ns=success(g,GOOD,False,capture=True)
        recovered=tuple(x.read_bytes() for x in g.vol)
        assert recovered==original
    compare(snapshot,recovered)
    compare(snapshot,c.pair(Model(c.PREFIX)),MISMATCH)
    with c.boot(recovered) as g:
        restored=Model(EVENTS)
        c.choose(g,restored)
        assert c.submit(g,restored,c.ITEM)[0]=='replay' and g.writes==(0,0)
        assert c.submit(g,restored,following)[0]=='recover'
        assert reference==tuple(x.read_bytes() for x in g.vol) and restored.state==m.state
    def hashes(volumes):
        return [sha256(x).hexdigest() for x in volumes]
    print(json.dumps(dict(kind='roundtrip',events=EVENTS,guest=c.DIGEST,recovery=DIGEST,
                          backup_ns=backup_ns,restore_ns=restore_ns,original=hashes(original),
                          archive=hashes([snapshot])[0],recovered=hashes(recovered),
                          next_event=following,after_recovery=hashes(reference),final=m.state)))


def sizes():
    for events in [EVENTS[:1],[('a',i,i%4) for i in range(24)]]:
        m=Model(events)
        with boot(EMPTY,c.pair(m)) as g:
            success(g,m,True)
            saved=g.book.read_bytes()
        with boot(saved,BLANK) as g:
            elapsed=success(g,m,False)
            result=tuple(x.read_bytes() for x in g.vol)
        compare(saved,result)
        with c.boot(result) as g:
            c.choose(g,m)
            assert c.submit(g,m,events[-1])[0]=='replay' and g.writes==(0,0)
        print(json.dumps(dict(kind='size',events=len(events),sectors=len(events)*4,restore_ns=elapsed,
                              volumes=[sha256(x).hexdigest() for x in result])))


def fault(n):
    assert 1<=n<=16
    with TemporaryDirectory() as temp:
        r=Path(temp)
        flags=next(z.split('=',1)[1].split() for z in Path('Makefile').read_text().splitlines()
                   if z.startswith('RECEIPT_CFLAGS '))
        subprocess.run(['cc',*flags,'-fno-pie','-fno-asynchronous-unwind-tables',
                        '-fcf-protection=none','-mgeneral-regs-only','-mno-red-zone',
                        '-DEDIT67','-DCOMPILE68','-DPOLICY70','-DHISTORY71','-DFRESH72',
                        '-DUNIQUE73','-DCYCLE74','-DARCHIVE75',f'-DTEST75_CUT={n}',
                        '-c','x64/note66.c','-o',r/'x.o'],check=True)
        subprocess.run(['ld','-T','x64/history71.ld','-o',r/'x.elf',r/'x.o'],check=True)
        subprocess.run(['objcopy','-O','binary','-j','.text',r/'x.elf',r/'x.bin'],check=True)
        b=(r/'x.bin').read_bytes()
        assert len(b)<8192 and b!=Path('build/archive75.bin').read_bytes()
        return IMAGE[:0x4800]+b.ljust(8192,b'\0')+IMAGE[0x6800:]


def refuse(k,reason,snap,vol,**options):
    with boot(snap,vol,**options) as g:
        g.key(k)
        p.halt(g,reason)


def cuts():
    saved=archive(GOOD)
    for n in range(1,17):
        image=fault(n)
        if n<=2:
            with boot(EMPTY,VOLUMES,image) as g:
                review(g,True,GOOD)
                g.key('y')
                p.halt(g,UNRESOLVED)
                check(g,archive(GOOD,n),VOLUMES,(n,0,0))
                copy=g.book.read_bytes()
            if n==1:
                refuse('f6',BAD,copy,BLANK)
                with boot(copy,VOLUMES) as g:
                    success(g,GOOD,True,1)
            else:
                refuse('f5',DONE,copy,VOLUMES)
            print(json.dumps(dict(kind='backup-cut',n=n,remaining=2-n)))
        with boot(saved,BLANK,image) as g:
            review(g,False,GOOD)
            g.key('y')
            p.halt(g,UNRESOLVED)
            check(g,saved,suffix(GOOD,n),(0,n//2,(n+1)//2))
            interrupted=tuple(f.read_bytes() for f in g.vol)
        if n<16:
            c.reject(interrupted)
            with boot(saved,interrupted) as g:
                success(g,GOOD,False,n)
                result=tuple(f.read_bytes() for f in g.vol)
        else:
            refuse('f6',DONE,saved,interrupted)
            result=interrupted
        assert result==VOLUMES
        with c.boot(result) as g:
            c.choose(g,GOOD)
            assert c.submit(g,GOOD,c.ITEM)[0]=='replay' and g.writes==(0,0)
        print(json.dumps(dict(kind='restore-cut',n=n,remaining=16-n,
                              refused_by_normal=n<16,disks=[sha256(b).hexdigest() for b in interrupted])))


def controls():
    snap=archive(GOOD)
    older=Model(c.PREFIX)
    other=Model([('b',1,2),*EVENTS[1:]])
    assert GOOD.state==other.state and GOOD.prefix!=other.prefix
    alt=archive(other)
    refuse('f5',SOURCE,EMPTY,BLANK)
    for i in range(1,4):
        refuse('f5',SOURCE,EMPTY,c.pair(GOOD,12+i))
    for d in range(2):
        pair=list(VOLUMES)
        pair[d]=c.pair(other)[d]
        refuse('f5',SOURCE,EMPTY,tuple(pair))
        refuse('f6',TARGET,snap,tuple(pair))
        roles=list(c.IDS)
        roles[d]=roles[1-d]
        refuse('f6',TARGET,snap,BLANK,ids=roles)
    refuse('f5',TARGET,EMPTY,VOLUMES,serial=p.e.SERIAL)
    refuse('f6',BAD,snap,BLANK,serial=p.e.SERIAL)
    refuse('f6',BAD,h.SOURCE,BLANK)
    refuse('f5',TARGET,h.SOURCE,VOLUMES)
    refuse('f5',TARGET,alt,VOLUMES)
    refuse('f5',TARGET,archive(other,1),VOLUMES)
    refuse('f6',TARGET,snap,c.pair(older))
    refuse('f6',TARGET,snap,c.pair(other))
    refuse('f6',TARGET,snap,c.pair(GOOD,1))
    refuse('f6',TARGET,snap,suffix(other,1))
    refuse('f6',TARGET,snap,c.pair(Model(EVENTS+[('b',10,1)])))
    refuse('f6',BAD,EMPTY,BLANK)
    for i in (0,510,512,520,526,1023,1024,1535):
        bad=bytearray(snap)
        bad[i]^=1
        refuse('f6',BAD,bytes(bad),BLANK)
    for i,v in ((8,0),(8,25),(9,3),(10,91),(11,6),(12,9),(22,12),(511,0)):
        payload=h.replace(snap[512:1024],i,bytes([v]))
        bad=h.replace(snap,512,payload+h.flip(payload))
        assert bad!=snap
        refuse('f6',BAD if i in (8,511) else 'Invalid archive history.',bad,BLANK)
    compare(snap,c.pair(other),MISMATCH)
    for backup in (True,False):
        for key in ('esc','f10','n'):
            with boot(EMPTY if backup else snap,VOLUMES if backup else BLANK) as g:
                review(g,backup,GOOD)
                g.key(key)
                p.halt(g,'Cancelled.')
        with boot(EMPTY if backup else snap,VOLUMES if backup else BLANK) as g:
            review(g,backup,GOOD)
        refuse('y','Cancelled.',EMPTY if backup else snap,VOLUMES if backup else BLANK)
    for backup in (True,False):
        for slot in range(3):
            body=EMPTY if backup else snap
            pair=list(VOLUMES if backup else BLANK)
            with boot(body,tuple(pair)) as g:
                review(g,backup,GOOD)
                if slot==0:
                    body=alt
                    path=g.book
                    changed=body
                else:
                    changed=pair[slot-1]=c.pair(other)[slot-1]
                    path=g.vol[slot-1]
                with path.open('r+b',buffering=0) as f:
                    assert f.write(changed)==len(changed)
                g.key('y')
                p.halt(g,UNRESOLVED)
                check(g,body,tuple(pair))
    print('source, targets, roles, corruption, same state, cancellations, six live changes passed')


def stale():
    # A current archive catches the rolled-back working pair. A stale archive
    # can match itself and enable a repeat if custody/version evidence is lost.
    old=Model(c.PREFIX)
    with boot(EMPTY,c.pair(old)) as g:
        success(g,old,True)
        saved=g.book.read_bytes()
    compare(saved,VOLUMES,MISMATCH)
    with boot(saved,BLANK) as g:
        success(g,old,False)
        pair=tuple(f.read_bytes() for f in g.vol)
    compare(saved,pair)
    with c.boot(pair) as g:
        c.choose(g,old)
        assert c.submit(g,old,c.ITEM)[0]=='escalate' and g.bodies==VOLUMES
    print('older archive matched its own restore; fresh review repeated escalation')


GROUPS={'roundtrip':end_to_end,'sizes':sizes,'cuts':cuts,'controls':controls,'stale':stale}
if __name__=='__main__':
    for name in sys.argv[1:] or GROUPS:
        a,b=N,q.N
        GROUPS[name]()
        print(json.dumps(dict(kind='passed',group=name,recovery=N-a,normal=q.N-b,image=DIGEST)))
