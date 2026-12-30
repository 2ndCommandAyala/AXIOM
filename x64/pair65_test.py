"""Seed 65: two pairs of synthetic QEMU media. No existing path accepted."""
from contextlib import contextmanager
from dataclasses import replace
from functools import lru_cache
from hashlib import sha256
from itertools import product
from pathlib import Path
from struct import pack
from tempfile import TemporaryDirectory
from time import monotonic,sleep
import os,subprocess,sys

import workspace_test as w
from edit64_test import done,opened,stats,pending,show

assert __debug__
IMAGE=Path("build/pair65.img").read_bytes()
IDS=tuple(f'AXIOM65-{role}-{i:07d}' for role in ('WORK','COPY') for i in (1,2))
N=0
START=(opened(w.A),opened(w.B))


def drive(m,copy=False):
    i=m.desk-1+2*copy
    mark=(IDS[i]+' DISPOSABLE QEMU ONLY 65').encode()
    return (mark.ljust(512,b'\0')+m.disk()[512:1536]+bytes(4096)+
            bytes([0xd0+i])*(1048576-11*512))


BASE=tuple(drive(m,c) for c in (False,True) for m in START)


def change(seq,i,item):
    return (*seq[:i],item,*seq[i+1:])


def append(data,m,n,steps=4):
    assert 1<=steps<=4
    head=show(data[:2],m,n,partial=steps<4)
    at=(3+2*n)*512
    if steps==4 and data[m.desk+1][at:at+1024]==m.disk()[512:1536]:
        # A stage-three retry must not touch the sealed second copy.
        tail=data[2:]
    else:
        tail=data[2:] if steps==1 else show(data[2:],m,n,partial=steps<3)
    return head+tail


class Drives:
    def attach(self,root,args):
        self.paths=[]
        assert args[args.index('-serial')+1]==args[args.index('-nic')+1]=='none'
        for i,(b,serial) in enumerate(zip(self.data,self.ids,strict=True)):
            assert 0<=i<4 and serial in IDS
            if b is None:
                self.paths.append(None)
                continue
            p=root/f'pair{i}.raw'
            with p.open('xb') as stream:
                stream.write(b)
            assert p.is_file() and not p.is_symlink()
            self.paths.append(p)
            args.extend(['-drive',f'file={p},format=raw,if=none,id=j{i},cache=writethrough',
                         '-device',f'ide-hd,drive=j{i},bus=ide.{i//2},unit={i%2},serial={serial}'])


@lru_cache(None)
def fixture(flag):
    assert flag in ['TEST65_'+case+'='+v for case in ('VERIFY','CUT') for v in '1234']
    with TemporaryDirectory() as tmp:
        root=Path(tmp)
        flags=next(z.split('=',1)[1].split() for z in Path('Makefile').read_text().splitlines()
                   if z.startswith('RECEIPT_CFLAGS '))
        more=['-fno-pie','-fno-asynchronous-unwind-tables','-fcf-protection=none',
              '-mgeneral-regs-only','-mno-red-zone']
        subprocess.run(['cc',*flags,*more,'-DEDIT64','-DPAIR65','-D'+flag,'-c','x64/workspace.c',
                        '-o',root/'variant.o'],check=True)
        subprocess.run(['ld','-T','x64/reconcile.ld','-o',root/'variant.elf',
                       root/'variant.o','build/pair65-view.o'],check=True)
        subprocess.run(['objcopy','-O','binary','-j','.text',root/'variant.elf',root/'variant.bin'],check=True)
        code=(root/'variant.bin').read_bytes()
        assert 0<len(code)<=8192 and IMAGE[0x2400:0x4400]==Path('build/pair65.bin').read_bytes().ljust(8192,b'\0')
        return IMAGE[:0x2400]+code.ljust(8192,b'\0')+IMAGE[0x4400:]


