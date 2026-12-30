"""Emulated keyboard and VGA only. All media are temporary regular files."""
from contextlib import contextmanager
from functools import lru_cache
from hashlib import sha256
from pathlib import Path
from struct import pack,unpack
from tempfile import TemporaryDirectory
from time import monotonic,sleep
import sys,subprocess,os
import desk_test as desk
from bootstrap import emit,tree

assert __debug__
IMAGE=Path('build/note66.img').read_bytes()
SERIAL='AXIOM66-TEXT-0000001'
MARK=(SERIAL+' DISPOSABLE QEMU ONLY 66').encode().ljust(512,b'\0')
ZERO=bytes(512)
BASE=MARK+ZERO*8+b'\xb6'*(1048576-9*512)
N=0
A='40 (+ x 2)'
B='40 (+ x 3)'
READY='Ready. No program submitted.'
FLAGS=next(l.split(':=')[1].split() for l in Path('Makefile').read_text().splitlines()
           if l.startswith('NOTE66_FLAGS :='))


def disk(lines,pending=False):
    data=MARK
    for i,line in enumerate(lines,1):
        record=(b'AX66TEXT'+bytes([i,len(line)])+line.encode()).ljust(512,b'\0')
        assert i<=4 and len(record)==512
        data+=record
        if not pending or i<len(lines):
            data+=bytes(b^255 for b in record)
    return data+BASE[len(data):]


class Drive:
    def attach(self,root,args):
        assert args[args.index('-serial')+1]==args[args.index('-nic')+1]=='none'
        if self.clock:
            args.extend(['-icount','shift=1,align=off,sleep=off'])
        if self.body is None:
            self.p=None
            return
        self.p=root/'notes.raw'
        with self.p.open('xb') as f:
            f.write(self.body)
        assert self.p.is_file() and not self.p.is_symlink()
        args.extend(['-drive',f'file={self.p},if=none,id=book,format=raw,cache=writethrough',
                     '-device','ide-hd,drive=book,bus=ide.0,unit=0,serial='+self.serial])


def writes(g):
    for item in g.call('query-blockstats'):
        if item.get('device')=='book':
            s=item['stats']
            return s['wr_operations'],s['wr_bytes']
    assert g.file is None
    return 0,0


def storage(g,data,n):
    assert writes(g)==(n,n*512),writes(g)
    assert g.snap()==data


def inspect(g):
    fr=desk.inspect(g)
    assert g.read(0x117000,3584)==bytes(3584)
    entries=unpack('<512Q',g.read(0x4000,4096))
    assert entries[279]&~0x60==0x8000000000117003
    for i in (16,17):
        assert entries[i]&~0x60==i*4096+1
    return fr


def expect(g,msg,line='',state=1,rev=0):
    limit=monotonic()+20
    while True:
        if g.read(0x100240,4)==pack('<I',state):
            rows=g.screen()
            wanted=(line.replace('\t','\x1a')+'_').encode().ljust(73)
            if rows[5].startswith(msg) and g.read(0xb8000+803*2,146)[::2]==wanted:
                break
        if monotonic()>limit:
            raise AssertionError((msg,line,state,g.screen(),g.read(0x100240,4)))
        sleep(.01)
    assert 'SEED 66' in rows[1] and rows[17].split()==['Submitted:',str(g.count)],rows
    assert g.read(0x100234,4)==pack('<I',g.count)
    if rev:
        assert rows[7].split()==['Version:',str(rev)],rows
    assert g.read(0x117e00,512)==line.encode().ljust(512,b'\0')
    if state==1:
        return inspect(g)
    return rows


