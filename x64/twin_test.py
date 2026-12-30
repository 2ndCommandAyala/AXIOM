"""Two independent VM files; never open a supplied device or existing path."""
from contextlib import contextmanager
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
from time import sleep,monotonic
import subprocess
import sys
from inbox_test import (boot,clean,score,pair,put,seal,state,review,choose,
                        A,B,DISK as SINGLE,BASE,USE,LOCK)

WALL='--wall' in sys.argv
IMAGE=Path('build/twin.img')
DISK=IMAGE.read_bytes()
assert DISK[0x3400:0x4400]==SINGLE[0x3400:0x4400] and not any(DISK[0x6800:])
ROLES=('WORK','COPY')
SERIAL=tuple('AXIOM46-'+role+'-0000001' for role in ROLES)
MARK=tuple(('AXIOM46 '+role+' DISPOSABLE QEMU ONLY').encode().ljust(512,b'\0') for role in ROLES)
assert all(k in DISK[0x4800:0x6800] for k in MARK)
EMPTY=tuple(k+bytes(32*512)+bytes([0xa5+i])*(1048576-33*512) for i,k in enumerate(MARK))
CASES=[(A,True),(B,False),('99 8 01 8 20 1 01 1 20 2',True),('01 1 01 1 01 1 01 1 01 0',True),
       ('02 2 19 7 01 8 12 1 01 1',True),('20 8 20 8 20 8 20 8 20 1',True),
       ('10 5 04 4 15 2 16 1 06 1',False),('81 4 16 8 17 2 04 1 01 1',True)]


