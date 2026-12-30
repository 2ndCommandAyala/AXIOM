"""Seed 63: controlled fictional fixtures only, no real devices or network."""
from contextlib import contextmanager
from dataclasses import dataclass,replace
from functools import lru_cache
from hashlib import sha256
from itertools import permutations,product
from pathlib import Path
import subprocess
from struct import pack,unpack
import sys
from tempfile import TemporaryDirectory
from time import monotonic,sleep

from desk_test import boot

assert __debug__
IMAGE=Path('build/workspace.img').read_bytes()
FLAGS=next(l.split(':=')[1].split() for l in Path('Makefile').read_text().splitlines()
           if l.startswith('WS63_FLAGS :='))
NAMES=('ATLAS','BIRCH')
SERIAL=tuple(f'AXIOM63-VIEW-{i:07d}' for i in (1,2))
STATE=0x100800
N=0


@dataclass(frozen=True)
class Example:
    desk:int
    rev:int
    note:str
    rows:tuple

    def disk(self):
        body=pack('<8sBBHB3x64s',b'AX63COPY',self.desk,0,self.rev,len(self.note),self.note.encode())
        for number,due,pending,text in self.rows:
            body+=pack('<BBHB43s',number,1 if pending else 2,due,len(text),text.encode())
        header=SERIAL[self.desk-1].encode().ljust(512,b'\0')
        body=body.ljust(512,b'\0')
        return (header+body+bytes(b^255 for b in body)).ljust(1048576,b'\xad')

    def next(self):
        return min(((t,i) for i,t,on,_ in self.rows if on),default=(0,0))[1]


A=Example(1,7,'Blue atlas: file the sketches with the sky maps.',
     ((4,9,1,'Index the star charts'),(9,2,0,'Label the lens case'),
      (6,5,1,'Sort the moon sketches'),(3,5,1,'Check the north index')))
B=Example(2,12,'Birch album: keep the ink swatches flat.',
     ((4,2,1,'List the fern prints'),(9,4,1,'Sort the paper sizes'),
      (6,1,0,'Press the sample leaves'),(3,3,1,'Mark the green tabs')))
BASE=(A.disk(),B.disk())


class Drives:
    def attach(self,root,args):
        self.paths={}
        if not self.wall:
            args.extend(['-icount',f'shift={self.shift},align=off,sleep=off'])
        assert args[args.index('-nic')+1]==args[args.index('-serial')+1]=='none'
        for i,data in enumerate(self.disks):
            if data is None:
                continue
            name=root/f'fiction{i}.raw'
            with name.open('xb') as f:
                f.write(data)
            name.chmod(0o400)
            self.paths[i]=name
            args.extend(['-drive',f'file={name},format=raw,if=none,id=w{i},snapshot=on',
                         '-device',f'ide-hd,drive=w{i},bus=ide.0,unit={i},serial='+self.serial[i]])


@lru_cache(None)
def fixture(flag):
    with TemporaryDirectory() as d:
        dest=Path(d)/'fault.img'
        subprocess.run(['nasm',*FLAGS,'-D'+flag,'-f','bin','-Werror','-w-reloc-abs-word',
                        '-o',dest,'x64/boot.asm'],check=True)
        return dest.read_bytes()


def stats(g):
    items=g.call('query-blockstats')
    assert all(i['stats']['wr_operations']==i['stats']['wr_bytes']==0 for i in items)
    return {i['device']:i['stats']['rd_bytes'] for i in items if i.get('device','').startswith('w')}


def check(g,title,desk=None,first=False):
    if first:
        deadline=monotonic()+35
        while g.read(STATE,4)!=pack('<I',1):
            if monotonic()>deadline:
                raise AssertionError((g.screen()[:10],regs(g)[:650]))
            sleep(.07)
    def ready(rows):
        return rows[5].startswith(title) and (('HLT=1' in regs(g)) if title=='STOPPED'
            else g.read(STATE,4)==pack('<I',1))
    first_frame=g.wait(ready)
    # The header may be visible before the workspace name. Do not
    # use pixels captured before the supervisor's ready store.
    r=g.screen()
    if first_frame!=r:
        print('pre-ready frame',title,repr(first_frame[7]),'finished',repr(r[7]))
    assert r[1].endswith('SEED 63') and r[5].startswith(title),r
    if desk:
        assert r[7].startswith(NAMES[desk-1]),r
    return r