@contextmanager
def run(body=BASE,flag=None,serial=SERIAL,clock=True):
    global N
    dev=Drive()
    dev.body,dev.serial,dev.clock=body,serial,clock
    with desk.boot(IMAGE if flag is None else fixture(flag),scratch_disk=dev) as g:
        g.file=dev.p
        g.snap=lambda:g.file.read_bytes() if g.file else None
        g.count=0
        # Treat firmware latency separately from the running guest.
        # The legacy BIOS control transfer reaches 7c00; the first
        # sector begins with a far jump to 0000:7c05.
        start=monotonic()
        while g.read(0x7c00,32)!=IMAGE[:32]:
            if monotonic()-start>60:
                raise AssertionError(('firmware',g.screen()))
            sleep(.08)
        bios=monotonic()-start
        fr=expect(g,READY)
        print('startup seconds, boot sector present / total:',round(bios,3),round(monotonic()-start,3))
        for f in fr[:3]:
            desk.trace(f,result=len(desk.BUILD))
        assert not any(any(t) for t in fr[3:])
        storage(g,body,0)
        yield g
    N+=1


def type_line(g,line):
    g.type(line)
    expect(g,'Editing.',line)


def save(g,line,versions,resume=False):
    fr=inspect(g)
    n=writes(g)[0]
    g.key('f2')
    expect(g,'RESUME' if resume else 'SAVE',line,2,len(versions))
    g.key('y')
    assert fr==expect(g,'Saved text.',line,rev=len(versions))
    storage(g,disk(versions),n+(1 if resume else 2))


def load(g,line,rev,key='f3'):
    fr=inspect(g)
    snap=g.snap()
    n=writes(g)[0]
    g.key(key)
    assert fr==expect(g,'Pending text.' if key=='f6' else 'Loaded text.',line,rev=rev)
    storage(g,snap,n)


def execute(g,line,value):
    snap=g.snap()
    n=writes(g)[0]
    g.key('f5')
    expect(g,'RUN',line,3)
    g.key('y')
    g.count+=1
    fr=expect(g,'Value:' if isinstance(value,int) else value)
    if isinstance(value,int):
        assert g.screen()[5].split()==['Value:',str(value)]
    if value=='Compiler refused':
        desk.trace(fr[3],result=0)
        assert not any(any(t) for t in fr[4:])
    else:
        src=line.split(' ',1)[1].rstrip(' \t').encode()
        for f in fr[3:5]:
            desk.trace(f,result=len(emit(tree(src))))
        if value=='Execution timeout':
            desk.trace(fr[5],40)
        else:
            desk.trace(fr[5],result=0 if value=='Runtime refused' else (1<<32)+value)
    storage(g,snap,n)


def clear(g):
    g.key('esc')
    expect(g,'Cleared.')


def demo():
    with run() as g:
        type_line(g,A)
        save(g,A,[A])
        one=g.snap()
    with run(one) as g:
        load(g,A,1)
        sleep(.08)
        g.capture('note66-open')
        execute(g,A,42)
        load(g,A,1)
        g.type('\b\b3)')
        expect(g,'Editing.',B)
        save(g,B,[A,B])
        two=g.snap()
    with run(two) as g:
        load(g,B,2)
        execute(g,B,43)
        sleep(.08)
        g.capture('note66-value')
        load(g,A,1,'f4')
        execute(g,A,42)
        storage(g,two,0)
    print('cold restoration and edit: 42 -> 43 -> 42')


@lru_cache(None)
def fixture(flag):
    with TemporaryDirectory() as tmp:
        root=Path(tmp)
        if flag.startswith('TEST66_'):
            assert flag in ['TEST66_'+case+'='+v for case in ('CUT','VERIFY') for v in '12']
            cflags=next(z.split('=',1)[1].split() for z in Path('Makefile').read_text().splitlines()
                        if z.startswith('RECEIPT_CFLAGS '))
            more=['-fno-pie','-fno-asynchronous-unwind-tables','-fcf-protection=none',
                  '-mgeneral-regs-only','-mno-red-zone']
            subprocess.run(['cc',*cflags,*more,'-D'+flag,'-c','x64/note66.c',
                            '-o',root/'variant.o'],check=True)
            subprocess.run(['ld','-T','x64/reconcile.ld','-o',root/'variant.elf',
                            root/'variant.o'],check=True)
            subprocess.run(['objcopy','-O','binary','-j','.text',root/'variant.elf',root/'variant.bin'],check=True)
            blob=(root/'variant.bin').read_bytes()
            assert len(blob)<=8192 and IMAGE[0x4800:0x6800]==Path('build/note66.bin').read_bytes().ljust(8192,b'\0')
            return IMAGE[:0x4800]+blob.ljust(8192,b'\0')+IMAGE[0x6800:]
        assert flag in ('DESK_SPIN','NOTE_READ','DESK_KEY','DESK_VGA','LISP_PROGRAM',
                        'LISP_COPY','CLOCK_LATE=5','ARM_A')
        arg='-DTEST_'+(flag if '=' in flag else flag+'=1')
        subprocess.run(['nasm',*FLAGS,arg,'-f','bin','-Werror','-w-reloc-abs-word',
                        '-o',root/'control.img','x64/boot.asm'],check=True)
        return (root/'control.img').read_bytes()


