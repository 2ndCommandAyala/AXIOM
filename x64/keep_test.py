"""Disposable files ONLY. No paths, devices or queued work from the caller."""
from contextlib import contextmanager
from pathlib import Path
from tempfile import TemporaryDirectory
from hashlib import sha256
from time import sleep
import subprocess
import json
from select_test import boot,clean,initial,choose,run,await_mode,stopped,BASE,LOCK,USE
from score import ROOT,samples,evaluate

IMAGE=Path('build/keep.img')
DISK=IMAGE.read_bytes()
SERIAL='AXIOM44-TEST-0000001'
MARK=b'AXIOM44 DISPOSABLE QEMU ONLY'.ljust(512,b'\0')
EMPTY=MARK+bytes(32*512)+b'\xa5'*(1048576-33*512)
assert len(DISK)==1474560 and SERIAL.encode() in DISK[0x4800:0x5800]
assert MARK in DISK[0x4800:0x5800] and not any(DISK[0x5800:])
ID=sha256(DISK[0x3400:0x43e0]).digest()
assert ID==DISK[0x43e0:0x4400]
JOBS=[jobs for jobs,_ in samples(json.loads((ROOT/'seeds.json').read_text())['A'],'A',256)]
ROWS=[bytes(v for job in jobs for v in job)+b'\x01' for jobs in JOBS]
assert DISK[0x3a02:0x4302]==b''.join(ROWS)
RESULTS=[bytes((evaluate(jobs)[0],1,0,0)) for jobs in JOBS]


def pair(index,protected=True):
    start=16*index
    data=(b'AX44LOG1'+bytes([index,protected])+bytes(6)+ID+
          b''.join(ROWS[start:start+16])+
          (b''.join(RESULTS[start:start+16]) if protected else bytes(64))+bytes(256))
    assert len(data)==512
    return data+bytes(c^255 for c in data)


def put(media,index,data):
    i=512+index*1024
    return media[:i]+data+media[i+len(data):]


class Scratch:
    def __init__(self,media,serial):
        self.media=media
        self.serial=serial

    def attach(self,root,args):
        assert self.serial in (SERIAL,'AXIOM34-TEST-0000001')
        self.path=root/'disposable.raw'
        with self.path.open('xb') as f:
            f.write(self.media)
        args.extend(['-drive',f'file={self.path},format=raw,if=none,id=lab,cache=writethrough',
                     '-device',f'ide-hd,drive=lab,bus=ide.0,unit=0,serial={self.serial}'])


boots=0
@contextmanager
def session(media,expected=None,*,image=DISK,serial=SERIAL):
    global boots
    device=Scratch(media,serial) if media is not None else None
    with boot(image,scratch_disk=device) as g:
        if device is not None:
            g.medium=device.path
        yield g
        if device is not None:
            assert device.path.read_bytes()==(media if expected is None else expected)
    boots+=1


def progress(g,n,dirty=False):
    line=g.screen()[15]
    assert line.startswith(f'PAUSED  /  Saved batches: {n} of 16.'),line
    assert ('Unsealed tail' in line)==dirty and ('writes disabled' in line)==(n==16)
    assert g.read(0x117a00,8)==bytes([n,0,0,0,dirty,0,0,0])
    assert int.from_bytes(g.read(0x4000+0x117*8,8),'little')&~0x60==0x8000000000117003
    assert int.from_bytes(g.read(0x4000+16*8,8),'little')&~0x60==0x10001


def ready(g,n,dirty=False):
    initial(g)
    progress(g,n,dirty)


def submit(g,n,protected=True):
    if protected:
        choose(g)
    out,_=run(g,USE if protected else BASE,ROWS[n*16:n*16+16])
    assert out==pair(n,protected)[192:256]
    progress(g,n+1)


def variant(flag):
    with TemporaryDirectory() as tmp:
        path=Path(tmp)/'test.img'
        flags=['USER_TASK','TIMER_TASK','OBS_TASK','LISP_LAB','DESK_LAB','SELECT_LAB','KEEP_LAB','TEST_'+flag]
        subprocess.run(['nasm',*['-D'+f+'=1' for f in flags],'-f','bin','-Werror',
                        '-w-reloc-abs-word','-o',path,'x64/boot.asm'],check=True)
        return path.read_bytes()


def snap(g):
    # Only carry actual guest-written bytes into the next process.
    g.call('stop')
    return g.medium.read_bytes()


