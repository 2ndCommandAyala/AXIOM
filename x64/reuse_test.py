"""Reusable reviews: an independent sector model, only new disposable files."""
from contextlib import contextmanager
from functools import lru_cache
from hashlib import sha256
from itertools import product
from pathlib import Path
from struct import pack,unpack_from
import subprocess
import sys
from tempfile import TemporaryDirectory
from time import sleep,monotonic

from shared_test import (BASE,OBS,KEYS,FLAGS,SLOTS,boot,clean,ready,states,
                         unchanged,command,stopped,replace)

assert __debug__
IMAGE=Path('build/reuse.img').read_bytes()
N=0
SERIAL='AXIOM58-SWAP-0000001'
MARK=b'AXIOM58 SWAP DISPOSABLE QEMU ONLY'.ljust(512,b'\0')
GUARD=bytes(range(256))*2
EMPTY=bytes(1536)+GUARD
ZERO=bytes(16)
DRAFT=('3102','1203','0033','2121')


def job(i,kind=3,due=1000,obs=None):
    raw=bytes(map(int,obs or OBS[i]))
    decisions=bytes(b'2330'[v] for v in raw) if kind==3 else bytes(4)
    return pack('<II4s4s',kind,due,raw,decisions)


def bank(i,version,current,prev=ZERO):
    return (pack('<8sII',b'AX58SWAP',i,version)+current+prev).ljust(511,b'\0')+current[:1]


def seal(record):
    assert len(record)==512
    return bytes(v^255 for v in record)


def transition(old,record,cut=2):
    # Only one bank is ever prepared. A commitment names the current
    # record by carrying its complete bitwise complement.
    out=bytearray(old)
    start=0 if record[16]==1 else 512
    out[start:start+512]=record
    if cut==2:
        out[1024:1536]=seal(record)
    return bytes(out)


def lane(i,kind=3,due=1000,obs=None,version=1,prev=ZERO):
    pending=bank(i,version,job(i,1,due,obs),prev)
    new=transition(EMPTY,pending)
    if kind!=1:
        new=transition(new,bank(i,version,job(i,kind,due,obs),prev))
    return new


def drive(slots):
    assert len(slots)==4 and all(len(s)==2048 for s in slots)
    return MARK+b''.join(slots)+GUARD*(2048-17)


def original():
    return [lane(i) for i in SLOTS]


@lru_cache(None)
def fixture(*flags):
    with TemporaryDirectory() as d:
        path=Path(d)/'test.img'
        subprocess.run(['nasm',*FLAGS,'-DSHARED_LAB=1','-DREUSE_LAB=1',
                        '-DTEST_PAIR56=1',*['-D'+f for f in flags],'-f','bin',
                        '-Werror','-w-reloc-abs-word','-o',path,'x64/boot.asm'],check=True)
        return path.read_bytes()


class Volume:
    def attach(self,root,args):
        assert args[args.index('-serial')+1]==args[args.index('-nic')+1]=='none'
        if not self.wall:
            args.extend(['-icount','shift=3,align=off,sleep=off'])
        args.extend(['-rtc','base=2028-02-29T23:59:55,clock=vm'])
        self.path=root/'swap.raw'
        with self.path.open('xb') as f:
            f.write(self.media)
        assert self.serial in (SERIAL,'AXIOM57-POOL-0000001')
        args.extend(['-drive',f'file={self.path},format=raw,if=none,id=swap,cache=writethrough',
                     '-device','ide-hd,drive=swap,bus=ide.0,unit=0,serial='+self.serial])


@contextmanager
def run(data,*flags,wall=False,serial=SERIAL,refused=False):
    global N
    v=Volume()
    v.media,v.wall,v.serial=data,wall,serial
    assert not wall or not flags
    with boot(IMAGE if wall else fixture(*flags),scratch_disk=v) as g:
        g.file=v.path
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
            assert 'SEED 58' in rows[1] and not rows[6].startswith('STOPPED'),rows
        yield g
    N+=1


def detail(g,i):
    return unpack_from('<I16sB',g.read(BASE+i*64+36,21))


def view(g,i,status,version,prev,second=None,timeout=12):
    labels=['']*4
    labels[i]=status
    ready(g,labels,second,timeout)
    # The common helper first samples VGA and only then the completed
    # redraw bit and CPU sleep. Use a new screen after those indicators.
    rows=g.screen()
    assert status in rows[i+8]
    assert rows[i+8].split()[-1]==str(version),rows[i+8]
    assert detail(g,i)==(version,prev,0),detail(g,i)
    if status=='PAUSED':
        assert not any(states(g)[i][5:]) and not any(states(g)[i][3])
    return rows