def halted(g,reason):
    g.wait(lambda rows:rows[5].startswith('STOPPED') and rows[7]==reason and
           'HLT=1' in g.call('human-monitor-command',**{'command-line':'info registers'}))
    rows=g.screen()
    assert not rows[10] and g.read(0x117000,4096)==bytes(4096)
    snap=g.snap()
    n=writes(g)[0]
    fr=inspect(g)
    g.type('2 x')
    for k in ('f2','y','f5','y'):
        g.key(k)
    sleep(.06)
    assert g.screen()==rows and inspect(g)==fr
    storage(g,snap,n)
    return fr


def interruptions(group):
    for border in (1,2):
        for prefix in ([],[A,B,'5 (* x x)']):
            active='7 (+ x 9)'
            v=len(prefix)+1
            target=prefix+[active]
            with run(disk(prefix),f'TEST66_{group}={border}') as g:
                type_line(g,active)
                g.key('f2')
                expect(g,'SAVE',active,2,v)
                g.key('y')
                fr=halted(g,'Save unconfirmed.')
                assert not any(any(t) for t in fr[3:])
                storage(g,disk(target,border==1),border)
                snapshot=g.snap()
            with run(snapshot) as g:
                if border==1:
                    if prefix:
                        load(g,prefix[-1],3)
                        clear(g)
                    else:
                        g.key('f3')
                        expect(g,'No such draft.')
                    type_line(g,'9 x')
                    g.key('f2')
                    expect(g,'Different draft pending','9 x')
                    clear(g)
                    load(g,active,v,'f6')
                    g.key('f2')
                    expect(g,'RESUME',active,2,v)
                    g.key('esc')
                    expect(g,'Save cancelled.',active)
                    storage(g,snapshot,0)
                    save(g,active,target,True)
                    clear(g)
                load(g,active,v)
                g.key('f2')
                expect(g,'Already saved.',active)
                execute(g,active,16)
                storage(g,disk(target),2-border)
            print('save recovery',group,border,v,'remaining writes',2-border)


def changed():
    for name,source,other,line in [
        ('older line',disk([A,B]),disk(['40 x',B]),'1 x'),
        ('newer line',disk([A]),disk([A,B]),'1 x'),
        ('pending',disk([A]),disk([A,B],True),'1 x'),
        ('external seal',disk([A,B],True),disk([A,B]),B),
        ('marker',BASE,bytes(len(BASE)),'4 x')]:
        with run(source) as g:
            type_line(g,line)
            g.key('f2')
            expect(g,'RESUME' if name=='external seal' else 'SAVE',line,2)
            with g.file.open('r+b') as f:
                f.write(other)
                f.flush()
                os.fsync(f.fileno())
            g.key('y')
            halted(g,'Save unconfirmed.')
            storage(g,other,0)
        print('preview changed',name)


