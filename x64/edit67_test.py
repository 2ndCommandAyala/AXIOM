"""Read-only boot disk plus one harness-created disposable QEMU drive."""
from contextlib import contextmanager
from functools import lru_cache
from hashlib import sha256
from pathlib import Path
from struct import pack,unpack
from tempfile import TemporaryDirectory
from time import monotonic,sleep
import sys,subprocess,os
import note66_test as t
from note66_test import desk,storage,writes

assert __debug__
IMAGE=Path('build/edit67.img').read_bytes()
SERIAL='AXIOM67-FILE-0000001'
MARK=(SERIAL+' DISPOSABLE QEMU ONLY 67').encode().ljust(512,b'\0')
BASE=MARK+bytes(24*512)+b'\x67'*(1048576-25*512)
SOURCE=Path('lisp/compiler.lisp').read_bytes()
assert SOURCE==IMAGE[0x2804:0x2804+1012] and SOURCE.endswith(b'\n')
assert len(SOURCE)==1012 and SOURCE.count(10)==31
N=0


def bundle(i,doc):
    assert 1<=i<=4 and 0<len(doc)<=1488
    data=b''.join(pack('<8sBBH4x496s',b'AX67FILE',i,p,len(doc),doc[496*p:496*(p+1)])
                  for p in range(3))
    return data+bytes(b^255 for b in data)


def append(start,i,doc,count=6):
    pos=512+(i-1)*3072
    assert not any(start[pos:pos+3072]) and 1<=count<=6
    return start[:pos]+bundle(i,doc)[:512*count]+start[pos+512*count:]


def check_frames(g):
    frames=desk.inspect(g)
    assert not any(any(t) for t in frames[3:]) and not any(g.read(0x100234,4))
    for f in frames[:3]:
        desk.trace(f,result=len(desk.BUILD))
    assert g.read(0xc404,1012)==SOURCE
    entries=unpack('<512Q',g.read(0x4000,4096))
    for i in range(279,283):
        assert entries[i]&~0x60==(1<<63)+i*4096+3
    for i in (16,17):
        assert entries[i]&~0x60==i*4096+1


def verify(g,msg,doc=b'',pos=0,slot=0,skipped=0,*,save=False,full=True):
    expected=pack('<5I',2 if save else 1,len(doc),pos,slot,skipped)
    deadline=monotonic()+12
    while True:
        if g.read(0x100240,20)==expected:
            rows=g.screen()
            if rows[1].startswith(msg):
                break
        if monotonic()>deadline:
            raise AssertionError((msg,unpack('<5I',expected),unpack('<5I',g.read(0x100240,20)),g.screen()))
        sleep(.014)
    assert 'SEED 67' in rows[0] and 'No draft can run' in rows[23]
    assert g.read(0x117000,1488)==doc.ljust(1488,b'\0')
    if not save:
        assert not any(g.read(0x117000+1488,16384-1488))
    if not full:
        return
    lines=doc.split(b'\n')
    y=doc[:pos].count(10)
    x=len(doc[:pos].split(b'\n')[-1])
    status=g.read(0xb8000+3*160,160)[::2].decode('ascii')
    assert status[35:40]==f'{y+1:>2}:{x+1:>2}',status
    assert rows[3].endswith(' '+str(skipped)) and status[49]==str(slot or '-'),rows[3]
    page=y//13*13
    screen=g.read(0xb8000,4000)
    for i in range(13):
        row=page+i
        pixels=screen[(i+5)*160:(i+6)*160]
        if row>=len(lines):
            assert pixels[::2]==b' '*80
            continue
        line=lines[row].replace(b'\t',b'\x1a')
        assert pixels[0:8:2].strip()==str(row+1).encode()
        if y==row:
            if x==len(line):
                line+=b'_'
            assert pixels[(6+x)*2+1]==0x30
        assert pixels[12::2]==line.ljust(74,b' '),(row,line,pixels[12::2])
    check_frames(g)


@contextmanager
def run(body=BASE,flag=None,serial=SERIAL):
    global N
    d=t.Drive()
    d.body,d.serial,d.clock=body,serial,False
    with desk.boot(IMAGE if not flag else fixture(flag),scratch_disk=d) as g:
        g.file=d.p
        g.snap=lambda:g.file.read_bytes() if g.file else None
        start=monotonic()
        while g.read(0x7c00,32)!=IMAGE[:32]:
            assert monotonic()-start<60,g.screen()
            sleep(.06)
        verify(g,'Ready.')
        storage(g,body,0)
        yield g
        check_frames(g)
    N+=1