def prepare(g,i,obs):
    command(g,i,'n'+obs)
    g.wait(lambda r:'Replacement draft' in r[16] and obs+'_' in r[16])
    assert detail(g,i)[2]==1


def replacements():
    for i,kind,cut in product(SLOTS,(2,3),(1,2)):
        slots=original()
        slots[i]=lane(i,kind)
        prev=job(i,kind)
        old=drive(slots)
        with run(old,'TEST_AFTER58='+str(cut)) as g:
            prepare(g,i,DRAFT[i])
            unchanged(g,old)
            g.key('d')
            stopped(g)
            rec=bank(i,2,job(i,1,1012,DRAFT[i]),prev)
            slots[i]=transition(slots[i],rec,cut)
            unchanged(g,drive(slots))
            cold=g.file.read_bytes()
        with run(cold) as g:
            command(g,i,'')
            oldstate='DONE' if kind==3 else 'CANCELLED'
            if cut==1:
                view(g,i,oldstate,1,ZERO)
            else:
                view(g,i,'PAUSED',2,prev)
                g.wait(lambda r:'Prior version 1' in r[16] and oldstate in r[16])
            g.type('gtt')
            ready(g,['']*4,1012)
            unchanged(g,cold)
            assert not any(x[5] for x in states(g))
            if cut==2:
                g.key('a')
                view(g,i,'DONE',2,prev)
                assert states(g)[i][5:]==(1,1,32,1012,7)
                slots[i]=transition(slots[i],bank(i,2,job(i,3,1012,DRAFT[i]),prev))
            else:
                g.type('at')
                ready(g,['']*4,1013)
                assert not any(x[5] for x in states(g))
            unchanged(g,drive(slots))
            clean(g)
            print('replacement cut',i,kind,cut,states(g)[i][5])


def endings():
    for i,kind,cut in product(SLOTS,(2,3),(1,2)):
        prev=job(i,3)
        slots=original()
        slots[i]=transition(slots[i],bank(i,2,job(i,1,1010,DRAFT[i]),prev))
        with run(drive(slots),'TEST_AFTER58='+str(cut)) as g:
            view(g,i,'PAUSED',2,prev)
            command(g,i,'c' if kind==2 else 'ag')
            stopped(g)
            slots[i]=transition(slots[i],bank(i,2,job(i,kind,1010,DRAFT[i]),prev),cut)
            unchanged(g,drive(slots))
            cold=g.file.read_bytes()
        with run(cold) as g:
            label='CHECK DISK' if cut==1 else ('DONE' if kind==3 else 'CANCELLED')
            labels=['DONE']*4
            labels[i]=label
            ready(g,labels)
            command(g,i,'ag')
            ready(g,labels,1010)
            assert not any(x[5] for x in states(g))
            unchanged(g,cold)
            clean(g)
            print('terminal cut',i,kind,cut,label)


def refuse(data,i,label='CHECK DISK'):
    with run(data) as g:
        labels=['DONE']*4
        labels[i]=label
        ready(g,labels)
        # A restored DONE record permits explicit N replacement; bare
        # digits, save, arm and cancel must never suffice to replace it.
        command(g,i,'n0101dacg' if label=='CHECK DISK' else '0101dacg')
        ready(g,labels,1010)
        unchanged(g,data)
        clean(g)
        assert not any(row[5] for row in states(g))


def tears():
    # Reconstruct a prefix-written sector without claiming that QEMU
    # emulates physical sector tears. The remainder is the old bytes.
    for idx,n in enumerate((1,9,13,17,31,255,510,511)):
        i=idx%4
        slots=original()
        old=slots[i]
        prev=job(i)
        rec=bank(i,2,job(i,1,1012,DRAFT[i]),prev)
        staged=transition(old,rec,1)
        curr=transition(old,rec)
        slots[i]=staged[:n]+old[n:]
        # B and commitment are untouched. A alone is never executable.
        refuse(drive(slots),i,'DONE')
        at=1024+n
        slots[i]=curr[:at]+old[at:]
        expected='DONE' if slots[i][1024:1536]==old[1024:1536] else 'CHECK DISK'
        refuse(drive(slots),i,expected)
        done=transition(curr,bank(i,2,job(i,3,1012,DRAFT[i]),prev))
        slots[i]=done[:at]+curr[at:]
        refuse(drive(slots),i)
        print('tear',n,expected)


