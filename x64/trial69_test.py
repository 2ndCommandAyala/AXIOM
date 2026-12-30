"""Offline candidate trials. All media are temporary, synthetic regular files."""
from contextlib import contextmanager
from hashlib import sha256
from pathlib import Path
from struct import pack,unpack
from tempfile import TemporaryDirectory
from time import sleep,monotonic
import os,subprocess,sys
import compile68_test as b
from compile68_test import e,desk,t,append,BASE,storage,inspect,preview,wait,stopped
from bootstrap import B,TAB,emit,tree
from audit import as_source

assert __debug__
IMAGE=Path('build/trial69.img').read_bytes()
PREFIX=b'(+ (= (i (g 0)) 44)\n'
NEW=B.replace(TAB,PREFIX+TAB+b')')
BAD=NEW.replace(b'   (; (r 2)',b'   (? (= (i 0) 120) (; (e 35) (e 0))\n   (; (r 2)',1)
BAD=BAD.replace(b'(f 1)))\n',b'(f 1))))\n',1)
CODE=emit(tree(NEW))
assert NEW!=B and as_source(B,NEW)==as_source(NEW,NEW)==CODE
assert emit(tree(BAD))==as_source(BAD,BAD) and as_source(BAD,b'x')==b'#\0'
assert CODE not in IMAGE and NEW not in IMAGE
assert max(map(len,BAD.splitlines()))<=72
desk.MAP[',']='comma'
N=0


def fixture(flags):
    with TemporaryDirectory() as tmp:
        path=Path(tmp)/'trial.img'
        subprocess.run(['nasm',*t.FLAGS,'-DEDIT67=1','-DCOMPILE68=1','-DTRIAL69=1',
                        *['-DTEST_'+v for v in flags.split()],'-f','bin','-Werror',
                        '-w-reloc-abs-word','-o',path,'x64/boot.asm'],check=True)
        blob=path.read_bytes()
        assert blob!=IMAGE and len(blob)==len(IMAGE) and blob[0x2400:]==IMAGE[0x2400:]
        return blob


@contextmanager
def boot(doc=NEW,flag='',body=None):
    global N
    drive=t.Drive()
    drive.body,drive.serial,drive.clock=body if body is not None else append(BASE,1,doc),e.SERIAL,False
    with desk.boot(fixture(flag) if flag else IMAGE,scratch_disk=drive) as g:
        g.file=drive.p
        g.stale=False
        g.snap=lambda:g.file.read_bytes()
        g.expected=drive.body
        g.doc=doc
        g.sub=0
        limit=monotonic()+60
        while g.read(0x7c00,32)!=IMAGE[:32]:
            assert monotonic()<limit
            sleep(.04)
        wait(g,1,'Select')
        inspect(g)
        assert not any(g.read(0x100258,12))
        storage(g,g.expected,0)
        yield g
        storage(g,g.expected,0)
    N+=1


def record(code):
    return (pack('<H',len(code))+code).ljust(656,b'\0')


def mode(g):
    return unpack('<3I',g.read(0x100258,12))


def translate(g):
    preview(g,g.doc)
    g.key('y')
    wait(g,4,'BUILT')
    g.sub=1
    f=inspect(g,1)
    out=emit(tree(g.doc))
    assert g.read(0x115000+1968,1312)==record(out)*2
    assert not any(g.read(0x117c00,656)) and mode(g)==(0,0,0)
    for j in [3,4]:
        desk.trace(f[j],result=len(out))


def confirm(g):
    translate(g)
    g.key('f9')
    wait(g,5,'TRIAL   /')
    inspect(g,1)
    assert mode(g)==(0,0,0)


def screen(g,original=False,n=0):
    deadline=monotonic()+8
    while monotonic()<deadline:
        state=unpack('<5I',g.read(0x100240,20))
        if state[0]==(7 if original else 6) and state[4]==n:
            rows=g.screen()
            assert rows[2].startswith('BOOT ONLY' if original else 'TRIAL ACTIVE'),rows
            return rows
        if state[0]==0 and g.screen()[2].startswith('STOPPED'):
            break
        sleep(.01)
    raise AssertionError((state,g.screen(),mode(g),g.read(0x100e30,16).hex()))


def cleared(g):
    assert mode(g)==(4,0,0) and not any(g.read(0x115000+1968,1360))
    assert not any(g.read(0x116000,5*4096))


def enter(g):
    confirm(g)
    g.key('y')
    assert screen(g)[5]=='Two self builds matched.'
    g.sub+=2
    f=inspect(g,g.sub)
    out=emit(tree(g.doc))
    desk.trace(f[3],result=len(out))
    assert mode(g)==(3,0,2) and g.read(0x117c00,656)==record(out)
    assert g.read(0x115000+1968,1312)==record(out)*2
    assert g.read(0x100e30,2)==bytes([3,3])
    assert not any(g.read(0x116000,4096))