def history():
    lines=[A,B,'7 (* x x)','6 (? x (* x (r (- x 1))) 1)']
    with run() as g:
        for i,line in enumerate(lines):
            type_line(g,line)
            save(g,line,lines[:i+1])
            clear(g)
        snapshot=g.snap()
        storage(g,disk(lines),8)
        type_line(g,'8 x')
        g.key('f2')
        expect(g,'Notebook full.','8 x')
        storage(g,snapshot,8)
    data=BASE
    for i,line in enumerate(lines):
        with run(data) as g:
            type_line(g,line)
            save(g,line,lines[:i+1])
            storage(g,disk(lines[:i+1]),2)
            data=g.snap()
    assert data==snapshot
    with run(data) as g:
        load(g,lines[-1],4)
        execute(g,lines[-1],720)
        load(g,lines[-2],3,'f4')
        execute(g,lines[-2],49)
        storage(g,data,0)
    print('cold history matched',sha256(data).hexdigest())
    with run(disk([A])) as g:
        load(g,A,1)
        execute(g,A,42)
        storage(g,disk([A]),0)
        print('negative control: complete older volume still opened')


def controls():
    with run() as g:
        letters='abcdefghijklmnopqrstuvwxyz'
        g.type(letters)
        for ch in letters:
            g.key('shift+'+ch)
        line=letters+letters.upper()
        expect(g,'Editing.',line)
        save(g,line,[line])
        clear(g)
        load(g,line,1)
        clear(g)
        for line in ('4294967296 x','a x','2 ',' x','99 \t'):
            type_line(g,line)
            g.key('f5')
            expect(g,'RUN',line,3)
            g.key('y')
            expect(g,'Invalid argument',line)
            clear(g)
        line='7 x'+' '*69
        type_line(g,line)
        g.key('x')
        expect(g,'Input refused.',line)
        g.type('\b')
        for k in ('f2','y','f5','y'):
            g.key(k)
        sleep(.1)
        expect(g,'Input refused.',line)
        clear(g)
        type_line(g,line)
        save(g,line,[letters+letters.upper(),line])
        clear(g)
        load(g,line,2)
        execute(g,line,7)
        storage(g,disk([letters+letters.upper(),line]),4)
        print('52 letters, 5 invalid arguments, 72 preserved and 73 refused')
    lines=['0 (+ x)','4294967295 (+ x 1)','7 (g 8)','1 (r x)']
    with run() as g:
        for i,(line,result) in enumerate(zip(lines,['Compiler refused',0,'Runtime refused','Runtime refused'],strict=True)):
            type_line(g,line)
            save(g,line,lines[:i+1])
            clear(g)
            load(g,line,i+1)
            execute(g,line,result)
        storage(g,disk(lines),8)
        for line,v in [('10 (? (= x 10) (+\tx 3) (f 0))',13),('0 (- x 1)',4294967295),
                       ('123 (; (s 2 x) (g 2))',123),('1 (g 2)',0)]:
            type_line(g,line)
            execute(g,line,v)
        print('syntax rejection, bounds, recursion, arithmetic, tab and state reset checked')
    with run(disk([A])) as g:
        type_line(g,B)
        g.key('f3')
        expect(g,'Clear the line',B)
        for fn,prompt,state in [('f2','SAVE',2),('f5','RUN',3)]:
            g.key(fn)
            expect(g,prompt,B,state)
            # A held key repeating its make code is not a confirmation.
            events=[dict(type='key',data=dict(down=down,key=dict(type='qcode',data='y')))
                    for down in [True,True,False]]
            g.call('input-send-event',events=events)
            expect(g,'Save cancelled.' if state==2 else 'Run cancelled.',B)
            g.key(fn)
            expect(g,prompt,B,state)
            g.key('esc')
            expect(g,'Save cancelled.' if state==2 else 'Run cancelled.',B)
        storage(g,disk([A]),0)
        g.key('f2')
        expect(g,'SAVE',B,2)
        g.key('f10')
        halted(g,'Session ended.')
        storage(g,disk([A]),0)
        print('cancel, held approval and stop')
    with run(disk([A])) as g:
        load(g,A,1)
        g.key('ret')
        expect(g,'Input refused.',A)
        storage(g,disk([A]),0)
        clear(g)
        load(g,A,1)
        g.key('f5')
        expect(g,'RUN',A,3)
        g.key('f10')
        halted(g,'Session ended.')
        storage(g,disk([A]),0)
        print('Enter cannot submit, F10 halts review')