def invalid():
    for case in ('zero','slot','prior','orphan','corrupt','omitted','stale',
                 'tamper','future','empty','missing','reserved','tag','wrong'):
        i=1
        slots=original()
        prev=job(i)
        new=job(i,1,1010,DRAFT[i])
        pending=bank(i,2,new,prev)
        curr=transition(slots[i],pending)
        result=job(i,3,1010,DRAFT[i])
        if case=='zero':
            curr=transition(curr,bank(i,0,new))
        if case=='slot':
            curr=transition(curr,bank(3,2,new,prev))
        if case=='prior':
            curr=transition(curr,bank(i,2,new,job(i,2)))
        if case=='orphan':
            curr=transition(EMPTY,pending)
        if case=='corrupt':
            curr=transition(curr,bank(i,2,new,prev[:12]+b'0000'))
        if case=='omitted':
            curr=transition(curr,bank(i,2,new))
        if case=='stale':
            curr=transition(curr,bank(i,2,result,prev))
            curr=curr[:1024]+seal(pending)+GUARD
        if case=='tamper':
            curr=curr[:20]+bytes([curr[20]^1])+curr[21:]
        if case=='future':
            curr=transition(curr,bank(i,3,new,prev))
        if case=='empty':
            curr=curr[:1024]+bytes(512)+GUARD
        if case=='missing':
            curr=bytes(512)+curr[512:]
        if case=='reserved':
            curr=transition(curr,pending[:49]+b'!'+pending[50:])
        if case=='tag':
            curr=transition(curr,pending[:-1]+b'\3')
        if case=='wrong':
            curr=transition(curr,bank(i,2,result[:12]+b'0000',prev))
        slots[i]=curr
        refuse(drive(slots),i)
        print('bad record refused',case)


def guard():
    for i,flag in product(SLOTS,('TEST_REDIRECT58','TEST_COMMIT58','TEST_STALE58')):
        slots=original()
        with run(drive(slots),flag) as g:
            prepare(g,i,DRAFT[i])
            g.key('d')
            labels=['DONE']*4
            labels[i]='CHECK DISK'
            ready(g,labels)
            if flag=='TEST_COMMIT58':
                slots[i]=transition(slots[i],bank(i,2,job(i,1,1012,DRAFT[i]),job(i)),1)
            unchanged(g,drive(slots))
            clean(g)
            print('guard',i,flag)
    for i in SLOTS:
        slots=original()
        with run(drive(slots)) as g:
            prepare(g,i,DRAFT[i])
            # Substitute a complete different history between preview
            # and confirmation, never while writing a sector.
            slots[i]=lane(i,kind=2)
            replace(g,512+2048*i,slots[i])
            g.key('d')
            labels=['DONE']*4
            labels[i]='CHECK DISK'
            ready(g,labels)
            unchanged(g,drive(slots))
            print('substituted slot',i)
    data=drive(original())
    for serial,medium in ((SERIAL,data[:-512]),('AXIOM57-POOL-0000001',data),
                          (SERIAL,b'?'+data[1:])):
        with run(medium,serial=serial,refused=True) as g:
            unchanged(g,medium)
            print('wrong drive refused')


def lifecycle():
    # 32 terminal jobs in one slot. Back-to-back cancellations reuse
    # identical digits and timestamps. Every fifth job actually runs.
    slots=original()
    now=1000
    old=job(0)
    with run(drive(slots)) as g:
        for v in range(2,33):
            obs='1230'
            prepare(g,0,obs)
            unchanged(g,drive(slots))
            g.key('d')
            view(g,0,'PAUSED',v,old)
            pending=job(0,1,now+12,obs)
            slots[0]=transition(slots[0],bank(0,v,pending,old))
            unchanged(g,drive(slots))
            kind=2
            if v%5==0:
                g.type('gtt')
                view(g,0,'PAUSED',v,old,now+12)
                unchanged(g,drive(slots))
                g.key('a')
                view(g,0,'DONE',v,old)
                assert states(g)[0][5]==1
                kind=3
            else:
                g.key('c')
                view(g,0,'CANCELLED',v,old)
            current=job(0,kind,now+12,obs)
            slots[0]=transition(slots[0],bank(0,v,current,old))
            unchanged(g,drive(slots))
            clean(g)
            if kind==3:
                now+=12
            old=current
            print('reused',v,kind,now)
        saved=g.file.read_bytes()
    with run(saved) as g:
        rows=view(g,0,'CANCELLED',32,job(0,2,now+12,'1230'))
        assert 'Prior version 31' in rows[16]
        unchanged(g,saved)
    # Last generation can complete but never become zero.
    slots=original()
    slots[0]=lane(0,kind=3,version=0xfffffffe,prev=job(0,2))
    with run(drive(slots)) as g:
        prepare(g,0,'0123')
        g.key('d')
        view(g,0,'PAUSED',0xffffffff,job(0))
        slots[0]=transition(slots[0],bank(0,0xffffffff,job(0,1,1012),job(0)))
        unchanged(g,drive(slots))
        g.key('c')
        view(g,0,'CANCELLED',0xffffffff,job(0))
        slots[0]=transition(slots[0],bank(0,0xffffffff,job(0,2,1012),job(0)))
        g.type('n0000dt')
        view(g,0,'CANCELLED',0xffffffff,job(0),1001)
        unchanged(g,drive(slots))
        print('no wrap')


