"""Seed 59: compare both complete virtual disks with a separate sector model."""
from contextlib import contextmanager
from functools import lru_cache
from hashlib import sha256
from itertools import product
from pathlib import Path
from struct import pack
from tempfile import TemporaryDirectory
from time import monotonic,sleep
import subprocess
import sys

from reuse_test import (job,seal,transition,EMPTY,GUARD,ZERO,BASE,boot,FLAGS,
                        ready,clean,states,command,stopped,SLOTS,detail)

assert __debug__
IMAGE=Path('build/progress59.img').read_bytes()
ROLES=('WORK','TEST')
SERIAL=tuple('AXIOM59-'+r+'-0000001' for r in ROLES)
MARK=tuple(('AXIOM59 '+r+' DISPOSABLE QEMU ONLY').encode().ljust(512,b'\0') for r in ROLES)
BLANK=bytes(512)
N=0


def record(i,v,task,prior=ZERO):
    return (pack('<8sII',b'AX59WORK',i,v)+task+prior).ljust(511,b'\0')+task[:1]


def apply(pair,i,rec,stage=3):
    # 1: external progress, 2: local payload, 3: local commitment
    data,log=pair
    at=512+i*2048
    external=(17+i)*512
    if stage:
        log=log[:external]+rec+log[external+512:]
    if stage>=2:
        work=transition(data[at:at+2048],rec,stage-1)
        data=data[:at]+work+data[at+2048:]
    return data,log


def mark(pair,i):
    data,log=pair
    k=(18+i)*512-1
    return data,log[:k]+b'!'+log[k+1:]


def fresh():
    return (MARK[0]+EMPTY*4+GUARD*(2048-17),
            MARK[1]+GUARD*16+BLANK*4+GUARD*(2048-21))


def all_pending():
    disks=fresh()
    for i in SLOTS:
        disks=apply(disks,i,record(i,1,job(i,1,1010)))
    return disks


