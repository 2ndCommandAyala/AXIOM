"""Synthetic editor journals only. Observe writes even though none are allowed."""
from contextlib import contextmanager
from hashlib import sha256
from pathlib import Path
import os
import subprocess,sys
from struct import pack,unpack
from tempfile import TemporaryDirectory
from time import monotonic,sleep

import edit67_test as e
from edit67_test import SOURCE, BASE, desk, t, append, storage
from bootstrap import tree,emit
from audit import as_source

assert __debug__
IMAGE=Path('build/compile68.img').read_bytes()
assert IMAGE[0x2804:0x2804+1012]==SOURCE
N=0


def frames(g):
    return [unpack('<16Q',g.read(0x115d00+128*i,128)) for i in range(6)]


def inspect(g,sub=0):
    f=frames(g)
    for i in range(3):
        desk.trace(f[i],result=len(desk.BUILD))
    retained=bytearray(desk.RECORD)
    if g.stale:
        retained[4]^=1
    assert g.read(0x115000,1968)==retained*3
    assert not any(f[5]) and not any(g.read(0x100e50,16))
    assert g.read(0x100234,4)==pack('<I',sub)
    assert not any(g.read(0x100220,8))
    for a in (0x110000,0x112000,0x114000):
        assert not any(g.read(a,4096))
    ptes=unpack('<2048Q',g.read(0x1000,0x4000))
    assert not any(x&4 for x in ptes)
    assert all(not ptes[1536+i] for i in (272,274,276))
    for i in range(277,283):
        assert ptes[1536+i]&~0x60==(1<<63)+4096*i+3
    if not sub:
        assert not any(f[3]+f[4]) and not any(g.read(0x100e30,32))
    return f


def wait(g,state,prefix,offset=None):
    expiry=monotonic()+18
    while monotonic()<expiry:
        info=unpack('<6I',g.read(0x100240,24))
        if info[0]==state and (offset is None or info[3]==offset):
            rows=g.screen()
            if rows[2].startswith(prefix):
                return info,rows
        sleep(.018)
    raise AssertionError((prefix,state,info,g.screen(),frames(g)))


def stopped(g,reason,sub=0):
    limit=monotonic()+15
    while 'HLT=1' not in g.call('human-monitor-command',**{'command-line':'info registers'}):
        assert monotonic()<limit,(reason,g.screen())
        sleep(.02)
    assert g.screen()[2].startswith('STOPPED') and g.screen()[5]==reason,g.screen()
    assert not any(g.read(0x115000+1968,1360)) and not any(g.read(0x116000,5*4096))
    assert not any(g.read(0x100240,24))
    return inspect(g,sub)


@contextmanager
def boot(body,flag=None,serial=e.SERIAL):
    global N
    drive=t.Drive()
    drive.body,drive.serial,drive.clock=body,serial,False
    with desk.boot(IMAGE if not flag else variant(flag),scratch_disk=drive) as g:
        g.file=drive.p
        g.stale=flag=="68_STALE=1"
        g.snap=lambda:g.file.read_bytes() if g.file else None
        limit=monotonic()+60
        while g.read(0x7c00,32)!=IMAGE[:32]:
            assert monotonic()<limit
            sleep(.05)
        wait(g,1,'Select')
        inspect(g)
        storage(g,body,0)
        g.expected=body
        yield g
        storage(g,g.expected,0)
    N+=1


def pages(doc):
    starts=[0]
    k=0
    for i,c in enumerate(doc,1):
        k+=c==10
        if k==13 and i<len(doc):
            starts.append(i)
            k=0
    return starts


def preview(g,doc,slot=1,prev=False,early=False):
    g.key('f4' if prev else 'f3')
    for start in pages(doc):
        if start:
            g.key('pgdn')
        info,_=wait(g,2,'SOURCE',start)
        assert info==(2,slot,len(doc),start,0,0),info
        assert g.read(0x117000,len(doc))==doc
        view=g.read(0xb8000+800,13*160)[::2]
        expected=[line.replace(b'\t',b'\x1a').replace(b'\n',b'$') for line in doc[start:].splitlines(True)[:13]]
        assert view==b''.join((b'  '+line).ljust(80) for line in expected).ljust(13*80)
        if early and start==0 and len(pages(doc))>1:
            g.key('f6')
            sleep(.06)
            wait(g,2,'SOURCE',start)
    g.key('f6')
    wait(g,3,'CONFIRM',start)
    inspect(g)


