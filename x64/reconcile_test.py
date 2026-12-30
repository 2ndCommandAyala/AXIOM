"""Read-only comparison of four offline QEMU snapshots. No real accounts."""
from collections import Counter
from ctypes import CDLL,c_uint32,c_char_p
from hashlib import sha256
from itertools import product
from pathlib import Path
from random import Random
from struct import pack,unpack
from time import monotonic,sleep
import sys

import handoff_test as h
import keeper_test as k

assert __debug__
SERIAL=h.SERIAL+tuple(map(k.serial,k.ROLES))
SIZE=129*512
IMAGE=Path('build/reconcile.img').read_bytes()
FN=CDLL(str(Path('build/reconcile.so').resolve())).reconcile
FN.argtypes=[c_char_p]*4
FN.restype=c_uint32
LABEL=('INVALID','UNSUPPORTED','CHECK RECIPIENT','GAP','INTERRUPTED',
       'MISSING REPLY','PARTIAL','MATCH','QUIET','DRIVE ERROR')
RUNS=0


def verdict(total,tx,rx,keep):
    # Ranks are twice the number of seals plus an optional payload.
    # Compute from test construction only, not from the disk reader.
    sealed=[x//2 for x in (tx,rx,keep)]
    flags=sum((x%2)<<(4+j) for j,x in enumerate((tx,rx,keep)))
    code=7 if total else 8
    if tx<2*total:
        code=6
    if tx+2==keep:
        code=5
    if tx%2:
        code=4
    if keep//2>tx//2+1:
        code=3
    if rx!=keep or rx%2:
        code=2
    if tx>keep-(keep%2):
        code=1
    return code+flags+sum(x<<(8+5*j) for j,x in enumerate([total]+sealed))


def checked(images,want):
    assert len(images)==4 and all(len(d)>=SIZE for d in images)
    got=FN(*images)
    assert got==want,(hex(got),hex(want))
    return got


class Lab:
    def attach(self,root,args):
        self.paths=[]
        assert args[args.index('-serial')+1]==args[args.index('-nic')+1]=='none'
        for i,(data,serial) in enumerate(zip(self.images,self.serial,strict=True)):
            if data is None:
                continue
            assert serial in self.allowed and i<4
            path=root/f'view{i}.raw'
            with path.open('xb') as f:
                f.write(data)
            path.chmod(0o400)
            self.paths.append((path,data))
            args.extend(['-drive',f'file={path},format=raw,if=none,id=read{i},snapshot=on',
                         '-device',f'ide-hd,drive=read{i},bus=ide.{i//2},unit={i%2},serial={serial}'])


def audit(disks,want,name='',ids=SERIAL,*,bound=None):
    global RUNS
    d=Lab()
    d.allowed=SERIAL if bound is None else tuple(s[:5]+'62'+s[7:] for s in SERIAL)
    image,check,version=(IMAGE,checked,61) if bound is None else bound
    d.images,d.serial=disks,ids
    if want!=9:
        check(disks,want)
    with h.p.boot(image,scratch_disk=d) as g:
        limit=monotonic()+32
        while g.read(0x100104,4)!=pack('<I',0x61544c48):
            assert monotonic()<limit,(g.screen(),g.call('human-monitor-command',
                                 **{'command-line':'info registers'})[:500])
            sleep(.06)
        got=unpack('<I',g.read(0x100100,4))[0]
        r=g.screen()
        assert got==want,(hex(got),hex(want),r)
        assert r[1].endswith('SEED '+str(version)) and r[6].startswith(LABEL[want&15]+'  /')
        if want not in (0,9):
            for j in range(4):
                assert int(r[9+j][36:38].strip())==(want>>(8+5*j))&31,r[9+j]
                assert ('uncommitted' in r[9+j])==bool(j and (want&(8<<j)))
        if want!=9:
            pages=unpack('<68Q',g.read(0x4000+8*0x110,68*8))
            assert all(x&7==1 and x>>63 and (x>>12)&0xffff==0x110+j for j,x in enumerate(pages))
            for i,raw in enumerate(disks):
                assert g.read(0x110000+0x11000*i,SIZE)==raw[:SIZE]
        if name:
            g.capture('reconcile61-'+name)
        stats=g.call('query-blockstats')
        assert len(stats)>=len(d.paths)+1
        assert all(item['stats']['wr_operations']==item['stats']['wr_bytes']==0 for item in stats)
        assert all(path.read_bytes()==original for path,original in d.paths)
        print('audit',name or '-',LABEL[got&15],hex(got),'zero writes')
    assert Path('build/reconcile.img' if bound is None else 'build/check62.img').read_bytes()==image
    RUNS+=1


def capture():
    # Real emulated histories, not model-generated input to the verifier.
    cases=[]
    with h.sender() as g:
        m=h.schedule(g)
        assert len(m.items)==5 and m.due==h.TIMES
        start=g.snapshot()
        h.enter(g,m)
        h.request(g,m,0)
        # No recipient exists. An exact injected reply is not acceptance.
        h.finish(g,m,0,h.link.envelope(m.items[0],True))
        fake=g.snapshot()
    with h.sender(start) as g,k.boot(m.receiver(0)) as r:
        h.enter(g,m)
        cases.append((g.snapshot()+r.readback(),verdict(5,0,0,0),'start'))
        cases.append((fake+r.readback(),verdict(5,2,0,0),'unsupported'))
        packet=h.request(g,m,0)
        dropped=h.accept(r,m,0,packet)
        missing=g.snapshot()+r.readback()
        cases.append((missing,verdict(5,0,2,2),'lost'))
    with h.sender(missing[:2]) as g,k.boot(missing[2:]) as r:
        h.enter(g,m)
        assert h.request(g,m,0)==packet
        again=h.accept(r,m,0,packet,True)
        assert again==dropped and r.readback()==missing[2:]
        h.finish(g,m,0,again)
        cases.append((g.snapshot()+r.readback(),verdict(5,2,2,2),'repeated'))
        for i in range(1,len(m.items)):
            h.finish(g,m,i,h.accept(r,m,i,h.request(g,m,i)))
        h._complete(g,m)
        final=g.snapshot()+r.readback()
        cases.append((final,verdict(5,10,10,10),'done'))
    assert [sha256(x).hexdigest() for x in final]==[
        'ac96bdc46f9cb2b3a7c40335598ebb9dcc6dc7f7d007aec745f241cf0684f695',
        'd83f831eac432dc897d635bb67618255cebc2bb3111561771bb49ff6d619a071',
        '0a3ee93e366bce36cf151ca01264e6fe7679429c5931672329938a6be66e1d93',
        'f59cc9587703699e28908034761e96efc95a0fc7bd686b2308544ca0c31aaae1']
    print('four live disk hashes matched fixed Seed 60 trial',h.N,k.BOOTS)
    for case in cases:
        checked(*case[:2])
    return cases


def evidence():
    for images,want,name in capture():
        audit(images,want,name)


def prefixes(m):
    n=len(m.items)
    tx=[m.sender(i//2,i%2)[0][:SIZE] for i in range(2*n+1)]
    pb=m.disks[1][:SIZE]
    records=[[k.drive(side,i//2,i%2,m.items)[:SIZE] for i in range(2*n+1)]
             for side in (0,1)]
    hist=Counter()
    for i,j,l in product(range(len(tx)),repeat=3):
        images=tx[i],pb,records[0][j],records[1][l]
        want=verdict(n,i,j,l)
        checked(images,want)
        hist[LABEL[want&15]]+=1
        yield images,want,'matrix'
    print('all prefix ranks',n,sum(hist.values()),dict(hist))


def alter(images,drive,*positions):
    parts=list(images)
    data=bytearray(parts[drive])
    for i in positions:
        data[i]^=1
    parts[drive]=bytes(data)
    return tuple(parts)


def controls():
    m=h.Model()
    ok=m.sender(5)+m.receiver(5)
    cases=[]
    for disk in (0,2,3):
        for j in range(16):
            bad=alter(ok,disk,65*512+16+j,66*512+16+j)
            cases.append((bad,0,'notice'))
    for i in range(4):
        cases.append((alter(ok,i,0),0,'marker'))
        for disk,address in [(0,512*(1+4*i)+24),(0,512*(3+4*i)+29),
                             (1,512*(17+i)+12)]:
            cases.append((alter(ok,disk,address),0,'record'))
    assert len(cases)==64
    full=h.Model(('1111',)*4,(3,)*4)
    quiet=h.Model(('0033',)*4)
    # Same wrong action in all three terminal sector copies.
    wrong=alter(alter(ok,0,2*512+29,3*512+29),1,17*512+29)
    # Leave the old receipt pair attached to a different valid schedule.
    later=h.Model(due=(1013,1012,1012,1012))
    a,b=later.disks
    mixed=(a[:65*512]+ok[0][65*512:],b)+ok[2:]
    assert later.items==m.items
    cases.extend([
        (full.sender(16)+full.receiver(16),verdict(16,32,32,32),'capacity'),
        (quiet.sender()+quiet.receiver(0),verdict(0,0,0,0),'quiet'),
        (wrong,0,'wrong-result'),
        (alter(ok,3,65*512+501,66*512+501),0,'padding'),
        (h.p.mark(m.disks,0)+ok[2:],0,'claim'),
        (mixed,0,'binding'),
        # Same wire IDs, different due time: recipient has no batch nonce.
        (later.sender(5)+ok[2:],verdict(5,10,10,10),'alias'),
        # Restored equal old prefixes are indistinguishable from real partial work.
        (m.sender(2)+m.receiver(2),verdict(5,4,4,4),'old')])
    assert len(cases)==72
    for imgs,want,name in cases:
        checked(imgs,want)
    return cases


def host():
    for m in (h.Model(),h.Model(('1111',)*4,(3,)*4)):
        for _ in prefixes(m):
            pass
    print('host controls',len(controls()))


def arm():
    sys.path.insert(0,str(Path('arm64').resolve()))
    from arm_review import run_image
    cases=list(prefixes(h.Model()))+controls()+capture()
    assert len(cases)==1408
    elf=Path('build/reconcile-arm.elf')
    before=elf.read_bytes()
    assert before[:6]==b'\x7fELF\x02\x01' and before[18:20]==b'\xb7\0'
    results=[]
    for seed in (6101,6102):
        rng=Random(seed)
        order=rng.sample(cases,len(cases))
        blobs=list(dict.fromkeys(raw[:SIZE] for d,_,_ in order for raw in d))
        rng.shuffle(blobs)
        assert len(blobs)<=256
        indices={b:n for n,b in enumerate(blobs)}
        ids=bytes(indices[raw[:SIZE]] for disks,_,_ in order for raw in disks)
        expected=b''.join(pack('<I',want) for _,want,_ in order)
        actual=run_image(str(elf),[('indices',0x42200000,ids),
                        ('sectors',0x42400000,b''.join(blobs))],b'61')
        assert actual==expected and elf.read_bytes()==before
        results.append(actual)
        print('ARM',seed,len(blobs),'unique images',len(order),'checks UART=RAM inputs unchanged',
              sha256(actual).hexdigest(),flush=True)
    assert results[0]!=results[1]


def rejected():
    for images,want,name in controls()[-8:]:
        audit(images,want,name)
    m=h.Model()
    for i,j,l in ((1,2,2),(0,0,2),(0,4,4),(0,0,1),(2,0,0)):
        data=m.sender(i//2,i%2)+(k.drive(0,j//2,j%2,m.items),k.drive(1,l//2,l%2,m.items))
        audit(data,verdict(5,i,j,l))
    ok=m.sender(5)+m.receiver(5)
    for disk in (0,2,3):
        for pos in (0,6,11,15):
            audit(alter(ok,disk,65*512+16+pos,66*512+16+pos),0)


def media():
    m=h.Model()
    data=m.sender(5)+m.receiver(5)
    for i in range(4):
        audit(alter(data,i,0),0)
        other=list(SERIAL)
        other[i]=SERIAL[(i+1)%4]
        audit(data,9,ids=other)
        short=list(data)
        short[i]=short[i][:-512]
        audit(short,9)
        short[i]=None
        audit(short,9)


def suite(actions):
    for n in sys.argv[1:] or actions:
        start=RUNS
        actions[n]()
        print(n,RUNS-start,'audit boots passed')


if __name__=='__main__':
    suite({f.__name__:f for f in (evidence,host,arm,rejected,media)})
