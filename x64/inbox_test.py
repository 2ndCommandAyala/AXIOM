"""QEMU only. Raw files created exclusively inside temporary directories."""
from contextlib import contextmanager
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
import subprocess
from time import sleep,monotonic
from select_test import boot,clean,trace,RECORD,CODE,stopped,BASE,ASK,USE,LOCK
from score import ORDERS,evaluate

IMAGE=Path('build/inbox.img')
DISK=IMAGE.read_bytes()
SERIAL='AXIOM45-TEST-0000001'
MARK=b'AXIOM45 DISPOSABLE QEMU ONLY'.ljust(512,b'\0')
EMPTY=MARK+bytes(32*512)+b'\xa5'*(1048576-33*512)
assert len(DISK)==1474560 and SERIAL.encode() in DISK[0x4800:0x6800]
assert MARK in DISK[0x4800:0x6800] and not any(DISK[0x6800:])
ID=sha256(DISK[0x3400:0x43e0]).digest()
assert ID==DISK[0x43e0:0x4400] and not any(DISK[0x3a00:0x43e0])
A='42 3 20 8 12 1 05 4 09 1'
B='07 4 15 4 11 4 08 1 07 1'


class Scratch:
    def __init__(self,media,serial):
        self.media=media
        self.serial=serial

    def attach(self,root,args):
        assert self.serial in (SERIAL,'AXIOM44-TEST-0000001')
        self.path=root/'disposable.raw'
        with self.path.open('xb') as f:
            f.write(self.media)
        args.extend(['-drive',f'file={self.path},format=raw,if=none,id=lab,cache=writethrough',
                     '-device',f'ide-hd,drive=lab,bus=ide.0,unit=0,serial={self.serial}'])


boots=0
@contextmanager
def session(media=EMPTY,*,image=DISK,serial=SERIAL):
    global boots
    device=Scratch(media,serial) if media is not None else None
    with boot(image,scratch_disk=device) as g:
        if device is not None:
            g.medium=device.path
        yield g
    boots+=1


def variant(flag):
    with TemporaryDirectory() as tmp:
        path=Path(tmp)/'test.img'
        flags=['USER_TASK','TIMER_TASK','OBS_TASK','LISP_LAB','DESK_LAB','SELECT_LAB',
               'KEEP_LAB','INBOX_LAB','TEST_'+flag]
        subprocess.run(['nasm',*['-D'+f+'=1' for f in flags],'-f','bin','-Werror',
                        '-w-reloc-abs-word','-o',path,'x64/boot.asm'],check=True)
        return path.read_bytes()


def score(line,protected=True):
    n,*vals,bound=map(int,line.split())
    assert 1<=n<=99 and len(vals)==8 and bound in range(3)
    if not protected:
        return 0
    if bound!=1:
        return 512
    return 256+evaluate(list(zip(vals[::2],vals[1::2])))[0]


def seal(data):
    assert len(data)==512
    return data+bytes(x^255 for x in data)


def pair(i,line,answer=0):
    assert len(line)==24
    header=b'AX45IN01'+bytes([i,i%2,0,0])+answer.to_bytes(4,'little')+ID
    return seal((header+line.encode()).ljust(512,b'\0'))


def put(disk,i,data):
    start=512+i*1024
    return disk[:start]+data+disk[start+len(data):]


def snapshot(g):
    g.call('stop')
    return g.medium.read_bytes()


def wait(g,predicate):
    limit=monotonic()+10
    while True:
        rows=g.screen()
        if predicate(rows):
            return rows
        if rows[6].startswith('STOPPED') or monotonic()>limit:
            raise AssertionError((rows[6:16],g.read(0x117a00,18).hex(),g.read(0x100230,16).hex()))
        sleep(.01)