def neighbors():
    for i in SLOTS:
        slots=original()
        j=(i+1)%4
        slots[j]=lane(j,1,1010)
        with run(drive(slots)) as g:
            command(g,j,'a')
            view(g,j,'ARMED',1,ZERO)
            prepare(g,i,DRAFT[i])
            g.key('g')
            rows=view(g,j,'DONE',1,ZERO,1010)
            assert 'Replacement draft' in rows[16] and DRAFT[i]+'_' in rows[16],rows[16]
            assert detail(g,i)==(1,ZERO,1)
            assert g.read(BASE+i*64+32,4)==bytes(map(int,DRAFT[i]))
            slots[j]=lane(j,3,1010)
            unchanged(g,drive(slots))
            g.key('d')
            view(g,i,'PAUSED',2,job(i))
            slots[i]=transition(slots[i],bank(i,2,job(i,1,1022,DRAFT[i]),job(i)))
            unchanged(g,drive(slots))
            # An accidental N or D on a pending review cannot replace it.
            command(g,i,'n0123dgtt')
            view(g,i,'PAUSED',2,job(i),1022)
            unchanged(g,drive(slots))
            assert states(g)[j][5]==1
            clean(g)
            print('neighbor unaffected',i,j)
    slots=original()
    with run(drive(slots)) as g:
        for key in ['esc','w','x','1']:
            prepare(g,0,'1230')
            g.key(key)
            g.type('qdt')
            g.wait(lambda r:'Replacement draft' not in r[16])
            assert detail(g,0)[2]==0
            unchanged(g,drive(slots))
            print('discard',key)
    # A stale completion hidden by wholesale rollback is still a known limit.
    slots=original()
    slots[0]=lane(0,1,1010)
    saved=drive(slots)
    for attempt in range(2):
        with run(saved) as g:
            view(g,0,'PAUSED',1,ZERO)
            g.type('ag')
            view(g,0,'DONE',1,ZERO,1010)
            assert states(g)[0][5]==1
            slots[0]=lane(0,3,1010)
            unchanged(g,drive(slots))
            print('whole volume rollback demonstration',attempt+1)


def live():
    slots=[EMPTY]*4
    with run(drive(slots),wall=True) as g:
        g.type('0123d')
        view(g,0,'PAUSED',1,ZERO)
        first=states(g)[0][1]
        slots[0]=lane(0,1,first)
        unchanged(g,drive(slots))
        g.key('a')
        view(g,0,'DONE',1,ZERO,timeout=24)
        assert first<=states(g)[0][8]<=first+3
        slots[0]=lane(0,3,first)
        prev=job(0,3,first)
        unchanged(g,drive(slots))
        prepare(g,0,'3102')
        g.capture('reuse58-draft')
        g.key('d')
        rows=view(g,0,'PAUSED',2,prev)
        assert 'Prior version 1' in rows[16] and 'HOO-' in rows[16]
        second=states(g)[0][1]
        slots[0]=transition(slots[0],bank(0,2,job(0,1,second,'3102'),prev))
        unchanged(g,drive(slots))
        g.capture('reuse58-paused')
        g.key('a')
        rows=view(g,0,'DONE',2,prev,timeout=24)
        assert second<=states(g)[0][8]<=second+3
        assert '-OHO' in rows[8] and 'HOO-' in rows[16]
        slots[0]=transition(slots[0],bank(0,2,job(0,3,second,'3102'),prev))
        unchanged(g,drive(slots))
        clean(g)
        g.capture('reuse58-done')
        saved=g.file.read_bytes()
        print('ordinary deadlines',first,second,states(g)[0])
    with run(saved,wall=True) as g:
        rows=view(g,0,'DONE',2,prev)
        assert not any(x[5] for x in states(g))
        assert '-OHO' in rows[8] and 'HOO-' in rows[16]
        unchanged(g,saved)
        print('ordinary restored prior and current')


if __name__=='__main__':
    groups={fn.__name__:fn for fn in
            (replacements,endings,tears,invalid,guard,lifecycle,neighbors,live)}
    for name in sys.argv[1:] or groups:
        old=N
        groups[name]()
        assert Path('build/reuse.img').read_bytes()==IMAGE
        print(name,N-old,'boots passed')
    print('total',N,sha256(IMAGE).hexdigest())
