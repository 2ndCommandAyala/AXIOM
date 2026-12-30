"""Read-only local console. QMP sends key events and inspects, never writes RAM."""
from contextlib import contextmanager
from pathlib import Path
from random import Random
from struct import pack,unpack_from
import os
import socket
import subprocess
import sys
from tempfile import TemporaryDirectory
from time import monotonic,sleep
from hashlib import sha256
from library_test import Guest

sys.path.insert(0,str(Path('lisp').resolve()))
from bootstrap import B,emit,tree

IMAGE=Path('build/desk.img')
ORIGINAL=IMAGE.read_bytes()
assert ORIGINAL[0x2400:0x3400]==Path('build/bootstrap.dat').read_bytes()
assert not any(ORIGINAL[0x3400:])
MAP={' ':'spc','(':'shift+9',')':'shift+0','*':'shift+8','+':'shift+equal',
     '-':'minus','?':'shift+slash','<':'shift+comma','=':'equal',';':'semicolon',
     '\t':'tab','\n':'ret','\b':'backspace','\x1b':'esc'}


class Console(Guest):
    def read(self,addr,size):
        dest=self.root/'mem'
        self.call('pmemsave',val=addr,size=size,filename=str(dest))
        return dest.read_bytes()

    def screen(self):
        b=self.read(0xb8000,4000)[::2]
        return [b[i:i+80].decode('ascii','replace').strip() for i in range(0,2000,80)]

    def wait(self,test):
        limit=monotonic()+6
        while True:
            rows=self.screen()
            if test(rows):
                return rows
            if monotonic()>=limit:
                raise TimeoutError((rows,self.call('human-monitor-command',**{'command-line':'info registers'})[:600]))
            sleep(.01)

    def key(self,keys):
        names=keys.split('+')
        events=[dict(type='key',data=dict(down=down,key=dict(type='qcode',data=name)))
                for down,order in [(True,names),(False,reversed(names))] for name in order]
        self.call('input-send-event',events=events)

    def type(self,text):
        for ch in text:
            self.key(MAP.get(ch,ch))
            sleep(.003)

    def capture(self,name):
        self.call('screendump',filename=str(Path('build',name+'.ppm').resolve()))


@contextmanager
def boot(blob=ORIGINAL,*,scratch_disk=None):
    with TemporaryDirectory() as tmp:
        root=Path(tmp)
        qmp=root/'qmp'
        path=root/'guest.img'
        path.write_bytes(blob)
        vga='VGA'
        if 'SEABIOS' in os.environ:
            vga+=',romfile='+str(Path(os.environ['SEABIOS']).with_name('vgabios-stdvga.bin'))
        args=[os.getenv('QEMU','qemu-system-x86_64'),'-machine','pc,accel=tcg','-cpu','qemu64',
              '-m','32M','-display','none','-monitor','none','-vga','none','-device',vga,
              '-serial','none','-parallel','none','-nic','none','-no-reboot','-boot','a',
              '-drive',f'file={path},if=floppy,format=raw,readonly=on',
              '-qmp',f'unix:{qmp},server=on,wait=off']
        for env,flag in [('SEABIOS','-bios'),('QEMU_DATA','-L')]:
            if env in os.environ:
                args.extend([flag,os.environ[env]])
        if scratch_disk is not None:
            scratch_disk.attach(root,args)
        with subprocess.Popen(args,stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL) as p:
            try:
                limit=monotonic()+5
                # A bound path can precede listen(). Retry only the
                # initial connect, never a QMP operation or a keystroke.
                while True:
                    sock=socket.socket(socket.AF_UNIX)
                    sock.settimeout(5)
                    try:
                        sock.connect(str(qmp))
                        break
                    except (FileNotFoundError,ConnectionRefusedError):
                        sock.close()
                        if p.poll() is not None or monotonic()>=limit:
                            raise
                        sleep(.01)
                    except BaseException:
                        sock.close()
                        raise
                with sock:
                    g=Console(p,sock,root)
                    try:
                        yield g
                    finally:
                        g.reader.close()
                assert path.read_bytes()==blob
            finally:
                if p.poll() is None:
                    p.terminate()
                p.wait(timeout=5)


READY='READY   /   72 characters maximum'
BAD='Input refused. Check the number, expression and length.'
STOP='Safety stop. No further program will run.'
SYNTAX='Compiler refused the program.'
RUNTIME='Program stopped: invalid operation or resource limit.'
TIMEOUT='Program stopped by the timer.'
BUILD=emit(tree(B))
RECORD=(pack('<H',len(BUILD))+BUILD).ljust(656,b'\0')