def verify(g,pair):
    for j,(p,want) in enumerate(zip(g.paths,pair,strict=True)):
        have=p.read_bytes()
        if have!=want:
            k=next((k for k,(a,b) in enumerate(zip(have,want)) if a!=b),-1)
            raise AssertionError((j,k,k//512,have[k:k+16],want[k:k+16],states(g)))


@lru_cache(None)
def fixture(*flags):
    with TemporaryDirectory() as d:
        path=Path(d)/'test.img'
        subprocess.run(['nasm',*FLAGS,'-DSHARED_LAB=1','-DREUSE_LAB=1',
                        '-DPROGRESS59_LAB=1','-DTEST_PAIR56=1',
                        *['-D'+f for f in flags],'-f','bin','-Werror',
                        '-w-reloc-abs-word','-o',path,'x64/boot.asm'],check=True)
        return path.read_bytes()


class Disks:
    def attach(self,root,args):
        self.paths=[]
        assert args[args.index('-serial')+1]==args[args.index('-nic')+1]=='none'
        if not self.wall:
            args.extend(['-icount','shift=3,align=off,sleep=off'])
        args.extend(['-rtc','base=2028-02-29T23:59:55,clock=vm'])
        for i,(data,serial) in enumerate(zip(self.pair,self.serial,strict=True)):
            assert i in (0,1) and serial in SERIAL+('AXIOM58-SWAP-0000001',)
            if data is None:
                continue
            p=root/f'test{i}.raw'
            with p.open('xb') as f:
                f.write(data)
            self.paths.append(p)
            args.extend(['-drive',f'file={p},format=raw,if=none,id=t{i},cache=writethrough',
                         '-device',f'ide-hd,drive=t{i},bus=ide.0,unit={i},serial='+serial])


@contextmanager
def run(pair,*flags,wall=False,serial=SERIAL,refused=False):
    global N
    d=Disks()
    d.wall,d.pair,d.serial=wall,pair,serial
    assert not wall or not flags
    with boot(IMAGE if wall else fixture(*flags),scratch_disk=d) as g:
        g.paths=d.paths
        g.snapshot=lambda:tuple(p.read_bytes() for p in g.paths)
        end=monotonic()+30
        while True:
            rows=g.screen()
            if rows[1].startswith('AXIOM') and (rows[6].startswith('STOPPED') or
                                              g.read(BASE+392,1)==b'\1'):
                break
            assert monotonic()<end,rows
            sleep(.02)
        if refused:
            stopped(g,'Shared drive')
        else:
            assert 'SEED 59' in rows[1] and not rows[6].startswith('STOPPED'),rows
        yield g
    N+=1


def check(g,i,label,second=None,timeout=10):
    labels=['']*4
    labels[i]=label
    ready(g,labels,second,timeout)
    assert label in g.screen()[8+i]


def demo():
    original=all_pending()
    final=apply(original,0,record(0,1,job(0,3,1010)))
    with run(original) as g:
        check(g,0,'PAUSED')
        g.type('ag')
        check(g,0,'DONE',1010)
        verify(g,final)
        assert states(g)[0][5]==1
        clean(g)
        final=g.snapshot()
        print('job complete')
    stale=original[0],final[1]
    with run(stale) as g:
        check(g,0,'CHECK DISK')
        g.type('an1230dcg')
        check(g,0,'CHECK DISK',1010)
        assert not any(x[5] for x in states(g))
        verify(g,stale)
        print('old queue blocked')
    with run(original) as g:
        g.type('ag')
        check(g,0,'DONE',1010)
        verify(g,final)
        assert states(g)[0][5]==1
        print('joint rollback repeated with fresh arm')


def examples(i):
    a=fresh()
    p=apply(a,i,record(i,1,job(i,1,1010)))
    d=apply(p,i,record(i,1,job(i,3,1010)))
    c=apply(p,i,record(i,1,job(i,2,1010)))
    new=apply(d,i,record(i,2,job(i,1,1012,'3102'),job(i,3,1010)))
    end=apply(new,i,record(i,2,job(i,3,1012,'3102'),job(i,3,1010)))
    return a,p,d,c,new,end


def block(g,i,data):
    check(g,i,'CHECK DISK')
    command(g,i,'n1230dacg')
    check(g,i,'CHECK DISK',1010)
    assert not any(x[5] for x in states(g))
    verify(g,data)
    clean(g)


def matrix():
    labels=['EMPTY','PAUSED','DONE','CANCELLED','PAUSED','DONE']
    for a,b in product(range(6),repeat=2):
        i=(a*6+b)%4
        versions=examples(i)
        disks=versions[a][0],versions[b][1]
        with run(disks) as g:
            if a!=b:
                block(g,i,disks)
            else:
                check(g,i,labels[a])
                g.key('g')
                check(g,i,labels[a],1010)
                assert not any(row[5] for row in states(g))
                verify(g,disks)
            print('matrix',i,a,b,'match' if a==b else 'blocked')


def cuts():
    for i,stage in product(SLOTS,(1,2,3)):
        a,p,d,c,new,end=examples(i)
        initial=(a,p,p,d)[i]
        kind=(1,2,3,1)[i]
        key=('0123d','c','ag','n3102d')[i]
        rec=record(i,1,job(i,kind,1010))
        if i==0:
            rec=record(i,1,job(i,1,1012))
        if i==3:
            rec=record(i,2,job(i,1,1012,'3102'),job(i,3,1010))
        expected=apply(initial,i,rec,stage)
        flag=('TEST_PROGRESS59','TEST_AFTER58=1','TEST_AFTER58=2')[stage-1]
        with run(initial,flag) as g:
            command(g,i,key)
            stopped(g)
            verify(g,expected)
            saved=g.snapshot()
        with run(saved) as g:
            if stage<3:
                block(g,i,saved)
            else:
                name=['PAUSED','CANCELLED','DONE','PAUSED'][i]
                check(g,i,name)
                g.type('gtt')
                check(g,i,name,1012)
                assert not any(x[5] for x in states(g))
                verify(g,saved)
            print('cut',i,stage)
    initial=all_pending()
    with run(initial,'TEST_CLAIM59') as g:
        g.type('ag')
        stopped(g)
        verify(g,mark(initial,0))
        saved=g.snapshot()
    with run(saved) as g:
        block(g,0,saved)
        g.type('wa')
        check(g,1,'DONE')
        assert states(g)[1][5]==1 and states(g)[0][5]==0
        verify(g,apply(saved,1,record(1,1,job(1,3,1010))))
        print('claim cut, peer completed')


def failures():
    initial=all_pending()
    for phase,flag in product((6,7),('TEST_SPIN56','TEST_MEM56','TEST_CRASH56')):
        expected=mark(initial,0)
        with run(initial,'TEST_LANE56=0','TEST_PHASE56='+str(phase),flag) as g:
            g.type('ag')
            check(g,0,'CHECK DISK',1010)
            assert states(g)[0][5]==1 and states(g)[0][7]=={
                'TEST_SPIN56':40,'TEST_MEM56':14,'TEST_CRASH56':6}[flag]
            verify(g,expected)
            clean(g)
            saved=g.snapshot()
        with run(saved) as g:
            block(g,0,expected)
        print('failed worker',phase,flag)
    for flag in ('TEST_LATE59','TEST_REDIRECT59','TEST_BAD_CLAIM59'):
        with run(initial,flag) as g:
            g.type('ag')
            check(g,0,'CHECK DISK')
            assert not any(x[5] for x in states(g))
            verify(g,mark(initial,0) if flag=='TEST_LATE59' else initial)
            clean(g)
            print('before worker',flag)


def changes():
    data=all_pending()
    new=apply(data,0,record(0,1,job(0,3,1010)))
    for when,side in product(('before arm','after arm','in draft'),(0,1)):
        disks=new if when=='in draft' else data
        with run(disks) as g:
            if when=='after arm':
                g.key('a')
                check(g,0,'ARMED')
            if when=='in draft':
                g.type('n0123')
                g.wait(lambda r:'Replacement draft' in r[16] and '0123_' in r[16])
            updated=list(disks)
            updated[side]=(data if when=='in draft' else new)[side]
            start=512 if side==0 else 17*512
            end=start+(1536 if side==0 else 512)
            with g.paths[side].open('r+b') as f:
                f.seek(start)
                f.write(updated[side][start:end])
            g.key({'before arm':'a','after arm':'g','in draft':'d'}[when])
            check(g,0,'CHECK DISK')
            assert not any(x[5] for x in states(g))
            verify(g,updated)
            print('change',when,side)
    for i in SLOTS:
        a,p,d,c,new2,end=examples(i)
        with run(d,'TEST_REDIRECT59') as g:
            command(g,i,'n0123d')
            check(g,i,'CHECK DISK')
            verify(g,d)
            print('redirect',i)


def devices():
    data=all_pending()
    for side,what in product((0,1),('serial','size','marker','missing')):
        media=list(data)
        serial=list(SERIAL)
        if what=='serial':
            serial[side]='AXIOM58-SWAP-0000001'
        if what=='size':
            media[side]=media[side][:-512]
        if what=='marker':
            media[side]=b'?'+media[side][1:]
        if what=='missing':
            media[side]=None
        with run(media,serial=serial,refused=True) as g:
            verify(g,[x for x in media if x is not None])
        print('device',side,what)


def corrupt():
    data=all_pending()
    new=apply(data,0,record(0,1,job(0,3,1010)))
    for n in (1,12,16,17,20,25,27,31,32,255,511):
        k=17*512+n
        log=new[1][:k]+data[1][k:]
        pair=data[0],log
        with run(pair) as g:
            if log==data[1]:
                check(g,0,'PAUSED')
                verify(g,data)
            else:
                block(g,0,pair)
            print('mixed',n,'unchanged' if log==data[1] else 'refused')
    for i in SLOTS:
        alternate=apply(data,i,record(i,1,job(i,1,1010,'3333')))
        pair=data[0],alternate[1]
        with run(pair) as g:
            block(g,i,pair)
        print('equal version different input',i)
    wrong=apply(data,0,record(0,1,job(0,3,1010)[:12]+b'0000'))
    with run(wrong) as g:
        block(g,0,wrong)
    print('both wrong refused')


def live():
    with run(fresh(),wall=True) as g:
        g.type('0123d')
        check(g,0,'PAUSED')
        due=states(g)[0][1]
        pend=apply(fresh(),0,record(0,1,job(0,1,due)))
        verify(g,pend)
        saved=g.snapshot()
        g.key('a')
        check(g,0,'DONE',timeout=25)
        assert due<=states(g)[0][8]<=due+3
        term=apply(pend,0,record(0,1,job(0,3,due)))
        verify(g,term)
        term=g.snapshot()
        clean(g)
        g.capture('progress59-done')
        print('ordinary clock',due,states(g)[0][8])
    stale=saved[0],term[1]
    with run(stale,wall=True) as g:
        check(g,0,'CHECK DISK')
        g.type('an1230dac')
        check(g,0,'CHECK DISK')
        assert not any(x[5] for x in states(g))
        verify(g,stale)
        g.capture('progress59-blocked')
    with run(term,wall=True) as g:
        check(g,0,'DONE')
        verify(g,term)
        assert not any(x[5] for x in states(g))
        print('normal receipt restored without dispatch')


def rolling():
    data=all_pending()
    prev=[ZERO]*4
    elapsed=1000
    due=1010
    for v in range(1,4):
        if v==2:
            # A fresh fixture resets its clock to 1000, before the
            # previous save. Arming without advancing must stop.
            with run(data) as g:
                g.key('a')
                stopped(g,'Invalid clock')
                verify(g,data)
                print('regressing fixture clock refused')
        with run(data) as g:
            if elapsed>1000:
                tens,ones=divmod(elapsed-1000,10)
                g.type('g'*tens+'t'*ones)
                ready(g,['PAUSED']*4,elapsed)
            for i in SLOTS:
                check(g,i,'PAUSED')
                assert detail(g,i)==(v,prev[i],0)
                assert not states(g)[i][5]
            for i in reversed(SLOTS):
                command(g,i,'a')
                check(g,i,'ARMED')
            g.type('g'+'t'*(due-elapsed-10))
            ready(g,['DONE']*4,due)
            rows=states(g)
            assert [r[6] for r in rows]==[1,2,3,4] and all(r[5]==1 for r in rows)
            for i in SLOTS:
                done=job(i,3,due,'3102' if v>1 else None)
                data=apply(data,i,record(i,v,done,prev[i]))
                prev[i]=done
            verify(g,data)
            clean(g)
            print('round',v,[r[5] for r in rows])
            if v<3:
                elapsed=due
                due+=12
                for i in SLOTS:
                    command(g,i,'n3102d')
                    check(g,i,'PAUSED')
                    data=apply(data,i,record(i,v+1,job(i,1,due,'3102'),prev[i]))
                    verify(g,data)
            data=g.snapshot()
    with run(data) as g:
        ready(g,['DONE']*4)
        assert not any(x[5] for x in states(g))
        verify(g,data)
    initial=all_pending()
    with run(initial,'TEST_BAD_READBACK') as g:
        g.type('ag')
        check(g,0,'CHECK DISK')
        assert not any(r[5] for r in states(g))
        verify(g,mark(initial,0))
        saved=g.snapshot()
    with run(saved) as g:
        block(g,0,saved)
        print('failed claim readback prevented execution')


def suite(groups):
    for name in sys.argv[1:] or groups:
        old=N
        groups[name]()
        assert Path('build/progress59.img').read_bytes()==IMAGE
        print(name,N-old,'boots passed')
    print('total',N,sha256(IMAGE).hexdigest())


if __name__=='__main__':
    suite({f.__name__:f for f in (demo,rolling,corrupt,live,failures,changes,devices,matrix,cuts,)})