def load(g,i,doc,skipped=0,prev=False):
    snap,count=g.snap(),writes(g)[0]
    g.key('f4' if prev else 'f3')
    verify(g,'Loaded text',doc,0,i,skipped)
    storage(g,snap,count)


def boot_source(g,skipped=0):
    snap,count=g.snap(),writes(g)[0]
    g.key('f7')
    verify(g,'Boot source',SOURCE,skipped=skipped)
    storage(g,snap,count)


def clear(g):
    g.key('esc')
    verify(g,'Cleared.')


def save(g,i,doc,pos,skipped=0):
    snap,count=g.snap(),writes(g)[0]
    g.key('f2')
    verify(g,'SAVE',doc,pos,i,skipped,save=True)
    storage(g,snap,count)
    g.key('y')
    verify(g,'Saved text',doc,pos,i,skipped)
    storage(g,append(snap,i,doc),count+6)


def pages(g,msg,doc,slot):
    # Walk down the entire document, checking the visible page every time.
    pos=0
    for line in range(doc.count(10)):
        g.key('down')
        pos=doc.index(b'\n',pos)+1
        verify(g,msg,doc,pos,slot)
    assert doc[pos:]==b''
    g.key('pgup')
    verify(g,msg,doc,0,slot)


def original(g):
    boot_source(g)
    pages(g,'Boot source',SOURCE,0)
    g.key('end')
    first=SOURCE.index(b'\n')
    verify(g,'Boot source',SOURCE,first)
    g.key('left')
    g.key('backspace')
    draft=SOURCE[:first-2]+SOURCE[first-1:]
    verify(g,'Editing.',draft,first-2)
    g.key('1')
    draft=SOURCE[:first-2]+b'1'+SOURCE[first-1:]
    verify(g,'Editing.',draft,first-1)
    save(g,1,draft,first-1)
    return draft


def restore(g,draft):
    load(g,1,draft)
    g.key('end')
    g.key('left')
    g.key('left')
    g.key('delete')
    g.key('0')
    pos=SOURCE.index(b'\n')-1
    verify(g,'Editing.',SOURCE,pos)
    g.key('ret')
    verify(g,'Editing.',SOURCE[:pos]+b'\n'+SOURCE[pos:],pos+1)
    g.key('backspace')
    verify(g,'Editing.',SOURCE,pos)
    g.key('pgdn')
    verify(g,'Editing.',SOURCE,len(SOURCE))
    g.key('backspace')
    verify(g,'Editing.',SOURCE[:-1],len(SOURCE)-1)
    g.key('ret')
    verify(g,'Editing.',SOURCE,len(SOURCE))
    save(g,2,SOURCE,len(SOURCE))


def demo():
    with run() as g:
        draft=original(g)
        one=g.snap()
    with run(one) as g:
        restore(g,draft)
        two=g.snap()
    with run(two) as g:
        load(g,2,SOURCE)
        sleep(.09)
        g.capture('edit67-source')
        pages(g,'Loaded text',SOURCE,2)
        g.key('pgdn')
        verify(g,'Loaded text',SOURCE,len(SOURCE),2)
        sleep(.09)
        g.capture('edit67-end')
        g.key('f5')
        verify(g,'Run unavailable',SOURCE,len(SOURCE),2)
        clear(g)
        load(g,1,draft,prev=True)
        pages(g,'Loaded text',draft,1)
        storage(g,two,0)
    with run() as g:
        assert original(g)==draft
        clear(g)
        restore(g,draft)
        storage(g,two,12)
    print('matching disks',sha256(two).hexdigest(),'restored',sha256(SOURCE).hexdigest())


@lru_cache(None)
def fixture(flag):
    assert flag in ['TEST67_'+case+'='+v for case in ('CUT','VERIFY') for v in '123456']
    with TemporaryDirectory() as tmp:
        root=Path(tmp)
        cflags=next(z.split('=',1)[1].split() for z in Path('Makefile').read_text().splitlines()
                    if z.startswith('RECEIPT_CFLAGS '))
        more=['-fno-pie','-fno-asynchronous-unwind-tables','-fcf-protection=none',
              '-mgeneral-regs-only','-mno-red-zone']
        subprocess.run(['cc',*cflags,*more,'-DEDIT67','-D'+flag,'-c','x64/note66.c',
                        '-o',root/'variant.o'],check=True)
        subprocess.run(['ld','-T','x64/reconcile.ld','-o',root/'variant.elf',root/'variant.o'],check=True)
        subprocess.run(['objcopy','-O','binary','-j','.text',root/'variant.elf',root/'variant.bin'],check=True)
        blob=(root/'variant.bin').read_bytes()
        assert len(blob)<=8192 and IMAGE[0x4800:0x6800]==Path('build/edit67.bin').read_bytes().ljust(8192,b'\0')
        return IMAGE[:0x4800]+blob.ljust(8192,b'\0')+IMAGE[0x6800:]


