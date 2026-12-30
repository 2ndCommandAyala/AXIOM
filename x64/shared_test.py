"""Four single-use jobs, fresh file-backed media only. No scheduler on the host."""
from contextlib import contextmanager
from functools import lru_cache
from hashlib import sha256
from itertools import permutations,product
from pathlib import Path
import subprocess
from struct import pack,unpack_from
import sys
from tempfile import TemporaryDirectory
from time import monotonic,sleep

from pair_test import boot,clean,stopped,FLAGS

assert __debug__
IMAGE=Path('build/shared.img').read_bytes()
OBS=('0123','3012','1320','2233')
SLOTS=range(4)
KEYS='qwer'
BASE=0x11a000
N=0
SERIAL='AXIOM57-POOL-0000001'
MARK=b'AXIOM57 POOL DISPOSABLE QEMU ONLY'.ljust(512,b'\0')
TAIL=bytes(range(256))*(2*(2048-17))
EMPTY=bytes(2048)


def answer(obs):
    return ''.join('3' if int(d) in (1,2) else '2' if d=='0' else '0' for d in obs).encode()


def slot(i,due=1010,end=0,*,obs=None,wrong=False):
    assert i in SLOTS and end in (0,2,3)
    obs=obs or OBS[i]
    def record(kind):
        result=(b'0000' if wrong else answer(obs)) if kind==3 else b''
        raw=pack('<8sBB2xI4s4s',b'AX57SLOT',i,kind,due,bytes(map(int,obs)),result)
        raw=raw.ljust(512,b'\0')
        return raw+bytes(255-b for b in raw)
    return record(1)+(record(end) if end else bytes(1024))


def drive(slots):
    assert len(slots)==4 and all(len(s)==2048 for s in slots)
    return MARK+b''.join(slots)+TAIL


def pending():
    return [slot(i) for i in SLOTS]


@lru_cache(None)
def fixture(*flags):
    with TemporaryDirectory() as d:
        path=Path(d)/'test.img'
        subprocess.run(['nasm',*FLAGS,'-DSHARED_LAB=1','-DTEST_PAIR56=1',
                        *['-D'+f for f in flags],'-f','bin','-Werror','-w-reloc-abs-word',
                        '-o',path,'x64/boot.asm'],check=True)
        return path.read_bytes()


class Volume:
    def attach(self,root,args):
        assert args[args.index('-serial')+1]==args[args.index('-nic')+1]=='none'
        if not self.wall:
            args.extend(['-icount','shift=3,align=off,sleep=off'])
        args.extend(['-rtc','base=2028-02-29T23:59:55,clock=vm'])
        self.path=root/'volume.raw'
        with self.path.open('xb') as f:
            f.write(self.media)
        assert self.serial in (SERIAL,'AXIOM56-LEFT-0000001')
        args.extend(['-drive',f'file={self.path},format=raw,if=none,id=pool,cache=writethrough',
                     '-device','ide-hd,drive=pool,bus=ide.0,unit=0,serial='+self.serial])


@contextmanager
def session(data,*flags,wall=False,serial=SERIAL,refused=False):
    global N
    v=Volume()
    v.media,v.wall,v.serial=data,wall,serial
    assert not wall or not flags
    with boot(IMAGE if wall else fixture(*flags),scratch_disk=v) as g:
        g.file=v.path
        expiry=monotonic()+30
        while True:
            rows=g.screen()
            if rows[1].startswith('AXIOM') and (rows[6].startswith('STOPPED') or
                                              g.read(BASE+392,1)==b'\1'):
                break
            assert monotonic()<expiry,rows
            sleep(.02)
        if refused:
            stopped(g,'Shared drive')
        else:
            assert 'SEED 57' in rows[1] and not rows[6].startswith('STOPPED'),rows
        yield g
    N+=1


def states(g):
    b=g.read(BASE,256)
    return [unpack_from('<II4s4sBBBBIB',b,i*64) for i in SLOTS]