def accept(g,doc,name=None):
    if name=='example':
        sleep(.1)
        g.capture('compile68-review')
    product=emit(tree(doc))
    assert product==as_source(SOURCE,doc)
    g.key('y')
    info,rows=wait(g,4,'BUILD CHECKED')
    assert info[4:]==(len(product),0)
    assert rows[13]==product[:16].hex(' ').upper(),rows
    assert rows[8].startswith('Same' if product==desk.BUILD else 'Different')
    f=inspect(g,1)
    for i in [3,4]:
        desk.trace(f[i],result=len(product))
        assert g.read(0x100e00+16*i,2)==bytes([i,3])
    record=(pack('<H',len(product))+product).ljust(656,b'\0')
    assert g.read(0x115000+1968,1360)==(record*2).ljust(1360,b'\0')
    assert not any(g.read(0x116000,5*4096))
    if name:
        sleep(.12)
        g.capture('compile68-'+name)
    g.key('f5')
    sleep(.06)
    wait(g,4,'BUILD CHECKED')
    g.key('esc')
    stopped(g,'Output erased.',1)
    return product


def checker():
    with TemporaryDirectory(dir="build") as tmp:
        exe=Path(tmp)/'verify'
        subprocess.run(['cc','-std=c11','-Os','-Wall','-Wextra','-Werror',
                        '-ffunction-sections','-fdata-sections','-Wl,--gc-sections',
                        'x64/compile68_check.c','-o',exe],check=True)
        assert 'boot61' not in subprocess.check_output(['nm',exe],text=True)
        subprocess.run([exe],input=SOURCE+desk.RECORD,check=True)


def demo():
    with e.run() as g:
        edited=e.original(g)
        one=g.snap()
    with e.run(one) as g:
        e.restore(g,edited)
        two=g.snap()
    assert two==append(append(BASE,1,edited),2,SOURCE)
    print('disk',sha256(two).hexdigest())
    with boot(two) as g:
        preview(g,SOURCE,2,early=True)
        a=accept(g,SOURCE,'original')
    with boot(two) as g:
        preview(g,edited,1,prev=True)
        b=accept(g,edited,'edited')
    assert a==desk.BUILD and a!=b and b not in IMAGE
    print('bytecode',len(a),sha256(a).hexdigest(),len(b),sha256(b).hexdigest())
    with boot(two) as g:
        g.key('y')
        sleep(.09)
        wait(g,1,'Select')
        g.key('f10')
        stopped(g,'Session ended.')


def large68():
    # Keep each whitespace run short enough for the unmodified bootstrap.
    room=1488-len(SOURCE)
    padded=[]
    for row in SOURCE.splitlines(True):
        extra=min(room,22,73-len(row))
        padded.append(b' '*extra+row)
        room-=extra
    assert not room
    return b''.join(padded)