def halted(g,reason):
    g.wait(lambda rows:rows[5].startswith('STOPPED') and rows[7]==reason and
           'HLT=1' in g.call('human-monitor-command',**{'command-line':'info registers'}))
    rows=g.screen()
    assert not any(g.read(0x117000,16384))
    snap,count=g.snap(),writes(g)[0]
    for k in ('f7','f2','y','f5','y'):
        g.key(k)
    sleep(.03)
    assert g.screen()==rows
    storage(g,snap,count)


def interrupted(kind):
    doc=b'(+ x 1)\n'
    start=append(BASE,1,doc)
    for boundary in range(1,7):
        with run(start,f'TEST67_{kind}={boundary}') as g:
            boot_source(g)
            g.key('f2')
            verify(g,'SAVE',SOURCE,0,2,save=True)
            g.key('y')
            halted(g,'Save unconfirmed.')
            storage(g,append(start,2,SOURCE,boundary),boundary)
            latest=g.snap()
        with run(latest) as g:
            if boundary<6:
                load(g,1,doc,1)
                clear(g)
                boot_source(g)
                save(g,3,SOURCE,0,1)
                clear(g)
                load(g,1,doc,1,True)
                clear(g)
                load(g,3,SOURCE,1)
                storage(g,append(latest,3,SOURCE),6)
                assert g.snap()[3584:6656]==latest[3584:6656]
            else:
                load(g,2,SOURCE)
                g.key('f2')
                verify(g,'Already saved',SOURCE,0,2)
                storage(g,latest,0)
            print('recovered',kind,boundary,'new slot' if boundary<6 else 'no write')


def typed():
    a=b'(? (< x 5)\n   (+ x 2)\n   (* x 3))\n'
    b=a.replace(b'(+ x 2)',b'(+ x 8)')
    with run() as g:
        g.type(a.decode())
        verify(g,'Editing.',a,len(a))
        save(g,1,a,len(a))
        g.key('pgup')
        g.key('down')
        g.key('end')
        g.key('left')
        g.key('backspace')
        g.key('8')
        pos=b.index(b'8')+1
        verify(g,'Editing.',b,pos)
        save(g,2,b,pos)
        snapshot=g.snap()
    with run(snapshot) as g:
        load(g,2,b)
        sleep(.11)
        g.capture('edit67-latest')
        clear(g)
        load(g,1,a,prev=True)
        sleep(.11)
        g.capture('edit67-prior')
        storage(g,snapshot,0)
        clear(g)
        g.type('(? x\n')
        verify(g,'Editing.',b'(? x\n',5)
        save(g,3,b'(? x\n',5)
        malformed=g.snap()
    with run(malformed) as g:
        load(g,3,b'(? x\n')
        g.key('f5')
        verify(g,'Run unavailable',b'(? x\n',0,3)
        storage(g,malformed,0)
    with run(snapshot) as g:
        load(g,2,b)
        storage(g,snapshot,0)
    print('two keyboard versions, non-running malformed document, complete old volume accepted')


def stopped_edit(g,doc,pos,slot=0):
    before=g.snap()
    verify(g,'Input refused.',doc,pos,slot)
    g.key('f2')
    g.key('y')
    sleep(.07)
    verify(g,'Input refused.',doc,pos,slot)
    storage(g,before,0)
    g.key('f8')
    verify(g,'Limit acknowledged.',doc,pos,slot)