def regs(g):
    return g.call('human-monitor-command',**{'command-line':'info registers'})


def cleared(g):
    for a in (0x110000,0x112000,0x114000,0x115000):
        assert g.read(a,4096)==bytes(4096),hex(a)
    leaves=unpack('<512Q',g.read(0x4000,4096))
    assert not any(v&4 for v in leaves) and leaves[272]==leaves[274]==0
    assert not any(g.read(STATE+4,8))
    assert not any(g.read(0x100100+56,8))


@contextmanager
def trial(disks=BASE,*,wall=False,flag=None,serial=SERIAL):
    global N
    d=Drives()
    d.disks,d.wall,d.serial=disks,wall,serial
    d.shift=0 if flag=='TEST_PLAN63=9' else 3
    with boot(fixture(flag) if flag else IMAGE,scratch_disk=d) as g:
        check(g,'LOCKED',first=True)
        cleared(g)
        assert not any(g.read(STATE+12,4))
        assert set(stats(g))=={f'w{i}' for i in d.paths}
        yield g
        stats(g)
        for i,path in d.paths.items():
            assert path.read_bytes()==disks[i]
    N+=1


def prompt(g,n,action):
    g.key(str(n))
    check(g,'SELECTED',n)
    g.key(action)
    check(g,'CONFIRM',n)


def evaluate(g,m,action):
    before=stats(g)
    n=m.desk
    prompt(g,n,action)
    assert stats(g)==before
    prior=int.from_bytes(g.read(STATE+12,4),'little')
    g.key('y')
    r=check(g,'VIEW ONLY' if action=='n' else 'PROPOSAL ONLY',n)
    after=stats(g)
    for k,v in before.items():
        assert after[k]-v==(1536 if k==f'w{n-1}' else 0),(before,after)
    assert int.from_bytes(g.read(STATE+12,4),'little')==prior+(action=='p')
    if action=='n':
        assert r[7].endswith(' '+str(m.rev)) and r[9]==m.note
        for row,(i,t,on,text) in zip(r[14:18],m.rows,strict=True):
            assert row.split()==[str(i),'OPEN' if on else 'DONE',str(t),*text.split()]
    else:
        expected=m.next()
        assert r[10].split()==(['Earliest','open','task','ID:',str(expected)]
                              if expected else ['No','open','tasks.'])
        assert not any(t in ' '.join(r) for t in [m.note]+[v[-1] for v in m.rows])
        assert g.read(0x100e01,1)==b'\3' and g.read(0x100e0c,1)==b' '
    cleared(g)
    return r


def basic():
    with trial(wall=True) as g:
        for m in (A,B,A):
            for purpose in 'np':
                r=evaluate(g,m,purpose)
                print(r[7],r[9] or r[10],stats(g))
                if m==A and purpose=='n': g.capture('workspace63-atlas')
                if m==B and purpose=='p': g.capture('workspace63-birch')


def matrix(part=None):
    # Each ordered queue is checked under each pending mask. Two independent
    # snapshots per cold boot, neither preselected by the host or by firmware.
    count=0
    summary=[]
    ids=(1,255,4,19)
    for index,order in enumerate(permutations(range(4))):
        if part is not None and index//4!=part:
            continue
        for low in range(8):
            cases=[]
            for desk,mask in [(1,low),(2,low+8)]:
                rows=tuple((ids[i],(65535,1,1,500)[i],mask>>i&1,f'Index card {i}')
                           for i in order)
                cases.append(Example(desk,mask+1,f'Paper model {count+desk}',rows))
            with trial(tuple(m.disk() for m in cases),wall=True) as g:
                for m in cases:
                    evaluate(g,m,'p')
                    summary.append(m.next())
                    count+=1
        print('ordered',order,count)
    assert (count,summary.count(0))==((384,24) if part is None else (64,4))
    print('matched',count,'proposals, including',summary.count(0),'empty queues',sha256(bytes(summary)).hexdigest())