def inspect(g,compiler=True):
    assert g.read(0x110000,4096)==g.read(0x112000,4096)==g.read(0x114000,4096)==bytes(4096)
    assert g.read(0x116000,4096)==bytes(4096)
    assert g.read(0x115000+1968,1360)==bytes(1360)
    assert g.read(0x100220,8)==bytes(8)
    if compiler:
        assert g.read(0x115000,1968)==RECORD*3
    tables=unpack_from('<2048Q',g.read(0x1000,0x4000))
    assert not any(e&4 for e in tables)
    assert all(not tables[1536+n] for n in [272,274,276])
    assert tables[1536+184]&~0x60==0x80000000000b801b
    return [unpack_from('<16Q',g.read(0x115d00+i*128,128)) for i in range(6)]


def trace(rows,vector=32,error=0,result=None):
    v,err,pc,cs,flags,sp,ss,val,code,stack,*_=rows
    assert (vector,error)==(v,err),rows
    assert (cs,ss)==(0x33,0x3b) and flags&0x3200==0x200
    assert code&~0x60==0x110005 and stack&~0x60==0x8000000000112007
    if result is not None:
        assert val==result
    if vector==32:
        assert sp==0x113000 and 0x110000<=pc<0x111000


def ready(g):
    rows=g.wait(lambda r:r[9]==READY or r[9].startswith('STOPPED'))
    if rows[9]!=READY:
        raise AssertionError(('startup stop',rows,[f[:8] for f in inspect(g,False)[:3]]))
    assert '3 matching builds' in rows[3] and rows[10]=='_' and rows[17]=='Submitted:  0'
    assert rows[14]=='No program submitted.'
    frames=inspect(g)
    for f in frames[:3]:
        trace(f,result=len(BUILD))
    assert not any(any(f) for f in frames[3:])
    g.count=0


def expect(g,feedback):
    rows=g.wait(lambda r:r[9]==READY and r[14]==feedback and
                r[17]==f'Submitted:  {g.count}' and r[10]=='_')
    assert '3 matching builds' in rows[3]
    assert int.from_bytes(g.read(0x100234,4),'little')==g.count
    return inspect(g)


def submit(g,line,feedback,typed=False):
    if not typed:
        g.type(line)
    g.wait(lambda r:r[10]==line.replace('\t','\x1a')+'_')
    g.key('ret')
    g.count+=1
    frames=expect(g,feedback)
    if feedback==SYNTAX:
        trace(frames[3],result=0)
        assert not any(any(f) for f in frames[4:])
    else:
        src=line.split(' ',1)[1].encode()
        for f in frames[3:5]:
            trace(f,result=len(emit(tree(src))))
        if feedback==TIMEOUT:
            trace(frames[5],40)
        elif feedback==RUNTIME:
            trace(frames[5],result=0)
        else:
            trace(frames[5],result=(1<<32)+int(feedback.split()[1]))


def stopped(g,expected=STOP,compiler=True):
    rows=g.wait(lambda r:r[9].startswith('STOPPED') and r[14]==expected)
    assert rows[10]==''
    frames=inspect(g,compiler)
    regs=g.call('human-monitor-command',**{'command-line':'info registers'})
    assert 'CPL=0' in regs and 'HLT=1' in regs
    g.type('55 x\n')
    sleep(.08)
    assert g.screen()==rows and inspect(g,compiler)==frames
    return frames