def unchanged(g,data):
    actual=g.file.read_bytes()
    if data!=actual:
        at=next(k for k in range(min(len(data),len(actual))) if data[k]!=actual[k])
        raise AssertionError((at,at//512,actual[at:at+18],data[at:at+18],states(g)))


def ready(g,labels,second=None,timeout=12):
    limit=monotonic()+timeout
    while True:
        rows=g.screen()
        if all(label in rows[i+8] for i,label in enumerate(labels)):
            # Observe a settled display, not an intermediate worker handoff.
            mem=g.read(BASE,0x910)
            if mem[392] and mem[0x900] and (second is None or unpack_from('<I',mem,388)[0]==second):
                return rows
        assert not rows[6].startswith('STOPPED') and monotonic()<limit,(labels,rows[6:],states(g))
        sleep(.01)


def command(g,i,keys):
    g.type(KEYS[i]+keys)


def matrix(offsets,actions=('a',)*4):
    now=1010
    times=[now-x for x in offsets]
    # Reference: sort all qualified jobs, independent of guest selection loop.
    expected=sorted([i for i in SLOTS if actions[i]=='a' and times[i]<=now<=times[i]+3],
                    key=lambda j:(times[j],j))
    slots=[slot(i,times[i]) for i in SLOTS]
    with session(drive(slots)) as g:
        ready(g,['PAUSED']*4)
        for i in reversed(SLOTS):
            command(g,i,actions[i])
        labels=[{'':'PAUSED','a':'ARMED','ap':'PAUSED','c':'CANCELLED'}[a] for a in actions]
        ready(g,labels)
        for i,a in enumerate(actions):
            if a=='c':
                slots[i]=slot(i,times[i],2)
        unchanged(g,drive(slots))
        for i in SLOTS:
            if i in expected:
                slots[i]=slot(i,times[i],3)
                labels[i]='DONE'
            elif actions[i]=='a' and times[i]+3<now:
                labels[i]='EXPIRED'
        g.key('g')
        ready(g,labels,now)
        results=states(g)
        seq=sorted((row[6],i) for i,row in enumerate(results) if row[5])
        assert seq==list(enumerate(expected,1)),(results,seq,expected)
        for i,r in enumerate(results):
            assert r[1]==times[i] and r[2]==bytes(map(int,OBS[i]))
            if i in expected:
                assert r[3]==answer(OBS[i]) and r[5:]==(1,expected.index(i)+1,32,now,7),r
            else:
                assert not any(r[3]) and not any(r[5:]),r
        assert g.read(BASE+385,1)==bytes([len(expected)])
        unchanged(g,drive(slots))
        clean(g)
        print('matched',','.join(map(str,offsets)),','.join(a or '-' for a in actions),
              ''.join(str(i+1) for _,i in seq))
    return len(expected)


# Densely rank offsets. Each ordered partition occurs exactly once.
ORDERS=[p for p in product(SLOTS,repeat=4) if set(p)==set(range(max(p)+1))]
assert len(ORDERS)==len(set(ORDERS))==75


def orders(part):
    assert sum(matrix(p) for p in ORDERS[part::5])==60


def boundary():
    assert sum(matrix(p) for p in permutations((-1,0,3,4)))==48


def controls():
    assert sum(matrix((0,0,0,0),a) for a in permutations(('','a','ap','c')))==24


def remaining(g,index,label,slots):
    # Only the other slots are authorized after this boot.
    labels=['PAUSED']*4
    labels[index]=label
    ready(g,labels)
    assert not any(x[5] for x in states(g))
    unchanged(g,drive(slots))
    for j in reversed(SLOTS):
        if j!=index:
            command(g,j,'a')
            labels[j]='ARMED'
    ready(g,labels)
    g.key('g')
    for j in SLOTS:
        if j!=index:
            labels[j]='DONE'
            slots[j]=slot(j,end=3)
    ready(g,labels,1010)
    unchanged(g,drive(slots))
    assert [x[5] for x in states(g)]==[int(i!=index) for i in SLOTS]
    clean(g)


def cuts(first):
    for i,op,sealed in product(range(first,first+2),('input','cancel','result'),(False,True)):
        slots=pending()
        if op=='input':
            slots[i]=EMPTY
        sector=4*i+(1 if op=='input' else 3)+int(sealed)
        with session(drive(slots),'TEST_CUT56='+str(sector)) as g:
            command(g,i,{'input':OBS[i]+'d','result':'ag','cancel':'c'}[op])
            stopped(g)
            complete=slot(i,1012 if op=='input' else 1010,
                          {'input':0,'result':3,'cancel':2}[op])
            edge=(sector-i*4)*512
            slots[i]=complete[:edge]+slots[i][edge:]
            unchanged(g,drive(slots))
            saved=g.file.read_bytes()
        label=({'input':'PAUSED','result':'DONE','cancel':'CANCELLED'}[op]
               if sealed else 'CHECK DISK')
        with session(saved) as g:
            remaining(g,i,label,slots)
            print('cut',i+1,op,sector,label,'three completed')


def cuts0():
    cuts(0)


def cuts1():
    cuts(2)


def replace(g,offset,data):
    # Simulate substitution BETWEEN operations only, on our disposable file.
    with g.file.open('r+b') as f:
        f.seek(offset)
        f.write(data)


def broken():
    for i,kind in product(SLOTS,('swap','orphan','seal','answer','stale')):
        slots=pending()
        if kind=='swap':
            slots[i]=slots[(i+1)%4]
        if kind=='orphan':
            slots[i]=bytes(1024)+slot(i,end=2)[1024:]
        if kind=='seal':
            slots[i]=slots[i][:1023]+b'\1'+slots[i][1024:]
        if kind=='answer':
            slots[i]=slot(i,end=3,wrong=True)
        with session(drive(slots)) as g:
            if kind=='stale':
                command(g,i,'a')
                labels=['PAUSED']*4
                labels[i]='ARMED'
                ready(g,labels)
                slots[i]=slot(i,obs='1111')
                replace(g,512+2048*i,slots[i])
                command(g,i,'c')
            remaining(g,i,'CHECK DISK',slots)
            command(g,i,'ac1111d')
            g.key('t')
            labels=['DONE']*4
            labels[i]='CHECK DISK'
            ready(g,labels,1011)
            unchanged(g,drive(slots))
            print('quarantined',i+1,kind)


def redirects():
    # Attempt writes one slot farther: slots 1..3 target neighbors, slot
    # 4 the patterned guard. A redirected seal leaves the initial payload.
    for i,mode in product(SLOTS,('input','end','seal','identity')):
        slots=pending()
        if mode=='input':
            slots[i]=EMPTY
        flag={'input':'TEST_REDIRECT57=4','end':'TEST_REDIRECT57=4',
              'seal':'TEST_REDIRECT_SEAL57=4','identity':'TEST_ROW57'}[mode]
        with session(drive(slots),flag) as g:
            command(g,i,OBS[i]+'d' if mode=='input' else 'c')
            labels=['PAUSED']*4
            labels[i]='CHECK DISK'
            ready(g,labels)
            if mode=='seal':
                slots[i]=slot(i,end=2)[:1536]+bytes(512)
            unchanged(g,drive(slots))
            assert not any(s[5] for s in states(g))
            print('write refused',i+1,mode)


def media():
    original=drive(pending())
    for fault in ('serial','size','marker','old'):
        raw=original
        serial=SERIAL
        if fault=='serial':
            serial='AXIOM56-LEFT-0000001'
        if fault=='size':
            raw=raw[:-512]
        if fault=='marker':
            raw=raw[:511]+b'X'+raw[512:]
        if fault=='old':
            raw=raw.replace(b'AXIOM57 POOL',b'AXIOM56 LEFT')
        with session(raw,serial=serial,refused=True) as g:
            unchanged(g,raw)
            print('refused shared drive',fault)
    for fault in ('hot','clock','stop'):
        with session(original) as g:
            g.type('qawaeara')
            ready(g,['ARMED']*4)
            raw=original
            if fault=='hot':
                replace(g,0,b'!')
                raw=b'!'+raw[1:]
            g.key({'hot':'g','clock':'b','stop':'f10'}[fault])
            stopped(g,{'hot':'Shared drive','clock':'clock','stop':'STOPPED'}[fault])
            unchanged(g,raw)
            print('shared stop',fault)


def faults():
    for i,phase,mode in product(SLOTS,(6,7),('spin','access')):
        flags=('TEST_LANE56='+str(i),'TEST_PHASE56='+str(phase),
               'TEST_SPIN56' if mode=='spin' else 'TEST_MEM56')
        slots=pending()
        slots[i]=slot(i,1009)     # earlier than all three neighbors
        with session(drive(slots),*flags) as g:
            g.type('raeawaqa')
            ready(g,['ARMED']*4)
            g.key('g')
            labels=['DONE']*4
            labels[i]='FAILED'
            ready(g,labels,1010)
            s=states(g)
            assert s[i][5:]==(1,1,40 if mode=='spin' else 14,1010,phase)
            assert not any(s[i][3])
            assert [s[j][6] for j in SLOTS if j!=i]==[2,3,4]
            for j in SLOTS:
                if i!=j:
                    slots[j]=slot(j,end=3)
            unchanged(g,drive(slots))
            clean(g)
            print('isolated',i+1,phase,mode)
    for i in SLOTS:
        with session(drive(pending()),'TEST_LANE56='+str(i),'TEST_SHARED56') as g:
            g.type('raeawaqa')
            ready(g,['ARMED']*4)
            g.key('g')
            labels=['DONE']*4
            labels[i]='FAILED'
            ready(g,labels,1010)
            assert states(g)[i][5:]==(1,i+1,32,1010,7)
            unchanged(g,drive([slot(j,end=0 if j==i else 3) for j in SLOTS]))
            clean(g)
            print('both wrong rejected',i+1)


def full(g,labels):
    rows=ready(g,labels)
    assert rows[16].startswith('FULL')
    before=g.file.read_bytes()
    original=states(g)
    for i in SLOTS:
        command(g,i,'0000d')
    g.key('q')
    g.wait(lambda r:r[8].startswith('>'))
    ready(g,labels)
    assert original==states(g)
    unchanged(g,before)


def keyboard():
    initial=drive([EMPTY]*4)
    with session(initial) as g:
        ready(g,['EMPTY']*4)
        # Four independent incomplete drafts. Completing one cannot
        # convert the other drafts to jobs.
        for i in SLOTS:
            command(g,i,OBS[i][:2])
        rows=ready(g,['EMPTY']*4)
        assert all(OBS[i][:2] in rows[8+i] for i in SLOTS)
        unchanged(g,initial)
        slots=[EMPTY]*4
        labels=['EMPTY']*4
        for i in (2,0,3,1):
            command(g,i,OBS[i][2:]+'d')
            slots[i]=slot(i,1012)
            labels[i]='PAUSED'
            ready(g,labels)
            unchanged(g,drive(slots))
        full(g,labels)
        g.type('raeawacqa')
        ready(g,['ARMED','CANCELLED','ARMED','ARMED'])
        slots[1]=slot(1,1012,2)
        unchanged(g,drive(slots))
        saved=g.file.read_bytes()
        g.key('f10')
        stopped(g)
        unchanged(g,saved)
    with session(saved) as g:
        labels=['PAUSED','CANCELLED','PAUSED','PAUSED']
        full(g,labels)
        g.type('gtt')
        ready(g,labels,1012)
        assert not any(s[5] for s in states(g))
        unchanged(g,saved)
        for i in (0,2,3):
            command(g,i,'a')
            labels[i]='DONE'
            ready(g,labels)
            slots[i]=slot(i,1012,3)
            unchanged(g,drive(slots))
        full(g,labels)
        clean(g)
        saved=g.file.read_bytes()
    with session(saved) as g:
        full(g,labels)
        g.type('qawaearagtt')
        ready(g,labels,1012)
        assert not any(s[5] for s in states(g))
        unchanged(g,saved)
        print('full, cold permission reset and terminal replay passed')


def live():
    # Ordinary clock only. An isolated local keyboard draft and two
    # scheduled reviews coexist with a permanent cancellation.
    with session(drive([EMPTY]*4),wall=True) as g:
        labels=['EMPTY']*4
        ready(g,labels)
        slots=[EMPTY]*4
        for i in SLOTS:
            command(g,i,OBS[i]+'d')
            labels[i]='PAUSED'
            ready(g,labels)
            due=states(g)[i][1]
            slots[i]=slot(i,due)
            unchanged(g,drive(slots))
        full(g,labels)
        g.type('wcraqa')
        ready(g,['ARMED','CANCELLED','PAUSED','ARMED'])
        due=[s[1] for s in states(g)]
        slots[1]=slot(1,due[1],2)
        unchanged(g,drive(slots))
        g.capture('shared57-before')
        labels=['DONE','CANCELLED','PAUSED','DONE']
        ready(g,labels,timeout=25)
        for i in (0,3):
            slots[i]=slot(i,due[i],3)
        unchanged(g,drive(slots))
        s=states(g)
        assert [r[5] for r in s]==[1,0,0,1]
        assert all(due[i]<=s[i][8]<=due[i]+3 for i in (0,3))
        assert [s[i][6] for i in sorted([0,3],key=lambda i:due[i])]==[1,2]
        clean(g)
        g.capture('shared57-after')
        print('ordinary RTC',[(x[1],x[8]) for x in s])
        saved=g.file.read_bytes()
    with session(saved,wall=True) as g:
        ready(g,labels)
        assert not any(s[5] for s in states(g))
        unchanged(g,saved)
        clean(g)
        print('ordinary cold replay, no dispatch')


if __name__=='__main__':
    groups={f'orders{i}':(lambda n=i:orders(n)) for i in range(5)}
    groups.update({fn.__name__:fn for fn in
                   (boundary,controls,redirects,media,broken,cuts0,cuts1,faults,keyboard,live)})
    for name in sys.argv[1:] or groups:
        old=N
        groups[name]()
        assert Path('build/shared.img').read_bytes()==IMAGE
        print(name,N-old,'boots passed')
    print('total',N,sha256(IMAGE).hexdigest())