def intercept(g,m):
    # Freeze QEMU, not the guest timer, for inspection only. Continue
    # the same task and require an actual IRQ0 exit after resumption.
    end=monotonic()+4
    while g.read(STATE+12,4)==bytes(4):
        assert monotonic()<end
    while True:
        g.call('stop')
        r=regs(g)
        if 'CPL=3' in r:
            break
        g.call('cont')
        assert monotonic()<end and 'HLT=1' not in r,r[:480]
    try:
        print('worker',next(line for line in r.splitlines() if 'CPL=3' in line))
        pages=unpack('<512Q',g.read(0x4000,4096))
        assert [i for i,x in enumerate(pages) if x&5==5]==[272,274,276]
        for i,bits,nx in ((272,5,0),(274,7,1),(276,5,1)):
            assert pages[i]&7==bits and pages[i]>>63==nx
            assert (pages[i]>>12)&0xfffff==i
        assert not pages[277]&4
        for top in (0x1000,0x2000,0x3000):
            assert g.read(top,1)[0]&7==7
        expected=b''.join(pack('<BHx',num,due) for num,due,on,_ in m.rows if on)
        raw=g.read(0x114000,4096)
        assert raw==expected.ljust(4096,b'\0')
        assert g.read(0x115000,4096)==bytes(4096)
        assert g.read(0x112000,4096)==bytes(4096)
        assert not any(m.note.encode() in g.read(a,4096) for a in (0x110000,0xb8000))
        print('projection',raw[:16].hex(),'no raw or stack data')
    finally:
        g.call('cont')


def isolated():
    # Expected original vector, clock disposition; acceptance requires
    # both an on-time vector 32 and the independently selected ID.
    faults=((9,40,4),(1,14,6),(2,14,6),(3,14,6),(4,14,6),
            (5,13,6),(6,13,6),(7,14,6),(8,32,3),(10,14,6),
            ('TEST_CLOCK_LATE=0',32,5),('TEST_ARM_A=1',0,1))
    for k,vector,state in faults:
        flag='TEST_PLAN63='+str(k) if isinstance(k,int) else k
        with trial(flag=flag) as g:
            prompt(g,1,'p')
            g.key('y')
            if k==9:
                intercept(g,A)
            rows=check(g,'STOPPED')
            assert 'No proposal' in rows[5] and not any(A.note in t for t in rows)
            trace=g.read(0x100e00,16)
            assert (trace[12],trace[1])==(vector,state),(k,trace.hex())
            if vector:
                v,err,ip,cs=unpack('<4Q',g.read(0x100100,32))
                assert v==vector and cs==0x33 and 0x110000<=ip<0x111000 or (
                    k==3 and cs==0x33 and ip==0x114000 and v==14)
                if v==14:
                    addr,code={1:(0x115000,5),2:(0x114000,7),3:(0x114000,21),
                               4:(0x100808,5),7:(0xb8000,7),10:(0x116000,4)}[k]
                    assert int.from_bytes(g.read(0x100150,8),'little')==addr and err==code,(k,err)
            cleared(g)
            g.type('2ny')
            assert rows==g.screen() and int.from_bytes(g.read(STATE+12,4),'little')==1
            print(flag,vector,state,'stopped')