def session():
    from lisp_test import interpret
    rng=Random(4101)
    digest=sha256()
    with boot() as g:
        ready(g)
        g.type('40 (+ x 3\b2)')
        g.wait(lambda r:r[10]=='40 (+ x 2)_')
        g.capture('desk-input')
        submit(g,'40 (+ x 2)','Value: 42',True)
        g.capture('desk-output')
        g.type('6 (* x x)\x1b')
        expect(g,'Cleared.')
        for bad in ['', ' x','0','4 ','5  \t','4294967296 x','a x','-1 x']:
            g.type(bad+'\n')
            expect(g,BAD)
        full='7 x'+' '*69
        g.type(full+'x')
        g.wait(lambda r:r[9].startswith('INPUT REFUSED'))
        g.type('\b\n')
        expect(g,BAD)
        submit(g,full,'Value: 7')
        g.type('7 x')
        g.key('left')
        g.wait(lambda r:r[9].startswith('INPUT REFUSED'))
        g.key('esc')
        expect(g,'Cleared.')
        submit(g,'0 (+ x)',SYNTAX)
        submit(g,'0 (- x 1)','Value: 4294967295')
        submit(g,'7 (g 8)',RUNTIME)
        submit(g,'4294967295 (+ x 1)','Value: 0')
        submit(g,'6 (? x (* x (r (- x 1))) 1)','Value: 720')
        submit(g,'1 (r x)',RUNTIME)
        submit(g,'123 (; (s 2 x) (g 2))','Value: 123')
        submit(g,'1 (g 2)','Value: 0')
        submit(g,'10 (? (= x 10) (+\tx 3) (f 0))','Value: 13')
        before=g.count
        lines=set()
        for _ in range(40):
            x=rng.getrandbits(32)
            a,b,c=[rng.randrange(256) for _ in range(3)]
            op=rng.choice(['+','-','*'])
            expr=f'(? (< ({op} x {a}) x) (- x {b}) (+ x {c}))'
            arg=f'{x} {expr}'
            assert len(arg)<=72 and arg not in lines
            lines.add(arg)
            want=interpret(tree(expr.encode()),x)
            submit(g,arg,f'Value: {want}')
            digest.update(arg.encode()+b'\n'+pack('<I',want))
        assert g.count==before+40
        print(g.count,'submissions; 40 seeded results',digest.hexdigest(),flush=True)
        g.type('6 (+ x 4)')
        g.key('f10')
        stopped(g,'Session ended.')
    with boot() as g:
        ready(g)
        submit(g,'2 (g 2)','Value: 0')
    print('editing, boundary, recovery, state reset and local stop passed',flush=True)


def fault(kind):
    with TemporaryDirectory() as tmp:
        path=Path(tmp)/'fault.img'
        subprocess.run(['nasm','-DUSER_TASK=1','-DTIMER_TASK=1','-DOBS_TASK=1',
                        '-DLISP_LAB=1','-DDESK_LAB=1',
                        '-DBUDGET=1193' if kind=='SHORT' else '-DTEST_'+kind+'=1','-f','bin',
                        '-Werror','-w-reloc-abs-word','x64/boot.asm','-o',path],check=True)
        return path.read_bytes()


def controls():
    with boot(fault('SHORT')) as g:
        f=stopped(g,'Compiler time limit reached. Reboot to try again.',False)
        trace(f[0],40)
        assert not any(any(t) for t in f[1:])
    print('short bootstrap budget stopped before input',flush=True)
    with boot(fault('DESK_SPIN')) as g:
        ready(g)
        submit(g,'98 x','Value: 98')
        submit(g,'99 x',TIMEOUT)
        g.capture('desk-timeout')
        submit(g,'100 x','Value: 100')
    print('timer interrupted ring 3 and next submission completed',flush=True)
    for kind in ('DESK_KEY','DESK_VGA','LISP_PROGRAM','LISP_COPY','DESK_DAMAGE',
                 'ARM_A','LISP_REBUILD'):
        with boot(fault(kind)) as g:
            if kind in ('ARM_A','LISP_REBUILD'):
                f=stopped(g,compiler=False)
                if kind=='ARM_A':
                    assert all(not any(t) for t in f)
                else:
                    trace(f[2],result=len(BUILD))
                assert not any(any(t) for t in f[3:])
            else:
                ready(g)
                if kind=='DESK_DAMAGE':
                    submit(g,'41 x','Value: 41')
                g.type('40 (+ x 2)\n')
                f=stopped(g,compiler=kind!='DESK_DAMAGE')
                if kind=='DESK_KEY':
                    trace(f[5],13)
                elif kind=='DESK_VGA':
                    trace(f[5],14,7)
                    assert f[5][10]==0xb8000 and g.screen()[0]==''
                elif kind=='DESK_DAMAGE':
                    assert g.read(0x115000+656,2)!=RECORD[:2]
                    trace(f[5],result=(1<<32)+41)
                else:
                    trace(f[4],result=4)
                    assert not any(f[5])
            print(kind,'halted',flush=True)


if __name__=='__main__':
    session()
    controls()
    assert IMAGE.read_bytes()==ORIGINAL
    print('11 console boots passed',sha256(ORIGINAL).hexdigest())
