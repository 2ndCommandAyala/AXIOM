"""Acceptance on the recovery-only, cleared-buffer build. Prior failures retained."""
import json,subprocess,sys
from pathlib import Path
from tempfile import TemporaryDirectory
from hashlib import sha256
from time import monotonic_ns as now
import direct75_test as d
from direct75_test import a,c,h,p,q,Model,BLANK,EMPTY,SEALED,GOOD,EVENTS,VOLUMES

assert __debug__
IMAGE=Path('build/clean75.img').read_bytes()
DIGEST=sha256(IMAGE).hexdigest()
assert DIGEST=='cb238d109aef72cb94f562a25c62d0973297efb64e3bd25414b29c8bdf54d2f5'
assert IMAGE[:0x4800]==d.IMAGE[:0x4800] and IMAGE!=d.IMAGE
assert not any(IMAGE[0x2400:0x4800])
OTHER=Model([('b',1,2),*EVENTS[1:]])
OLD=Model(c.PREFIX)


def emit(kind,**kwargs):
    print(json.dumps(dict(kind=kind,**kwargs),sort_keys=True))


def stop(s,v,k,reason,**options):
    with d.boot(s,v,IMAGE,**options) as g:
        g.key(k)
        d.halt(g,reason)


def review(g,backup,m,present):
    a.review(g,backup,m,present)
    # Verify all six pages during the prompt, not only after a stop.
    d.isolated(g)