def send(g,line,original=False):
    assert 1<=len(line)<=72
    g.type(line.decode())
    assert screen(g,original,len(line))[14]==line.decode().replace('\t','\x1a')+'_'
    g.key('ret')
    g.sub+=1


def check(g,line,original=False):
    expected=emit(tree(line,b' \t\n' if original else b' \t\n,'))
    assert as_source(B if original else g.doc,line)==expected
    send(g,line,original)
    rows=screen(g,original)
    assert rows[5]=='Translation checked. Not executed.' and rows[9]==expected[:16].hex(' ').upper(),rows
    assert g.read(0x116000,4096)==record(expected).ljust(4096,b'\0')
    assert mode(g)==((4,0,0) if original else (3,0,2))
    assert g.read(0x100e30,2)==bytes([3,3])
    desk.trace(inspect(g,g.sub)[3],result=len(expected))
    return expected


def finish(g):
    g.key('f10')
    stopped(g,'Session ended.',g.sub)
    assert not any(mode(g))


def example():
    with e.run() as g:
        e.boot_source(g)
        start=B.index(TAB)
        for _ in range(B[:start].count(10)):
            g.key('down')
            sleep(.01)
        for _ in range(start-B.rfind(b'\n',0,start)-1):
            g.key('right')
            sleep(.01)
        e.verify(g,'Boot source',B,start)
        g.key('ret')
        g.key('left')
        g.type(PREFIX[:-1].decode())
        g.key('right')
        for _ in TAB:
            g.key('right')
            sleep(.01)
        g.type(')')
        pos=start+len(PREFIX)+len(TAB)+1
        e.verify(g,'Editing.',NEW,pos)
        e.save(g,1,NEW,pos)
        body=g.snap()
        assert body==append(BASE,1,NEW)
    print('keyboard journal',sha256(body).hexdigest(),len(NEW),len(CODE),sha256(CODE).hexdigest())
    with boot(body=body) as g:
        enter(g)
        assert check(g,b'(+ x,2)')==b'x#\x02+'
        sleep(.12)
        g.capture('trial69-accepted')
        g.key('f4')
        assert screen(g,True)[5]=='Manual rollback.'
        cleared(g)
        send(g,b'(+ x,2)',True)
        assert screen(g,True)[5]=='Original refused the input.'
        cleared(g)
        desk.trace(inspect(g,g.sub)[3],result=0)
        sleep(.12)
        g.capture('trial69-rollback')
        check(g,b'(+ x 2)',True)
        finish(g)
    print('comma syntax accepted only during trial, original restored')


def fallback(g,prefix,vector=32,disposition=3,err=0):
    assert screen(g,True)[5]==prefix,g.screen()
    cleared(g)
    f=inspect(g,g.sub)[3]
    desk.trace(f,vector=vector,error=err)
    clock=g.read(0x100e30,16)
    assert clock[:2]==bytes([3,disposition]) and clock[12]==vector
    if vector==14:
        assert f[10]==0x118000
    if prefix.startswith('Wrong') and g.doc==BAD:
        # A real self-reproducing compiler emits literal zero instead of x.
        assert f[7]==2 and (f[15]&65535)==35
    check(g,b'(+ x 2)',True)
    finish(g)


def faults():
    with boot(BAD) as g:
        enter(g)
        check(g,b'(+ x,2)')
        send(g,b'x')
        fallback(g,'Wrong translation. No retry.')
    print('candidate rebuilt itself, passed a first input and miscompiled x; fallback verified')
    for flag,reason,count,vector,disposition,err in [
            ('69_CAND 69_SPIN','Candidate stopped. No retry.',2,40,4,0),
            ('69_CAND','Candidate stopped. No retry.',2,14,6,5),
            ('69_CORRUPT=1','Rebuild differed. No retry.',2,32,3,0),
            ('69_CORRUPT=2','Rebuild differed. No retry.',3,32,3,0),
            ('CLOCK_LATE=3 69_MODE=1','Candidate stopped. No retry.',2,32,5,0),
            ('CLOCK_LATE=3 69_MODE=2','Candidate stopped. No retry.',3,32,5,0)]:
        with boot(flag=flag) as g:
            confirm(g)
            g.key('y')
            g.sub=count
            fallback(g,reason,vector,disposition,err)
        print('discarded',flag,vector,disposition)
    for flag,reason,disposition in [
            ('69_CORRUPT=3','Wrong translation. No retry.',3),
            ('CLOCK_LATE=3 69_MODE=3','Candidate stopped. No retry.',5)]:
        with boot(flag=flag) as g:
            enter(g)
            send(g,b'(+ x,2)')
            fallback(g,reason,32,disposition)
        print('rejected fresh output',flag)
    for text in [b'(r x)',b'(+ x 2)',b'(f 0)']:
        with boot(text) as g:
            confirm(g)
            g.key('y')
            g.sub=2
            fallback(g,'Candidate stopped. No retry.')
    with boot() as g:
        enter(g)
        send(g,b'(+ 3,256)')
        fallback(g,'Candidate stopped. No retry.')
    with boot(flag='69_CORRUPT=4') as g:
        enter(g)
        g.key('f4')
        screen(g,True)
        send(g,b'(+ x 2)',True)
        stopped(g,'Invalid original output.',g.sub)
    print('restricted non-compilers, invalid fresh line and corrupted fallback checked')