def state(g,expected,n,line='',answer=None,mode=BASE,published=False,dirty=False,cold=False):
    title={BASE:'ARRIVAL ',ASK:'PREVIEW ',USE:'PROTECTED ',LOCK:'ARRIVAL ONLY '}[mode]
    tag='FULL ' if n==16 else 'PAUSED ' if not n else 'PENDING ' if n%2 else 'COMPLETED '
    progress=f'Finished: {n//2} of 8'+('. Unconfirmed tail ignored. Next save replaces it.' if dirty else '')
    def done(r):
        return (r[6].startswith(title) and r[9].startswith(tag) and r[15]==progress and
                g.read(0x100230,3)==bytes([mode,0,published]))
    wait(g,done)
    r=g.screen()
    assert done(r) and r[11]==line,(r,line)
    if n and not n%2:
        assert answer is not None
        kind=['arrival order','checked order','timing fallback'][answer>>8]
        assert r[13].split()==['Result:',*kind.split(),*[str(j+1) for j in ORDERS[answer&255]]]
    else:
        assert not r[13]
    assert g.read(0x117a00,8)==bytes([n,0,0,0,dirty,0,0,0])
    assert g.read(0x117a10,2)==bytes(2) and not any(g.read(0x117a20,32))
    assert g.read(0x100500,1024)==((answer if published else 0).to_bytes(4,'little')).ljust(1024,b'\0')
    assert g.medium.read_bytes()==expected
    for pg,entry in ((16,0x10001),(17,0x11001),(0x117,0x8000000000117003)):
        assert int.from_bytes(g.read(0x4000+8*pg,8),'little')&~0x60==entry
    frames=clean(g)
    if cold:
        for i,t in enumerate(frames[:5]):
            trace(t,result=int.from_bytes(RECORD[:2],'little') if i<3 else len(CODE))
        assert not any(frames[5])
    if published and answer>>8==1:
        trace(frames[5],result=(1<<32)+(answer&255))


def review(g,line,typed=None):
    original=g.medium.read_bytes()
    g.type('n'+(line if typed is None else typed)+'\n')
    wait(g,lambda r:r[6].startswith('REVIEW ') and r[9]==line)
    assert g.medium.read_bytes()==original


def choose(g):
    g.key('p')
    wait(g,lambda r:r[6].startswith('PREVIEW ') and r[15].startswith('Finished:'))
    g.key('y')
    wait(g,lambda r:r[6].startswith('PROTECTED ') and r[15].startswith('Finished:'))


def controls():
    m=put(EMPTY,0,pair(0,A))
    both=put(m,1,pair(1,A,score(A)))
    # Invalid widths, punctuation, zero/range, separators and incomplete lines.
    invalid=['',A[:-1],A+'0','00'+A[2:],A[:2]+'0'+A[3:],A[:6]+'a'+A[7:],A[:-1]+'3']
    for k in (3,8,13,18):
        for v in '09':
            invalid.append(A[:k]+v+A[k+1:])
        for v in ('00','21'):
            invalid.append(A[:k+2]+v+A[k+4:])
    with session() as g:
        state(g,EMPTY,0,cold=True)
        for text in invalid:
            g.key('n')
            wait(g,lambda r:r[6].startswith('NEW '))
            g.type(text+'\ns')
            wait(g,lambda r:r[6].startswith('INVALID '))
            assert g.medium.read_bytes()==EMPTY
        # '?' is Shift+slash: the chord cancels before parsing.
        g.type('n'+A[:6]+'?'+A[7:]+'\ns')
        state(g,EMPTY,0)
        g.type('n'+A[:6]+'\x1b')
        state(g,EMPTY,0)
        for cancel in ('\x1b','g','\n','p'):
            review(g,A)
            g.type(cancel)
            state(g,EMPTY,0)
        review(g,A)
        g.key('s+y')
        sleep(.05)
        state(g,EMPTY,0)
        review(g,A,A[:-1]+'2\b1')
        g.key('s')
        state(g,m,1,A)
        for command in ('ss','\n','y','p\x1b','pg','pyr','n'+B+'\ns'):
            g.type(command)
            sleep(.04)
            state(g,m,1,A)
        choose(g)
        state(g,m,1,A,mode=USE)
        saved=snapshot(g)
    with session(saved) as g:
        state(g,m,1,A,cold=True)
        g.capture('inbox-pending')
        choose(g)
        g.key('g')
        state(g,both,2,A,score(A),published=True)
        g.capture('inbox-done')
        g.type('ggpyg')
        sleep(.04)
        state(g,both,2,A,score(A),published=True)
        for line in (A,A[:2]+B[2:]):
            g.type('n'+line+'\ns')
            wait(g,lambda r:r[6].startswith('ID ALREADY USED'))
            assert g.medium.read_bytes()==both
    with session() as g:
        state(g,EMPTY,0,cold=True)
        review(g,B)
        g.key('f10')
        stopped(g)
        assert g.medium.read_bytes()==EMPTY
    print(len(invalid),'malformed entries; correction, cancellation, ID conflicts and stop passed',flush=True)
    # A locked boot can finish only by explicit arrival. No edits to the
    # pending record, no automatic retry after a rejected proposal.
    mb=put(EMPTY,0,pair(0,B))
    for flag,vec,err in [('WRONG',32,0),('RANGE',32,0),('SPIN',40,0),('FAULT',6,0),('STATE',14,7)]:
        with session(mb,image=variant('SELECT_'+flag)) as g:
            state(g,mb,1,B,cold=True)
            choose(g)
            g.key('g')
            state(g,mb,1,B,mode=LOCK)
            frame=clean(g)[5]
            trace(frame,vec,err)
            if flag=='WRONG':
                assert frame[7]==(1<<32)+((score(B)&255)^1)
            g.type('rpy')
            sleep(.05)
            state(g,mb,1,B,mode=LOCK)
            g.key('g')
            state(g,put(mb,1,pair(1,B)),2,B,0,mode=LOCK,published=True)
    print('five worker failures retained pending work',flush=True)