def record(i):
    line,protected=CASES[i//2]
    return pair(i,line,score(line,protected) if i%2 else 0)


def history(n):
    disks=EMPTY
    for i in range(n):
        disks=tuple(put(d,i,record(i)) for d in disks)
    return disks


class Devices:
    def __init__(self,images,serial):
        self.images=images
        self.serial=serial

    def attach(self,root,args):
        self.paths=[]
        if not WALL:
            # Isolate storage behavior from host scheduling stalls. Same
            # guest and PIT budget. Test host-clock startup separately.
            args.extend(['-icount','shift=3,align=off,sleep=off'])
        for unit,(image,serial) in enumerate(zip(self.images,self.serial,strict=True)):
            assert unit in (0,1) and serial in SERIAL+('AXIOM45-TEST-0000001',)
            if image is None:
                self.paths.append(None)
                continue
            path=root/f'journal-{unit}.raw'
            with path.open('xb') as f:
                f.write(image)
            self.paths.append(path)
            args.extend(['-drive',f'file={path},format=raw,if=none,id=j{unit},cache=writethrough',
                         '-device',f'ide-hd,drive=j{unit},bus=ide.0,unit={unit},serial={serial}'])


boots=0
@contextmanager
def session(images=EMPTY,image=DISK,serial=SERIAL):
    global boots
    d=Devices(images,serial)
    with boot(image,scratch_disk=d) as g:
        g.medium,g.receipt=d.paths
        g.readback=lambda:tuple(None if p is None else p.read_bytes() for p in d.paths)
        yield g
    boots+=1


def screen(g):
    limit=monotonic()+20
    while True:
        r=g.screen()
        if r[15].startswith(('Finished:','C reviews')) or (r[6].startswith('STOPPED') and ' / ' in r[9]):
            return r
        assert monotonic()<limit,r[6:16]
        sleep(.025)


def variant(flag):
    with TemporaryDirectory() as tmp:
        path=Path(tmp)/'test.img'
        flags=['USER_TASK','TIMER_TASK','OBS_TASK','LISP_LAB','DESK_LAB','SELECT_LAB',
               'KEEP_LAB','INBOX_LAB','TWIN_LAB']
        test='-DBUDGET=1' if flag=='TIMER' else '-DTEST_'+flag+'=1'
        subprocess.run(['nasm',*['-D'+f+'=1' for f in flags],test,'-f','bin','-Werror',
                        '-w-reloc-abs-word','-o',path,'x64/boot.asm'],check=True)
        return path.read_bytes()


def snapshot(g):
    g.call('stop')
    return g.readback()


def halted(g,reason,side,fragment,record_num=None):
    # The label is not a completion fence: the record number follows it.
    limit=monotonic()+20
    while True:
        r=g.screen()
        if (r[6].startswith('STOPPED') and 'HLT=1' in
            g.call('human-monitor-command',**{'command-line':'info registers'})):
            break
        assert monotonic()<limit,(r[6:16],g.read(0x117a70,16).hex())
        sleep(.012)
    r=g.screen()
    assert fragment in r[9] and r[9].startswith(('Work disk / ','Receipt disk / ')[side]),r[6:16]
    if record_num:
        assert r[11]=='Check record '+str(record_num),(r[6:16],g.read(0x117a08,4).hex())
    assert g.read(0x117a72,1)==bytes([reason])
    assert not any(g.read(0x100500,2048)) and not g.read(0x100232,1)[0]
    g.type('npygcy')
    sleep(.035)
    assert r==g.screen()


def ordinary(g,media,n,dirty=False):
    r=screen(g)
    assert r[6].startswith('ARRIVAL '),r[6:16]
    line=CASES[(n-1)//2][0] if n else ''
    answer=score(*CASES[n//2-1]) if n and n%2==0 else None
    state(g,media[0],n,line,answer,dirty=dirty,cold=True)
    assert g.readback()==media


def gate(g,media,n):
    r=screen(g)
    assert r[6].startswith('RECOVERY ONLY '),r[6:16]
    assert r[9]=='Missing receipt for work record '+str(n)
    assert r[11]==CASES[(n-1)//2][0]
    assert not any(clean(g)[5]) and g.readback()==media
    g.type('npygy')
    sleep(.05)
    assert screen(g)==r and g.readback()==media
    g.type('c\x1b')
    sleep(.04)
    assert screen(g)==r and g.readback()==media
    g.key('c+y')
    sleep(.04)
    assert screen(g)==r and g.readback()==media


def repair(g,media,n):
    g.key('c')
    g.wait(lambda r:r[15].startswith('Y confirms'))
    assert g.readback()==media
    g.key('y')
    halted(g,6,1,'Receipt completed.')
    assert not any(clean(g)[5])
    saved=snapshot(g)
    assert saved[0]==media[0] and saved==history(n)
    return saved


def matrix():
    totals=[0,0,0]
    for n in range(5):
        for m in range(5):
            media=(history(n)[0],history(m)[1])
            with session(media) as g:
                if n==m:
                    ordinary(g,media,n)
                    totals[0]+=1
                elif n==m+1:
                    gate(g,media,n)
                    if n==3:
                        g.capture('twin-repair')
                    repair(g,media,n)
                    totals[1]+=1
                    continue
                else:
                    if m>n:
                        halted(g,7,1,'Record beyond work history')
                        if (n,m)==(2,4):
                            g.capture('twin-stopped')
                    else:
                        halted(g,5,1,'Missing history')
                    assert not any(clean(g)[5])
                    totals[2]+=1
                assert snapshot(g)==media
        print('prefix',n,totals,flush=True)
    assert totals==[5,4,16]


def submit(g,n):
    line,protected=CASES[n//2]
    if not n%2:
        review(g,line)
        g.key('s')
    else:
        if protected:
            choose(g)
        g.key('g')


def cuts():
    for stage,flag in enumerate(['INBOX_PAY','INBOX_SEAL','TWIN_PAY','TWIN_SEAL'],1):
        image=variant(flag)
        for n in (2,3):
            media=history(n)
            expected=tuple(put(d,n,record(n)[:max(0,min(1024,512*(stage-2*i)))]) for i,d in enumerate(media))
            with session(media,image) as g:
                ordinary(g,media,n)
                submit(g,n)
                halted(g,3,int(stage>2),'Write not acknowledged.')
                partial=snapshot(g)
                assert partial==expected
            with session(partial) as g:
                if stage==1:
                    ordinary(g,partial,n,dirty=True)
                    submit(g,n)
                    r=g.wait(lambda r:r[9].startswith('PENDING ' if n==2 else 'COMPLETED ') and
                             r[11]==B and r[15].startswith('Finished:'))
                    saved=snapshot(g)
                elif stage<4:
                    gate(g,partial,n+1)
                    saved=repair(g,partial,n+1)
                else:
                    ordinary(g,partial,n+1)
                    saved=snapshot(g)
            assert saved==history(n+1)
            with session(saved) as g:
                ordinary(g,saved,n+1)
                assert snapshot(g)==saved
        print(flag,'input and result interruptions recovered',flush=True)


def controls():
    with session(image=variant('TIMER')) as g:
        halted(g,8,0,'Compiler timer expired')
        assert 40 in [f[0] for f in clean(g,False)] and snapshot(g)==EMPTY
    for unit in range(2):
        for media,serial in [(None,SERIAL[unit]),(EMPTY[unit][:-512],SERIAL[unit]),
                             (EMPTY[unit],SERIAL[1-unit]),(EMPTY[unit],'AXIOM45-TEST-0000001'),
                             (EMPTY[1-unit],SERIAL[unit])]:
            images=list(EMPTY)
            ids=list(SERIAL)
            images[unit],ids[unit]=media,serial
            with session(tuple(images),serial=tuple(ids)) as g:
                halted(g,1,unit,'Missing or unqualified device.')
                assert snapshot(g)==tuple(images)
    print('timer and ten device refusals passed',flush=True)
    for unit in range(2):
        old=history(2)
        for bad in [pair(1,A,score(A)^1),pair(1,B),record(1)[:781]+bytes(243),
                    record(1)[:-1]+b'\0']:
            images=list(old)
            images[unit]=put(images[unit],1,bad)
            with session(tuple(images)) as g:
                halted(g,2,unit,'Invalid record',2)
                assert snapshot(g)==tuple(images)
        images=list(old)
        images[unit]=put(images[unit],0,bytes(1024))
        with session(tuple(images)) as g:
            halted(g,2,unit,'Invalid record',2)
            assert snapshot(g)==tuple(images)
    # Both histories can be independently valid but disagree on ID or choice.
    for divergent in (put(EMPTY[1],0,pair(0,B)),put(history(2)[1],1,pair(1,A,0))):
        media=(history(2)[0],divergent)
        with session(media) as g:
            halted(g,4,1,'Histories disagree')
            assert snapshot(g)==media
    # Incomplete receipt without a work record is not silently adopted.
    media=(EMPTY[0],put(EMPTY[1],0,record(0)[:512]))
    with session(media) as g:
        halted(g,7,1,'Record beyond work history')
        assert snapshot(g)==media
    print('13 malformed or divergent histories stopped',boots,'boots',flush=True)


def complete():
    with session() as g:
        ordinary(g,EMPTY,0)
        for n in range(16):
            submit(g,n)
            line,protected=CASES[n//2]
            expected=history(n+1)
            state(g,expected[0],n+1,line,score(line,protected) if n%2 else None,published=bool(n%2))
            assert g.readback()==expected
        saved=snapshot(g)
    with session(saved) as g:
        ordinary(g,saved,16)
        g.type('n'+A+'\nspyg')
        sleep(.06)
        ordinary(g,saved,16)
        assert snapshot(g)==saved
    # Both copies rolled back together are indistinguishable from a valid
    # earlier point. Use the actual prefix from the completed disk pair.
    end=512+4*1024
    older=tuple(d[:end]+blank[end:] for d,blank in zip(saved,EMPTY,strict=True))
    with session((older[0],saved[1])) as g:
        halted(g,7,1,'Record beyond work history')
        assert snapshot(g)==(older[0],saved[1])
    with session(older) as g:
        ordinary(g,older,4)
        assert snapshot(g)==history(4)
    print('whole-disk rollback rejected only with current receipt',flush=True)
    print('full disk hashes',*[sha256(d).hexdigest() for d in saved],flush=True)


def wall_trial():
    # Fixed, uninterrupted series. No replacement of a failed boot.
    passed=0
    for i in range(12):
        with session() as g:
            r=screen(g)
            if r[6].startswith('STOPPED'):
                halted(g,8,0,'Compiler timer expired')
                frames=clean(g,False)
                print('clock trial',i,'timer vectors',[f[0] for f in frames],flush=True)
                assert 40 in [f[0] for f in frames]
            else:
                ordinary(g,EMPTY,0)
                passed+=1
            assert snapshot(g)==EMPTY
    print('ordinary-clock cold starts',passed,'of',boots,flush=True)
    assert passed==boots,'timing qualification still open'


if __name__=='__main__':
    if WALL:
        wall_trial()
        sys.exit()
    controls()
    matrix()
    cuts()
    complete()
    assert IMAGE.read_bytes()==DISK
    print(boots,'boots passed',sha256(DISK).hexdigest())