def media(group):
    data=disk([A,B])
    def corrupt(offset,other=None):
        x=bytearray(data)
        x[offset]^=1
        if other is not None:
            x[other]^=1
        return bytes(x)
    def forged(at,c):
        x=bytearray(data)
        x[512+at]=c
        x[1024+at]=255-c
        return bytes(x)
    tests=[
        ('missing',None),('short',data[:-512]),('marker',corrupt(343)),
        ('header',forged(4,0)),('version',forged(8,2)),('length',forged(9,73)),
        ('empty',forged(9,0)),('nul',forged(11,0)),('escape',forged(13,27)),
        ('padding',forged(88,1)),('seal',corrupt(1100)),('gap',data[:512]+bytes(1024)+data[1536:]),
        ('torn',data[:514]+bytes(510)+data[1024:]),('duplicate',disk([A,A])),
        ('pending then later save',data[:1024]+ZERO+data[1536:]),
        ('stray bytes',corrupt(4607)),('wrong serial',data)]
    assert len(tests)==17 and 0<=group<3
    for label,raw in tests[6*group:6*group+6]:
        with run(raw,serial='AXIOM66-TEXT-0000002' if label=='wrong serial' else SERIAL) as g:
            for k in ('f3','f4','f6'):
                g.key(k)
                expect(g,'Storage refused. No load.')
                clear(g)
            type_line(g,'33 x')
            g.key('f2')
            expect(g,'Storage refused. No save.','33 x')
            storage(g,raw,0)
        print('invalid',label)


def faults():
    with run(disk(['99 x']),'DESK_SPIN') as g:
        load(g,'99 x',1)
        execute(g,'99 x','Execution timeout')
        type_line(g,'100 x')
        execute(g,'100 x',100)
        storage(g,disk(['99 x']),0)
        print('timer stop and successful next run')
    for flag in ('NOTE_READ','DESK_KEY','DESK_VGA','LISP_PROGRAM','LISP_COPY','CLOCK_LATE=5'):
        # The fixed five-million-poll late injection can finish before
        # IRQ0 under shift=1. Use the ordinary QEMU clock for this case
        # and require actual terminal status plus a pending interrupt.
        with run(disk([A]),flag,clock=flag!='CLOCK_LATE=5') as g:
            load(g,A,1)
            g.key('f5')
            expect(g,'RUN',A,3)
            g.key('y')
            fr=halted(g,'Safety stop.')
            storage(g,disk([A]),0)
            if flag in ('NOTE_READ','DESK_VGA'):
                desk.trace(fr[5],14,5 if flag=='NOTE_READ' else 7)
                assert fr[5][10]==(0x117000 if flag=='NOTE_READ' else 0xb8000)
            elif flag=='DESK_KEY':
                desk.trace(fr[5],13)
            elif flag=='CLOCK_LATE=5':
                row=g.read(0x100e50,16)
                assert row[:4]==pack('<BBH',5,5,59659) and row[12]==32,row
                assert row[8]&128 and row[9]==1 and not g.read(0x100df0,1)[0],row
                desk.trace(fr[5],result=0)
                print('late result blocked',row.hex())
            else:
                desk.trace(fr[4],result=4)
                assert not any(fr[5])
            print('safety stop',flag)


def ordinary():
    for i in range(4):
        with run(disk([A]),clock=False) as g:
            load(g,A,1)
            execute(g,A,42)
            storage(g,disk([A]),0)
            print('ordinary',i,'returned 42')


def main(names):
    for name in names:
        before=N
        if name.startswith('media'):
            media(int(name[-1]))
        elif name in ('CUT','VERIFY'):
            interruptions(name)
        else:
            globals()[name]()
        print(name,N-before,'boots passed')
    assert IMAGE==Path('build/note66.img').read_bytes()
    print(N,sha256(IMAGE).hexdigest())


if __name__=='__main__':
    names=['demo','CUT','VERIFY','changed','history','controls','media0','media1','media2','faults','ordinary']
    assert set(sys.argv[1:])<=set(names)
    main(sys.argv[1:] or names)