def transfer(g,m,backup,present=0,cut=None):
    review(g,backup,m,present)
    start=now()
    g.key('y')
    if cut:
        d.halt(g,a.UNRESOLVED)
        if backup:
            a.check(g,a.archive(m,cut),c.pair(m),(cut,0,0))
        else:
            a.check(g,a.archive(m),a.suffix(m,cut),(0,cut//2,(cut+1)//2))
    else:
        d.halt(g,a.SAVED if backup else a.RESTORED)
        writes=(2-present,0,0) if backup else (0,*q.count(4*m.state[4]-present))
        a.check(g,a.archive(m),c.pair(m),writes)
    return now()-start


def prompts():
    for backup in (True,False):
        src,targets=(EMPTY,VOLUMES) if backup else (SEALED,BLANK)
        for key in (None,'f10','esc','n'):
            with d.boot(src,targets,IMAGE) as g:
                review(g,backup,GOOD,0)
                if key:
                    g.key(key)
                    d.halt(g,'Cancelled.')
        stop(src,targets,'y','Cancelled.')
        for i in range(3):
            with d.boot(src,targets,IMAGE) as g:
                review(g,backup,GOOD,0)
                changed=[src,*targets]
                replacement=[a.archive(OTHER),*c.pair(OTHER)][i]
                changed[i]=replacement
                with [g.book,*g.vol][i].open('r+b',buffering=0) as f:
                    assert f.write(replacement)==len(replacement)
                g.key('y')
                d.halt(g,a.UNRESOLVED)
                a.check(g,changed[0],tuple(changed[1:]))


def repeat():
    times=[]
    for _ in range(32):
        tick=now()
        stop(SEALED,VOLUMES,'f7',a.MATCH)
        times.append(now()-tick)
    emit('compare',boot_ns=times)


def media():
    different=c.pair(OTHER)
    assert OTHER.state==GOOD.state and different!=VOLUMES
    for op,why,src,vols in [
        ('f5',a.SOURCE,EMPTY,BLANK),('f5',a.TARGET,a.archive(OTHER),VOLUMES),
        ('f6',a.BAD,h.SOURCE,BLANK),('f5',a.TARGET,h.SOURCE,VOLUMES),
        ('f6',a.TARGET,SEALED,c.pair(OLD)),('f6',a.TARGET,SEALED,different),
        ('f6',a.TARGET,SEALED,a.suffix(OTHER,1)),('f6',a.TARGET,SEALED,c.pair(GOOD,1)),
        ('f6',a.TARGET,SEALED,c.pair(Model(EVENTS+[('b',10,1)]))),
        ('f6',a.BAD,EMPTY,BLANK),('f5',a.TARGET,a.archive(OTHER,1),VOLUMES),
        ('f7',a.MISMATCH,SEALED,c.pair(OLD)),('f7',a.MISMATCH,SEALED,different)]:
        stop(src,vols,op,why)
    for i in range(2):
        mix=list(VOLUMES)
        mix[i]=different[i]
        stop(EMPTY,tuple(mix),'f5',a.SOURCE)
        stop(SEALED,tuple(mix),'f6',a.TARGET)
        ids=list(c.IDS)
        ids[i]=ids[1-i]
        stop(SEALED,BLANK,'f6',a.TARGET,ids=ids)
    stop(SEALED,BLANK,'f6',a.BAD,serial=p.e.SERIAL)
    stop(EMPTY,VOLUMES,'f5',a.TARGET,serial=p.e.SERIAL)
    for n in range(1,4):
        stop(EMPTY,c.pair(GOOD,12+n),'f5',a.SOURCE)
    for offset in (0,510,512,520,526,1023,1024,1535):
        data=bytearray(SEALED)
        data[offset]^=1
        stop(bytes(data),BLANK,'f6',a.BAD)
    for i,v in ((8,0),(8,25),(9,3),(10,91),(11,6),(12,9),(22,12),(511,0)):
        data=h.replace(SEALED[512:1024],i,bytes([v]))
        body=h.replace(SEALED,512,data+h.flip(data))
        assert body!=SEALED
        stop(body,BLANK,'f6',a.BAD if i in (8,511) else 'Invalid archive history.')


def hashes(volumes):
    return [sha256(b).hexdigest() for b in volumes]


def roundtrip():
    for events in (EVENTS[:1],EVENTS,[('a',i,i%4) for i in range(24)]):
        m=Model(events)
        original=c.pair(m)
        if len(events)==4:
            live=Model()
            with c.boot(BLANK) as g:
                c.choose(g,live,True)
                for e in events:
                    c.submit(g,live,e,True)
                original=tuple(f.read_bytes() for f in g.vol)
                assert original==VOLUMES
                assert c.submit(g,live,('a',11,0),True)[0]=='recover'
                branch=tuple(f.read_bytes() for f in g.vol)
        with d.boot(EMPTY,original,IMAGE) as g:
            create=transfer(g,m,True)
            snap=g.book.read_bytes()
        with d.boot(snap,BLANK,IMAGE) as g:
            restore=transfer(g,m,False)
            result=tuple(f.read_bytes() for f in g.vol)
            assert result==original
        stop(snap,result,'f7',a.MATCH)
        with c.boot(result) as g:
            c.choose(g,m)
            assert c.submit(g,m,events[-1])[0]=='replay' and g.writes==(0,0)
            if len(events)==4:
                assert c.submit(g,m,('a',11,0))[0]=='recover'
                assert tuple(f.read_bytes() for f in g.vol)==branch
        emit('roundtrip',events=len(events),original=hashes(original),archive=sha256(snap).hexdigest(),
             recovered=hashes(result),backup_ns=create,restore_ns=restore,
             branch=hashes(branch) if len(events)==4 else [])
    brief=Model(c.PREFIX)
    with d.boot(EMPTY,c.pair(brief),IMAGE) as g:
        transfer(g,brief,True)
        saved=g.book.read_bytes()
    stop(saved,VOLUMES,'f7',a.MISMATCH)
    with d.boot(saved,BLANK,IMAGE) as g:
        transfer(g,brief,False)
        pair=tuple(x.read_bytes() for x in g.vol)
    stop(saved,pair,'f7',a.MATCH)
    with c.boot(pair) as g:
        c.choose(g,brief)
        assert c.submit(g,brief,c.ITEM)[0]=='escalate' and g.bodies==VOLUMES
    emit('stale',fresh_confirmation='escalate',result=hashes(pair))


def variant(n):
    with TemporaryDirectory() as temp:
        r=Path(temp)
        recipe=next(z.strip() for z in Path('Makefile').read_text().splitlines()
                    if z.startswith('\t$(CC)') and '-DCLEAN75 ' in z)
        flags=next(z.split('=',1)[1].split() for z in Path('Makefile').read_text().splitlines()
                   if z.startswith('RECEIPT_CFLAGS '))
        more=next(z.split('$(RECEIPT_CFLAGS)')[1].split() for z in Path('Makefile').read_text().splitlines()
                  if z.startswith('WS63_CFLAGS '))
        defines=recipe.split('$(WS63_CFLAGS)')[1].split(' -c ')[0].split()
        assert all(x.startswith('-D') for x in defines)
        subprocess.run(['cc',*flags,*more,*defines,f'-DTEST75_CUT={n}',
                        '-c','x64/note66.c','-o',r/'x.o'],check=True)
        subprocess.run(['ld','-T','x64/history71.ld','-o',r/'x.elf',r/'x.o'],check=True)
        subprocess.run(['objcopy','-O','binary','-j','.text',r/'x.elf',r/'x.bin'],check=True)
        b=(r/'x.bin').read_bytes()
        assert len(b)<8192 and b!=Path('build/clean75.bin').read_bytes()
        return IMAGE[:0x4800]+b.ljust(8192,b'\0')+IMAGE[0x6800:]


def cuts():
    for n in range(1,17):
        image=variant(n)
        if n<=2:
            with d.boot(EMPTY,VOLUMES,image) as g:
                transfer(g,GOOD,True,cut=n)
                snap=g.book.read_bytes()
            if n==1:
                stop(snap,BLANK,'f6',a.BAD)
                with d.boot(snap,VOLUMES,IMAGE) as g:
                    transfer(g,GOOD,True,1)
            else:
                stop(snap,VOLUMES,'f5',a.DONE)
            emit('backup-cut',n=n,remaining=2-n)
        with d.boot(SEALED,BLANK,image) as g:
            transfer(g,GOOD,False,cut=n)
            actual=tuple(x.read_bytes() for x in g.vol)
        if n<16:
            c.reject(actual)
            with d.boot(SEALED,actual,IMAGE) as g:
                transfer(g,GOOD,False,n)
                recovered=tuple(f.read_bytes() for f in g.vol)
        else:
            stop(SEALED,actual,'f6',a.DONE)
            recovered=actual
        assert recovered==VOLUMES
        with c.boot(recovered) as g:
            c.choose(g,GOOD)
            assert c.submit(g,GOOD,c.ITEM)[0]=='replay' and g.writes==(0,0)
        emit('restore-cut',n=n,remaining=16-n,refused_by_normal=n<16,disks=hashes(actual))


GROUPS={'prompts':prompts,'repeat':repeat,'media':media,'roundtrip':roundtrip,'cuts':cuts}
if __name__=='__main__':
    for name in sys.argv[1:] or GROUPS:
        start,normal=d.N,q.N
        GROUPS[name]()
        emit('passed',group=name,recovery=d.N-start,normal=q.N-normal,image=DIGEST)