def controls():
    m=put(EMPTY,0,pair(0))
    m2=put(m,1,pair(1))
    m3=put(m2,2,pair(2))
    half=put(m2,2,pair(2)[:512])
    for flag,expected,n in [('KEEP_PAYLOAD',half,2),('KEEP_SEAL',m3,3),('BAD_READBACK',half,2)]:
        with session(m2,expected,image=variant(flag)) as g:
            ready(g,2)
            choose(g)
            g.key('ret')
            stopped(g)
            saved=snap(g)
        assert saved==expected
        with session(saved,put(saved,n,pair(n))) as g:
            ready(g,n,n==2)
            assert g.medium.read_bytes()==saved
            submit(g,n)
        print(flag,'recovered',n,'then committed',n+1,flush=True)
    # A cold boot with a protected record is not protected. Run arrival,
    # then choose the optional rule again on the following boot.
    with session(m,put(m,1,pair(1,False))) as g:
        ready(g,1)
        submit(g,1,False)
        mixed=snap(g)
    with session(mixed,put(mixed,2,pair(2))) as g:
        ready(g,2)
        submit(g,2)
        mixed=snap(g)
    with session(mixed) as g:
        ready(g,3)
    print('protected / arrival / protected verified',flush=True)
    # Deliberately in-range false answer. No payload may be staged.
    assert any(r[0]==4 for r in ROWS[:16])
    with session(EMPTY,image=variant('SELECT_WRONG')) as g:
        ready(g,0)
        choose(g)
        g.key('ret')
        await_mode(g,LOCK)
        progress(g,0)
        clean(g)
    print('wrong answer blocked before writing',flush=True)
    # Fail before any command, even with a matching complement.
    bad=[('gap',put(EMPTY,1,pair(1))),('duplicate',put(m,1,pair(0))),
         ('foreign tail',put(m,2,pair(2)[:512])),('changed seal',put(m,0,pair(0)[:-1]+b'\0'))]
    for label,offset in [('version',0),('slot',8),('kind',9),('fixture',16),
                         ('jobs',48),('answer',192),('padding',511)]:
        data=bytearray(pair(0))
        data[offset]^=2 if offset==9 else 1
        data[offset+512]^=2 if offset==9 else 1
        bad.append((label,put(EMPTY,0,data)))
    for k in (1,173,511):
        bad.append(('seal cut '+str(k),put(m2,2,pair(2)[:512+k])))
        torn=put(m2,2,pair(2)[:k])
        with session(torn,m3) as g:
            ready(g,2,True)
            assert g.medium.read_bytes()==torn
            submit(g,2)
    for label,media in bad:
        with session(media) as g:
            stopped(g)
    print(len(bad),'invalid histories stopped; three partial payloads retried',flush=True)
    for media,serial in [(None,SERIAL),(EMPTY[:-512],SERIAL),(EMPTY+b'\0'*512,SERIAL),
                         (EMPTY,'AXIOM34-TEST-0000001'),(EMPTY[:511]+b'\x01'+EMPTY[512:],SERIAL),
                         (MARK.replace(b'44',b'34')+EMPTY[512:],SERIAL)]:
        with session(media,serial=serial) as g:
            stopped(g)
    print('six absent or unqualified devices stopped',boots,'control boots',flush=True)


def history():
    expected=EMPTY
    with session(EMPTY,MARK+b''.join(pair(i) for i in range(16))+EMPTY[33*512:]) as g:
        ready(g,0)
        for i in range(16):
            if i:
                g.key('r')
                await_mode(g,BASE)
            submit(g,i)
            expected=put(expected,i,pair(i))
            assert g.medium.read_bytes()==expected
        uninterrupted=snap(g)
    assert uninterrupted==expected
    print('uninterrupted',sha256(uninterrupted).hexdigest(),flush=True)
    restored=EMPTY
    for i in range(16):
        with session(restored,put(restored,i,pair(i))) as g:
            ready(g,i)
            assert g.medium.read_bytes()==restored
            if i==8:
                g.capture('keep-restart')
            submit(g,i)
            restored=snap(g)
        assert restored[:512+(i+1)*1024]==uninterrupted[:512+(i+1)*1024]
        print('restored',i+1,'of 16',flush=True)
    assert restored==uninterrupted
    with session(restored) as g:
        ready(g,16)
        g.capture('keep-full')
        g.key('ret')
        sleep(.06)
        ready(g,16)
        choose(g)
        g.key('ret')
        sleep(.06)
        await_mode(g,USE)
        progress(g,16)
        assert not any(clean(g)[5])
    print('every prefix and full disk matched; writes disabled at capacity',flush=True)
    print('orders',len(RESULTS),'changed',sum(bool(r[0]) for r in RESULTS),flush=True)


if __name__=='__main__':
    controls()
    history()
    assert IMAGE.read_bytes()==DISK
    print(boots,'boots passed',sha256(DISK).hexdigest())