def interruptions():
    m=put(EMPTY,0,pair(0,A))
    before=put(m,1,pair(1,A,score(A)))
    pending=put(before,2,pair(2,B))
    after=put(pending,3,pair(3,B,score(B)))
    for flag,sealed in [('INBOX_PAY',False),('INBOX_SEAL',True),('BAD_READBACK',False)]:
        image=variant(flag)
        for n,current in ((2,before),(3,pending)):
            data=pair(n,B,score(B) if n==3 else 0)
            expect=put(current,n,data if sealed else data[:512])
            with session(current,image=image) as g:
                if n==2:
                    state(g,current,2,A,score(A),cold=True)
                    review(g,B)
                    g.key('s')
                else:
                    state(g,current,3,B,cold=True)
                    choose(g)
                    g.key('g')
                stopped(g)
                saved=snapshot(g)
                assert saved==expect
            with session(saved) as g:
                count=n+sealed
                if count==2:
                    state(g,saved,2,A,score(A),dirty=True,cold=True)
                    review(g,B)
                    g.key('s')
                    state(g,pending,3,B)
                elif count==3:
                    state(g,saved,3,B,dirty=not sealed,cold=True)
                else:
                    state(g,after,4,B,score(B),cold=True)
                    g.key('g')
                    sleep(.04)
                    state(g,after,4,B,score(B),cold=True)
                if count!=4:
                    choose(g)
                    g.key('g')
                    state(g,after,4,B,score(B),published=True)
                assert snapshot(g)==after
        print(flag,'input and result recovered',flush=True)