def capacity68(x):
    # 214 leaves, 213 additions. One x instead of #0 saves one byte.
    def expr(n,variable):
        if n==1:
            return b'x' if variable else b'0'
        return b'(+ '+expr(n//2,variable)+b' '+expr(n-n//2,False)+b')'
    import textwrap
    doc=b'\n'.join(s.encode() for s in textwrap.wrap(expr(214,x).decode(),65))
    assert len(doc)<=1488 and len(emit(tree(doc)))==641-x
    return doc


def documents():
    docs=[b'x',b'000255',b'(+ x 2)',b'(* (- 7 4) (+ x 1))',b'(; (e 13) (f x))',
          b'(r x)',b'(? (< x 2) (s 0 5) (g 0))',b'(i 0)',b'(- 0 1)',b'(= 5 5)',
          b'(+\tx\n 2)',b'(? x (? x 0 1) (? x 2 3))',b' '*34+b'(+ x 2)'+b' '*31,
          SOURCE.replace(b'\n',b'\n\n',16),capacity68(True),large68()]
    assert len(docs[-1])==1488
    for i,doc in enumerate(docs):
        print('test document',i,len(doc),len(emit(tree(doc))))
        with boot(append(BASE,1,doc)) as g:
            preview(g,doc)
            accept(g,doc,'example' if i==2 else None)
    print('additional documents',len(docs))
    for doc in [b'(r',b')',b'(+ x)',b'256',b'xx',b'\n\t',b'x x',b'(@ x)',b'(+ x 2 3)',
                b'1x',b'(* 256 0)',b'( f 2)']:
        try:
            tree(doc)
        except ValueError:
            pass
        else:
            raise AssertionError(doc)
        with boot(append(BASE,1,doc)) as g:
            preview(g,doc)
            g.key('y')
            f=stopped(g,'Compiler refused the document.',1)
            desk.trace(f[3],result=0)
            assert not any(f[4])
    print('malformed documents',12)
    for doc in [b'9'+b' '*71,capacity68(False)]:
        tree(doc)  # syntax is valid, the worker has bounded resources
        with boot(append(BASE,1,doc)) as g:
            preview(g,doc)
            g.key('y')
            f=stopped(g,'Compiler refused the document.',1)
            desk.trace(f[3],result=0)
            assert not any(f[4])
    print('valid but over budget',2)


def controls():
    simple=b'(+ x 2)'
    data=append(BASE,1,simple)
    for slot in range(6):
        with boot(append(BASE,1,simple,slot) if slot else BASE) as g:
            g.key('f3')
            wait(g,1,'No such')
            inspect(g)
    for count in range(1,6):
        with boot(append(data,2,SOURCE,count)) as g:
            preview(g,simple)
            accept(g,simple)
    print('empty and partial-only 6, previous complete with partial tail 5')
    for alt,serial in [(None,e.SERIAL),(data,t.SERIAL),(bytes(512)+data[512:],e.SERIAL),
                       (data[:1024]+bytes(512)+data[1536:],e.SERIAL),
                       (data[:2065]+b'z'+data[2066:],e.SERIAL),
                       (append(BASE,1,b'x'*73),e.SERIAL),(append(BASE,2,b'x'),e.SERIAL)]:
        with boot(alt,serial=serial) as g:
            g.key('f3')
            stopped(g,'Storage refused.')
    print('invalid storage 7')
    pair=append(data,2,b'4')
    for alt in [data,append(pair,3,b'8',1),append(data,2,b'5'),
                append(append(BASE,1,b'3'),2,b'4'),bytes(512)+pair[512:]]:
        with boot(pair) as g:
            preview(g,b'4',2)
            with g.file.open('r+b') as h:
                h.write(alt)
                h.flush()
                os.fsync(h.fileno())
            g.expected=alt
            g.key('y')
            stopped(g,'Source or compiler changed.')
    print('changes during preview 5')
    with boot(data) as g:
        for key in ['f5','f2','y','f6']:
            g.key(key)
            sleep(.04)
            wait(g,1,'Select')
            inspect(g)
        for key in ['esc','shift+y','n']:
            preview(g,simple)
            g.key(key)
            wait(g,1,'Review cancelled.')
            inspect(g)
            assert not any(g.read(0x116000,5*4096))
        preview(g,simple)
        g.key('f10')
        stopped(g,'Session ended.')
    with boot(data) as g:
        preview(g,simple)
        def press(down):
            return dict(type='key',data=dict(down=down,key=dict(type='qcode',data='y')))
        g.call('input-send-event',events=[press(True)])
        sleep(.08)
        wait(g,3,'CONFIRM')
        inspect(g)
        g.call('input-send-event',events=[press(True),press(False)])
        wait(g,1,'Review cancelled.')
        inspect(g)
    with boot(data) as g:
        preview(g,simple)
    with boot(data) as g:
        g.key('y')
        sleep(.06)
        wait(g,1,'Select')
        inspect(g)
        g.key('f10')
        stopped(g,'Session ended.')
    print('keyboard, held/repeated confirmation and restart 4')


def variant(flag):
    with TemporaryDirectory() as tmp:
        path=Path(tmp)/'trial.img'
        subprocess.run(['nasm',*t.FLAGS,'-DEDIT67=1','-DCOMPILE68=1',
                        '-DTEST_'+flag,'-f','bin','-Werror','-w-reloc-abs-word',
                        '-o',path,'x64/boot.asm'],check=True)
        blob=path.read_bytes()
        assert len(blob)==len(IMAGE) and blob!=IMAGE
        assert blob[0x2400:]==IMAGE[0x2400:]
        return blob


def faults():
    doc=b'(+ x 2)'
    data=append(BASE,1,doc)
    with boot(data,'68_STALE=1') as g:
        preview(g,doc)
        g.key('y')
        stopped(g,'Source or compiler changed.')
        print('stopped 68_STALE before dispatch')
    for flag,reason,phase,disposition,vector in [
            ('68_SNAPSHOT=1','Output or source refused.',4,3,32),
            ('LISP_PROGRAM=1','Safety stop.',4,3,32),
            ('68_BOTH=1','Output or source refused.',4,3,32),
            *[(label+'='+str(i),reason,i,disposition,vec)
              for label,reason,disposition,vec in [
                  ('CLOCK_SPIN','Compiler timeout.',4,40),
                  ('CLOCK_LATE','Safety stop.',5,32),
                  ('68_FORBIDDEN','Safety stop.',6,14)]
              for i in (3,4)]]:
        with boot(data,flag) as g:
            preview(g,doc)
            g.key('y')
            f=stopped(g,reason,1)
            clocks=g.read(0x100e00,96)
            current=clocks[16*phase:16*phase+16]
            assert (current[0],current[1],current[12])==(phase,disposition,vector),current.hex()
            if phase==3:
                assert not any(f[4]) and not any(clocks[64:])
            else:
                desk.trace(f[3],result=4)
            if disposition==3:
                desk.trace(f[4],result=4)
            if disposition==4:
                desk.trace(f[phase],vector=40)
            if disposition==6:
                desk.trace(f[phase],vector=14,error=5)
                assert f[phase][10]==0x118000
            print('stopped',flag,reason,phase,disposition,vector)


if __name__=='__main__':
    groups=dict(checker=checker,demo=demo,documents=documents,controls=controls,faults=faults)
    for name in sys.argv[1:] or groups:
        before=N
        groups[name]()
        print(name,N-before,'build desk boots passed')
    print(N,'desk boots and',e.N,'editor boots;',sha256(IMAGE).hexdigest())