def check(g,title,d=None):
    g.wait(lambda r:r[5].startswith(title) and (('HLT=1' in w.regs(g)) if title=='STOPPED'
                    else g.read(w.STATE,4)==pack('<I',1)))
    r=g.screen()
    assert r[1].endswith('SEED 65') and r[5].startswith(title),r
    if d:
        assert r[7].startswith(w.NAMES[d-1]),r
    return r


@contextmanager
def run(data=BASE,flag=None,ids=IDS):
    global N
    d=Drives()
    d.data,d.ids=data,ids
    with w.boot(IMAGE if flag is None else fixture(flag),scratch_disk=d) as g:
        g.snap=lambda:tuple(p.read_bytes() if p else None for p in d.paths)
        g.paths65=d.paths
        end=monotonic()+32
        while g.read(w.STATE,4)!=pack('<I',1):
            assert monotonic()<end,g.screen()
            sleep(.04)
        check(g,'LOCKED')
        w.cleared(g)
        assert g.snap()==data
        assert set(stats(g))=={i for i,p in enumerate(data) if p is not None}
        assert all(s[1:]==(0,0) for s in stats(g).values())
        yield g
        w.cleared(g)
    N+=1


def verify(g,before,data,d,start=0,end=0):
    now=stats(g)
    for i in now:
        if i%2!=d-1:
            assert now[i]==before[i],(now,before)
        else:
            n=(0,1,1,0)[start:end].count(i//2)
            assert tuple(a-b for a,b in zip(now[i][1:],before[i][1:]))==(n,512*n),(now,before)
    assert g.snap()==data
    w.cleared(g)


def begin(g,d,key):
    g.key(str(d))
    check(g,'SELECTED',d)
    g.key(key)
    check(g,'CONFIRM',d)
    g.key('y')


def read(g,m,tail=None):
    data,before=g.snap(),stats(g)
    d=m.desk
    begin(g,d,'n')
    r=check(g,'VIEW ONLY',d)
    assert r[7].endswith(' '+str(m.rev)) and r[9]==m.note
    for row,(i,t,on,text) in zip(r[14:18],m.rows,strict=True):
        assert row.split()==[str(i),'OPEN' if on else 'DONE',str(t),*text.split()]
    verify(g,before,data,d)
    begin(g,d,'p')
    if tail is not None:
        assert 'Unsealed' in r[19] and r[19].endswith(' '+str(m.rows[tail][0]))
        assert 'interrupted' in check(g,'REFUSED')[5]
    else:
        assert r[19]==''
        r=check(g,'PROPOSAL ONLY',d)
        assert r[10].split()==(['Earliest','open','task','ID:',str(m.next())]
            if m.next() else ['No','open','tasks.'])
        assert g.read(0x100e01,1)==b'\3' and m.note not in str(r)
    verify(g,before,data,d)


def preview(g,m,i,phase=0,blocked=False):
    d=m.desk
    data,before=g.snap(),stats(g)
    begin(g,d,'e')
    r=check(g,'EDIT',d)
    assert r[7].endswith(' '+str(m.rev)),r
    pending(g,m)
    g.key('asdf'[i])
    if blocked:
        check(g,'REFUSED')
        verify(g,before,data,d)
        return
    r=check(g,'REVIEW',d)
    assert r[9].endswith(' '+str(m.rows[i][0])) and r[10]==m.rows[i][3]
    assert r[12].split()==['Revision:',str(m.rev),'to',str(m.rev+1)]
    assert r[16].endswith(f'{phase} of 4') and ('Resume' in r[14])==bool(phase),r
    pending(g,m)
    assert g.snap()==data


def commit(g,m,i,n,phase=0):
    data,before=g.snap(),stats(g)
    new=done(m,i)
    preview(g,m,i,phase)
    g.key('y')
    r=check(g,'SAVED',m.desk)
    assert r[9].endswith(' '+str(m.rows[i][0])) and r[11].endswith(' '+str(new.rev))
    verify(g,before,append(data,new,n),m.desk,phase,4)
    return new


def deny(g,d,shot=False):
    data,before=g.snap(),stats(g)
    for key in 'npe':
        begin(g,d,key)
        r=check(g,'REFUSED',d)
        assert 'mismatched' in r[5] and all(m.note not in str(r) for m in START)
        assert g.read(w.STATE+12,4)==bytes(4)
        verify(g,before,data,d)
    if shot:
        sleep(.09)
        g.capture('pair65-refused')


def demo():
    m=START[0]
    with run() as g:
        new=commit(g,m,3,0)
        data=g.snap()
        print('commit',stats(g))
    with run(change(data,0,BASE[0])) as g:
        deny(g,1,True)
        print('rollback refused')
    with run(data) as g:
        read(g,new)
        preview(g,new,3,blocked=True)
    with run(BASE) as g:
        assert commit(g,m,3,0)==new and g.snap()==data
        print('both copies rolled back: fresh confirmation repeated the edit')


def build(d,order):
    m=START[d-1]
    data=BASE
    for n,i in enumerate(order):
        m=done(m,i)
        data=append(data,m,n)
    return m,data


def versions(d):
    cases=[build(d,(3,1,2,0)[:n]) for n in range(5)]
    for a,b in product(range(5),repeat=2):
        m,primary=cases[a]
        pair=primary[:2]+cases[b][1][2:]
        with run(pair) as g:
            if a==b:
                read(g,m)
                before=stats(g)
                begin(g,d,'e')
                check(g,'EDIT',d)
                g.key('esc')
                check(g,'LOCKED')
                verify(g,before,pair,d)
            else:
                deny(g,d)
        print('lengths',d,a,b,'open' if a==b else 'blocked')


def cuts(d):
    for case in ('CUT','VERIFY'):
        order=() if case=='CUT' else (0,2,1)
        m,data=build(d,order)
        n=len(order)
        new=done(m,3)
        for stage in range(1,5):
            with run(data,'TEST65_'+case+'='+str(stage)) as g:
                before=stats(g)
                preview(g,m,3)
                g.key('y')
                r=check(g,'STOPPED')
                assert 'unconfirmed' in r[5] and 'SAVED' not in str(r)
                actual=g.snap()
                verify(g,before,append(data,new,n,stage),d,0,stage)
                g.type('y1eyfy')
                assert g.screen()==r and g.snap()==actual
            with run(actual) as g:
                g.key('y')
                check(g,'LOCKED')
                assert g.snap()==actual
                if stage<4:
                    read(g,m,tail=3)
                    preview(g,m,0,blocked=True)
                    preview(g,m,3,stage)
                    if d==1 and case=='CUT' and stage==3:
                        sleep(.08)
                        g.capture('pair65-resume')
                    g.key('esc')
                    check(g,'LOCKED')
                    assert g.snap()==actual
                    assert commit(g,m,3,n,stage)==new
                else:
                    preview(g,new,3,blocked=True)
                read(g,new)
                assert g.snap()==append(data,new,n)
                print('resumed',d,case,stage,'remaining writes',4-stage)


def history():
    order=(2,3,1,0)
    tasks=list(START)
    with run() as g:
        for n in range(4):
            for j in (0,1):
                tasks[j]=commit(g,tasks[j],order[n if not j else 3-n],n)
        uninterrupted=g.snap()
    tasks=list(START)
    data=BASE
    for n in range(4):
        for j in (0,1):
            with run(data) as g:
                read(g,tasks[j])
                tasks[j]=commit(g,tasks[j],order[n if not j else 3-n],n)
                data=g.snap()
    with run(data) as g:
        for m in tasks:
            read(g,m)
    assert uninterrupted==data
    print('identical final disks',*[sha256(x).hexdigest() for x in data])


def controls():
    # Same final tasks, status flags, revision, and bytes in the last
    # slot; checking only the final state would incorrectly allow this.
    left,a=build(1,(0,1))
    right,b=build(1,(1,0))
    assert left==right and a[0][5*512:]==b[0][5*512:] and a!=b
    x=START[0]
    v=done(x,3)
    t=[BASE]+[append(BASE,v,0,n) for n in (1,2,3,4)]
    prior=tuple(drive(replace(x,note='Different sky maps.'),c) for c in (False,True))
    def flip(blob,n):
        return blob[:n]+bytes([blob[n]^1])+blob[n+1:]
    tests={
        'different order':a[:2]+b[2:],
        'different base':change(BASE,2,prior[1]),
        'copy alone unsealed':BASE[:2]+t[2][2:],
        'copy alone sealed':BASE[:2]+t[3][2:],
        'work seal ahead':t[4][:2]+t[2][2:],
        'unsealed conflict':t[1][:2]+append(BASE,done(x,1),0,2)[2:],
        'copy seal damaged':change(t[3],2,flip(t[3][2],2048)),
        'both seals damaged':tuple(flip(s,2048) if i%2==0 else s for i,s in enumerate(t[4])),
        'copy marker':change(BASE,2,flip(BASE[2],444)),
        'wrong role':change(BASE,2,BASE[3]),
        'copy capacity':change(BASE,2,BASE[2][:-512]),
        'no copy':change(BASE,2,None),
        'no primary':change(BASE,0,None),
        'interior gap':tuple(s[:1536]+bytes(1024)+s[2560:] if i%2==0 else s for i,s in enumerate(a)),
        'history after tail':tuple(s[:2048]+bytes(512)+s[2560:] if i%2==0 else s for i,s in enumerate(a)),
        'trailing garbage':change(BASE,2,flip(BASE[2],11*512-1)),
    }
    for label,data in tests.items():
        with run(data) as g:
            deny(g,1)
        print('refused',label)
    with run(ids=change(IDS,2,IDS[3])) as g:
        deny(g,1)
        print('refused wrong serial')
    # Never touch the other role, even if both of its disks are absent.
    with run((None,BASE[1],None,BASE[3])) as g:
        rev=commit(g,START[1],2,0)
        read(g,rev)
        print('Birch alone')
    with run() as g:
        before=stats(g)
        preview(g,x,3)
        g.key('esc')
        check(g,'LOCKED')
        g.key('y')
        check(g,'LOCKED')
        verify(g,before,BASE,1)
        preview(g,x,3)
        g.key('f10')
        check(g,'STOPPED')
        verify(g,before,BASE,1)
        print('cancel and stop')


def changed():
    m=START[0]
    new=done(m,3)
    stages=[BASE]+[append(BASE,new,0,n) for n in range(1,5)]
    two,left=build(1,(0,1))
    same,right=build(1,(1,0))
    assert two==same
    cases=[(m,BASE,stages[1],0),(m,stages[1],stages[2],1),
           (m,stages[2],stages[3],2),(m,stages[3],stages[4],3),
           (m,stages[3],stages[2],3),(two,left,right,0),
           (two,left,left[:2]+right[2:],0)]
    for i,(prior,data,after,stage) in enumerate(cases):
        with run(data) as g:
            before=stats(g)
            preview(g,prior,3,stage)
            for p,old,actual in zip(g.paths65,data,after,strict=True):
                if old==actual:
                    continue
                # Only the harness-created temporary virtual drives.
                with p.open('r+b') as f:
                    f.write(actual)
                    f.flush()
                    os.fsync(f.fileno())
            g.key('y')
            assert 'unconfirmed' in check(g,'STOPPED')[5]
            verify(g,before,after,1)
            print('changed during approval',i)


def main(groups):
    for name in groups:
        first=N
        if name in ('atlas','birch'):
            versions(1 if name=='atlas' else 2)
        elif name in ('cuts1','cuts2'):
            cuts(int(name[-1]))
        else:
            {'demo':demo,'history':history,'controls':controls,'changed':changed}[name]()
        print(name,N-first,'boots passed')
    assert IMAGE==Path('build/pair65.img').read_bytes()
    print(N,sha256(IMAGE).hexdigest())


if __name__=='__main__':
    main(sys.argv[1:] or ['demo','atlas','birch','cuts1','cuts2','history','controls','changed'])