def limits():
    for label,doc,key in [('column',b'z'*72,'a'),('lines',b'\n'*47,'ret'),
                          ('bytes',(b'x'*61+b'\n')*24,'a'),
                          ('join',b'x'*65+b'\n'+b'y'*8,'delete')]:
        with run(append(BASE,1,doc)) as g:
            load(g,1,doc)
            if label=='join':
                g.key('end')
                g.key(key)
                pos=65
            else:
                g.key(key)
                pos=0
            stopped_edit(g,doc,pos,1)
            print('limit refused',label,len(doc))
    with run() as g:
        g.type('z'*71+'\t')
        line=b'z'*71+b'\t'
        verify(g,'Editing.',line,72)
        g.key('x')
        stopped_edit(g,line,72)
        g.key('ret')
        save(g,1,line+b'\n',73)
        clear(g)
        load(g,1,line+b'\n')
        print('tab and line preserved after explicit acknowledgment')


def controls():
    src=b'(+ x 1)\n'
    with run() as g:
        g.key('f2')
        verify(g,'Empty document.')
        g.key('f3')
        verify(g,'No such')
        boot_source(g)
        g.key('f4')
        verify(g,'Clear the document',SOURCE)
        for key in ('esc','held','f10'):
            g.key('f2')
            verify(g,'SAVE',SOURCE,0,1,save=True)
            if key=='held':
                events=[dict(type='key',data=dict(down=down,key=dict(type='qcode',data='y')))
                        for down in [True,True,False]]
                g.call('input-send-event',events=events)
            else:
                g.key(key)
            if key=='f10':
                halted(g,'Session ended.')
            else:
                verify(g,'Save cancelled.',SOURCE)
            storage(g,BASE,0)
        print('empty, cancel, held confirmation, F10')
    full=BASE
    for i in range(1,5):
        full=append(full,i,src+bytes([48+i]))
    with run(full) as g:
        boot_source(g)
        g.key('f2')
        verify(g,'Journal full.',SOURCE)
        storage(g,full,0)
    with run(append(BASE,1,SOURCE,4)) as g:
        g.key('f3')
        verify(g,'No such',skipped=1)
        clear(g)
        boot_source(g)
        save(g,2,SOURCE,0,1)
    print('full journal and interrupted very first save')


def changes():
    old=append(BASE,1,b'x')
    source=append(old,2,b'4')
    for label,alternate in [('older changed',append(append(BASE,1,b'1'),2,b'4')),
                            ('newer',append(source,3,b'6')),
                            ('pending',append(source,3,SOURCE,1)),
                            ('marker',bytes(512)+source[512:]),
                            ('blank',BASE)]:
        with run(source) as g:
            boot_source(g)
            g.key('f2')
            verify(g,'SAVE',SOURCE,0,3,save=True)
            with g.file.open('r+b') as f:
                f.write(alternate)
                f.flush()
                os.fsync(f.fileno())
            g.key('y')
            halted(g,'Save unconfirmed.')
            storage(g,alternate,0)
        print('changed at preview',label)


def damage():
    data=append(BASE,1,SOURCE)
    def change(k,both=True):
        arr=bytearray(data)
        arr[512+k]^=1
        if both: arr[2048+k]^=1
        return bytes(arr)
    tests=[('missing',None),('capacity',data[:-512]),('marker',bytes(512)+data[512:]),
           ('role',data),('header',change(0)),('slot',change(8)),('part',change(9)),
           ('length mismatch',change(512+10)),('padding',change(1400)),('reserved',change(12)),
           ('torn seal',change(17,False)),('gap',data[:1024]+bytes(512)+data[1536:]),
           ('empty slot before record',append(BASE,2,SOURCE)),
           ('control byte',append(BASE,1,b'x\x1b')),('column',append(BASE,1,b'a'*73)),
           ('rows',append(BASE,1,b'\n'*48)),('nul',append(BASE,1,b'\0')),
           ('junk tail',data[:12799]+b'X'+data[12800:])]
    for label,body in tests:
        with run(body,serial=t.SERIAL if label=='role' else SERIAL) as g:
            for k in ('f3','f4'):
                g.key(k)
                verify(g,'Storage refused.')
                clear(g)
            boot_source(g)
            g.key('f2')
            verify(g,'Storage refused.',SOURCE)
            storage(g,body,0)
            print('invalid',label)


def main(names):
    for name in names:
        before=N
        if name in ('CUT','VERIFY'):
            interrupted(name)
        else:
            globals()[name]()
        print(name,N-before,'boots passed')
    assert IMAGE==Path('build/edit67.img').read_bytes()
    print(N,sha256(IMAGE).hexdigest())


if __name__=='__main__':
    names=['demo','CUT','VERIFY','typed','limits','controls','changes','damage']
    assert set(sys.argv[1:])<=set(names)
    main(sys.argv[1:] or names)