def change(g,alt):
    with g.file.open('r+b') as f:
        f.write(alt)
        f.flush()
        os.fsync(f.fileno())
    g.expected=alt


def controls():
    for key in ('y','esc','f10'):
        with boot() as g:
            translate(g)
            g.key(key)
            stopped(g,'Trial cancelled.',g.sub)
    for key in ('esc','n','shift+y','held'):
        with boot() as g:
            confirm(g)
            if key=='held':
                events=[dict(type='key',data=dict(down=d,key=dict(type='qcode',data='y')))
                        for d in [True,True,False]]
                g.call('input-send-event',events=events)
            else:
                g.key(key)
            stopped(g,'Trial cancelled.',g.sub)
    for state in ('review','trial','line'):
        with boot() as g:
            alt=append(BASE,1,BAD)
            if state=='review':
                preview(g,NEW)
                change(g,alt)
                g.key('y')
                stopped(g,'Source or compiler changed.')
            elif state=='trial':
                confirm(g)
                change(g,alt)
                g.key('y')
                stopped(g,'Review binding lost.',1)
            else:
                enter(g)
                change(g,alt)
                g.type('x')
                screen(g,False,1)
                g.key('ret')
                stopped(g,'Review binding lost.',3)
    with boot(B) as g:
        preview(g,B)
        g.key('y')
        stopped(g,'Invalid or unchanged candidate.',1)
    with boot(body=append(BASE,1,NEW,5)) as g:
        g.key('f3')
        wait(g,1,'No such')
        inspect(g)
    with boot() as g:
        enter(g)
        check(g,b'x')
        g.type('1'*73)
        stopped(g,'Input refused.',4)
    with boot() as g:
        enter(g)
        check(g,b'x')
        # End the emulator with the trial still active.
        body=g.snap()
    with boot(body=body) as g:
        for key in ('y','f9','y','ret'):
            g.key(key)
            sleep(.04)
            wait(g,1,'Select')
            inspect(g)
        assert mode(g)==(0,0,0)
        finish(g)
    print('cancel, replay, changed versions, incomplete, unchanged, limit and restart checked')


def fresh(seed):
    import random
    rnd=random.Random(seed)
    def expr(depth,comma):
        if not depth or rnd.randrange(5)==0:
            return rnd.choice(['x',str(rnd.randrange(256))])
        op=rnd.choice('+-*=<;?')
        sep=',' if comma else ' '
        return '('+op+' '+sep.join(expr(depth-1,comma) for _ in range(3 if op=='?' else 2))+')'
    lines=[]
    for comma in [False,True]:
        for _ in range(32):
            while True:
                doc=expr(rnd.randint(1,3),comma).encode()
                if doc.startswith(b'(') and doc not in lines and len(doc)<=72:
                    break
            lines.append(doc)
    assert len(set(lines))==64 and sum(b',' in line for line in lines)==32
    rnd.shuffle(lines)
    with boot() as g:
        enter(g)
        for index,line in enumerate(lines):
            code=check(g,line)
            print('checked',index,line.hex(),code.hex())
        g.key('f4')
        screen(g,True)
        cleared(g)
        for line in lines:
            if b',' in line:
                send(g,line,True)
                assert screen(g,True)[5]=='Original refused the input.'
                desk.trace(inspect(g,g.sub)[3],result=0)
                cleared(g)
            else:
                check(g,line,True)
        finish(g)
    print('seed',seed,'64 distinct programs, 32 shared and 32 candidate-only')


if __name__=='__main__':
    groups={'example':example,'controls':controls,'faults':faults}
    if len(sys.argv)==3 and sys.argv[1]=='fresh':
        fresh(int(sys.argv[2]))
    else:
        for name in sys.argv[1:] or groups:
            before=N
            groups[name]()
            print(name,N-before,'trial boots passed')
    print(N,'trial boots and',e.N,'editor boots;',sha256(IMAGE).hexdigest())