def recovery():
    # A cloned fixture is a synthetic backup, never a current live profile.
    with trial() as g:
        before=stats(g)
        for keys in ('y','p','y','1y'):
            g.type(keys)
            check(g,'LOCKED')
            assert stats(g)==before
        prompt(g,1,'n')
        g.key('esc')
        check(g,'LOCKED')
        prompt(g,2,'p')
        g.key('1')
        check(g,'SELECTED',1)
        g.key('y')
        check(g,'LOCKED')
        g.key('1')
        check(g,'SELECTED',1)
        g.key('p+y')
        check(g,'LOCKED')
        assert stats(g)==before
        prompt(g,1,'p')
        saved=tuple(bytes(bytearray(d)) for d in BASE)
    # A pending confirmation in the old VM must not be accepted after restart.
    with trial(saved) as g:
        before=stats(g)
        g.key('y')
        check(g,'LOCKED')
        assert stats(g)==before
        shown=evaluate(g,A,'n')
        g.key('2')
        screen=check(g,'SELECTED',2)
        assert A.note not in str(screen)
        g.key('esc')
        check(g,'LOCKED')
        selected=evaluate(g,B,'p')
        after=stats(g)
        g.key('y')
        check(g,'LOCKED')
        assert stats(g)==after
    with trial(saved) as g:
        assert evaluate(g,A,'n')==shown
        assert evaluate(g,B,'p')==selected
        evaluate(g,A,'n')
        g.key('f10')
        stop=check(g,'STOPPED')
        assert A.note not in str(stop)
        g.type('2ny')
        assert g.screen()==stop
        cleared(g)
    older=replace(A,rev=4,note='Archive: earlier draft with fewer pages.')
    with trial((older.disk(),B.disk())) as g:
        evaluate(g,older,'n')
        print('negative control: complete older copy opened')
    changed=replace(A,rev=65535,note='!'+('x'*59),
                    rows=tuple((i,t,o,'a'*41) for i,t,o,_ in A.rows))
    with trial((changed.disk(),B.disk())) as g:
        assert evaluate(g,changed,'p')[10].endswith(' 3')
        evaluate(g,changed,'n')
    for files,good in [((A.disk(),None),A),((None,B.disk()),B),
                       ((A.disk(),bytes(1048576)),A),((bytes(1048576),B.disk()),B)]:
        with trial(files) as g:
            evaluate(g,good,'p')
            evaluate(g,good,'n')
    print('restored view and proposal, no carried confirmation; independent missing or bad peer')


def corrupt(pos,value):
    raw=bytearray(BASE[0])
    raw[512+pos]=value
    raw[1024+pos]=value^255
    return bytes(raw)


def invalid():
    # All payload mutations below except the two seal controls have
    # consistent complements. They must still fail structural admission.
    src=BASE[0]
    wrong=[('absent',None),('capacity',src[:-512]),('role',BASE[1]),
           ('marker',b'Z'+src[1:]),('unsealed',src[:1024]+bytes(512)+src[1536:]),
           ('torn',src[:1222]+bytes([src[1222]^1])+src[1223:])]
    for pos,value in [(0,0),(8,2),(9,1),(10,0),(12,0),(12,61),(13,1),(16,0),
                      (17,27),(79,88),(80,0),(81,3),(82,0),(84,0),(84,42),(85,127),
                      (127,1),(128,4),(225,0),(271,9),(272,1),(511,1)]:
        assert src[512+pos]!=value
        wrong.append((f'payload-{pos}-{value}',corrupt(pos,value)))
    wrong.append(('serial',src))
    for name,data in wrong:
        pair=(data,BASE[1])
        with trial(pair,wall=True,serial=SERIAL[::-1] if name=='serial' else SERIAL) as g:
            for action in 'np':
                prompt(g,1,action)
                g.key('y')
                r=check(g,'REFUSED')
                assert all(m.note not in str(r) for m in (A,B))
                assert g.read(STATE+12,4)==bytes(4)
                cleared(g)
            print('refused',name)
    print(len(wrong),'invalid snapshots denied for both purposes')


def suite(groups):
    for case in groups:
        was=N
        case()
        print(case.__name__,N-was,'boots passed',flush=True)
    assert IMAGE==Path('build/workspace.img').read_bytes()
    print('total',N,'SHA256',sha256(IMAGE).hexdigest())


if __name__=='__main__':
    tests={f.__name__:f for f in (basic,matrix,isolated,recovery,invalid)}
    def chunk(i):
        def execute():
            matrix(i)
        execute.__name__='matrix-'+str(i)
        return execute
    if len(sys.argv)>1:
        tests.update({'matrix-'+str(i):chunk(i) for i in range(6)})
    suite([tests[name] for name in sys.argv[1:]] or tests.values())