def rejection():
    m=put(EMPTY,0,pair(0,A))
    both=put(m,1,pair(1,A,score(A)))
    bad=[put(EMPTY,1,pair(1,A)),put(both,2,pair(2,A)),put(both,2,pair(2,A[:2]+B[2:])),
         put(m,1,pair(1,B)),put(m,1,pair(1,A,score(A)^1)),put(m,1,pair(1,A,512)),
         put(EMPTY,0,pair(0,A,256)),put(EMPTY,0,pair(0,'00'+A[2:])),
         put(EMPTY,0,pair(0,A[:5]+'21'+A[7:])),put(EMPTY,0,pair(0,A[:-1]+'9')),
         put(EMPTY,0,pair(0,A[:10]+'G'+A[11:])),put(EMPTY,0,pair(2,A)),
         put(m,2,pair(2,B)[:512])]
    for offset in (0,9,11,16,47,72,511):
        data=bytearray(pair(0,A)[:512])
        data[offset]^=1
        bad.append(put(EMPTY,0,seal(data)))
    for i,line,prev in ((0,A,EMPTY),(1,A,m)):
        data=pair(i,line,score(line) if i else 0)
        for k in (1,45,511):
            bad.append(put(prev,i,data[:512+k]))
            torn=put(prev,i,data[:k])
            with session(torn) as g:
                state(g,torn,i,A if i else '',dirty=True,cold=True)
                if i:
                    choose(g)
                    g.key('g')
                    state(g,both,2,A,score(A),published=True)
                else:
                    review(g,A)
                    g.key('s')
                    state(g,m,1,A)
    for media in bad:
        with session(media) as g:
            stopped(g)
            assert g.medium.read_bytes()==media
    for media,serial in [(None,SERIAL),(EMPTY[:-512],SERIAL),(EMPTY+b'\0'*512,SERIAL),
                         (EMPTY,'AXIOM44-TEST-0000001'),(EMPTY[:511]+b'\x01'+EMPTY[512:],SERIAL),
                         (MARK.replace(b'45',b'44')+EMPTY[512:],SERIAL)]:
        with session(media,serial=serial) as g:
            stopped(g)
            if media is not None:
                assert g.medium.read_bytes()==media
    print(len(bad),'bad histories, six torn payload retries, six device refusals;',boots,'control boots',flush=True)


def history():
    cases=[(A,True),(B,False),('99 8 01 8 20 1 01 1 20 2',True),('01 1 01 1 01 1 01 1 01 0',True),
           ('02 2 19 7 01 8 12 1 01 1',True),('20 8 20 8 20 8 20 8 20 1',True),
           ('10 5 04 4 15 2 16 1 06 1',False),('81 4 16 8 17 2 04 1 01 1',True)]
    expected=EMPTY
    with session() as g:
        state(g,expected,0,cold=True)
        for j,(line,protected) in enumerate(cases):
            review(g,line)
            g.key('s')
            expected=put(expected,2*j,pair(2*j,line))
            state(g,expected,2*j+1,line)
            if protected:
                choose(g)
            g.key('g')
            answer=score(line,protected)
            expected=put(expected,2*j+1,pair(2*j+1,line,answer))
            state(g,expected,2*j+2,line,answer,published=True)
        uninterrupted=snapshot(g)
    assert uninterrupted==expected
    print('continuous',sha256(uninterrupted).hexdigest(),flush=True)
    media=EMPTY
    last,prior='',None
    for j,(line,protected) in enumerate(cases):
        with session(media) as g:
            state(g,media,2*j,last,prior,cold=True)
            review(g,line)
            g.key('s')
            state(g,put(media,2*j,pair(2*j,line)),2*j+1,line)
            media=snapshot(g)
        with session(media) as g:
            state(g,media,2*j+1,line,cold=True)
            if protected:
                choose(g)
            g.key('g')
            prior=score(line,protected)
            last=line
            state(g,put(media,2*j+1,pair(2*j+1,line,prior)),2*j+2,line,prior,published=True)
            media=snapshot(g)
        end=512+2048*(j+1)
        assert media[:end]==uninterrupted[:end]
        print(j+1,line[:2],prior,flush=True)
    with session(media) as g:
        state(g,expected,16,last,prior,cold=True)
        g.type('n'+A+'\nspyg')
        sleep(.06)
        state(g,expected,16,last,prior,cold=True)
        assert snapshot(g)==uninterrupted
    print('all prefixes and final disk matched; full disk unchanged',flush=True)


if __name__=='__main__':
    controls()
    interruptions()
    rejection()
    history()
    assert IMAGE.read_bytes()==DISK
    print(boots,'boots passed',sha256(DISK).hexdigest())
