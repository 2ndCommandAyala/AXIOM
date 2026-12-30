"""No host assistance during compilation. Inspect the stopped machine afterward."""
from hashlib import sha256
import os
from pathlib import Path
from random import Random
import socket
from struct import pack,unpack_from
import subprocess
import sys
from tempfile import TemporaryDirectory
from time import monotonic,sleep
from library_test import Guest

sys.path.insert(0,str(Path('lisp').resolve()))
from bootstrap import A,B,C,tree,emit,record

IMAGE=Path('build/lisp.img')
ORIGINAL=IMAGE.read_bytes()
INITIAL=emit(tree(A,b' \n'))
assert ORIGINAL[0x2400:0x3400]==record(INITIAL,B) and not any(ORIGINAL[0x3400:])
assert emit(tree(B)) not in ORIGINAL


def frame(src,x=0):
    b=b'AX40'+pack('<HI',len(src),x)+src
    return b+bytes([sum(b)%256,10])


def boot(packet,image=ORIGINAL,*,window=False):
    with TemporaryDirectory() as work:
        root=Path(work)
        path=root/'test.img'
        path.write_bytes(image)
        qmp=root/'qmp'
        cmd=[os.getenv('QEMU','qemu-system-x86_64'),'-machine','pc,accel=tcg',
             '-cpu','qemu64','-m','32M','-vga','none','-nic','none',
             '-display','none','-monitor','none','-serial','stdio','-no-reboot',
             '-qmp',f'unix:{qmp},server=on,wait=off','-boot','a',
             '-drive',f'file={path},if=floppy,format=raw,readonly=on']
        for env,flag in [('SEABIOS','-bios'),('QEMU_DATA','-L')]:
            if env in os.environ:
                cmd.extend([flag,os.environ[env]])
        with subprocess.Popen(cmd,stdout=subprocess.PIPE,stdin=subprocess.PIPE,
                              stderr=subprocess.PIPE,bufsize=0) as proc:
            try:
                limit=monotonic()+6
                while not qmp.exists():
                    assert proc.poll() is None and monotonic()<limit
                    sleep(.01)
                with socket.socket(socket.AF_UNIX) as sock:
                    sock.settimeout(6)
                    sock.connect(str(qmp))
                    g=Guest(proc,sock,root)
                    lines=[]
                    try:
                        while len(lines)<(150 if window else 16):
                            line=g.line()
                            lines.append(line)
                            if line==b'B1=B2=B3 PROGRAM?':
                                if packet:
                                    g.send(packet)
                            if line.endswith((b'READY64',b'HALT TASK',b'HALTED')):
                                break
                        g.call('stop')
                        regs=g.call('human-monitor-command',**{'command-line':'info registers'})
                        assert 'CPL=0' in regs and 'CS64' in regs
                        def mem(addr,size):
                            out=root/'memory'
                            g.call('pmemsave',val=addr,size=size,filename=str(out))
                            return out.read_bytes()
                        assert path.read_bytes()==image
                        assert mem(0xc000,4096)==image[0x2400:0x3400]
                        assert mem(0x110000,4096)==mem(0x112000,4096)==mem(0x114000,4096)==bytes(4096)
                        tables=unpack_from('<2048Q',mem(0x1000,0x4000))
                        assert all(not (e&4) for e in tables)
                        assert all(not tables[1536+n] for n in [272,274,276])
                        info=mem(0x100200,64)
                        if window:
                            info+=mem(0x100500,1024)
                        return lines,mem(0x115000,8192),info
                    finally:
                        g.reader.close()
            finally:
                if proc.poll() is None:
                    proc.terminate()
                proc.wait(timeout=5)


def interpret(program,x):
    """Direct tree walker, no VM, jump offsets or bytecode."""
    cells=[0]*8
    def run(t,arg):
        if t=='x':
            return arg
        if isinstance(t,int):
            return t
        op,*children=t
        u=run(children[0],arg)
        if op==b'?':
            return run(children[1 if u else 2],arg)
        if op==b'r':
            return run(program,u)
        if op==b'i':
            return 256
        if op==b'e':
            assert u<256
            return u
        if op==b'g':
            return cells[u]
        if op==b'f':
            raise ValueError('explicit failure')
        v=run(children[1],arg)
        if op==b's':
            cells[u]=v
        return {b'+':u+v,b'-':u-v,b'*':u*v,b'=':u==v,b'<':u<v,
                b's':v,b';':v}[op]&0xffffffff
    return run(program,x)


def check(data,phase=6,compiler=B,src=None,x=0,vector=32,error=0,executed=True):
    lines,ram,info=data
    assert lines[0]==b'AXIOM 40 / BIOS' and lines[3].startswith(b'LONG64 RAM64 OK')
    assert ram[4096:4096+640]==bytes(640)
    # Transport is checked in phase 2, before advancing to task 3.
    current=2 if phase==3 and not executed else min(phase,5)
    assert unpack_from('<I',info,4)[0]==current,(phase,lines)
    assert (b'B1=B2=B3 PROGRAM?' in lines)==(phase>=3),lines
    if phase==6:
        assert lines[-1]==b'KERNEL READY64',lines
    else:
        assert lines[-1]==b'HALT TASK' and not any(line.startswith(b'VALUE ') for line in lines)
        assert info[32:40]==bytes(8)
    done=phase+int(executed and phase!=6)
    assert len([s for s in lines if s.startswith(b'USER ')])==done
    expected=[]
    if phase:
        expected=[emit(tree(compiler))]*min(3,phase)
    if phase>=4:
        program=tree(src,b' \t\n\r' if compiler==C else b' \t\n')
        expected+=[emit(program)]*min(2,phase-3)
    if phase==6:
        value=interpret(program,x)
        assert lines[-2]==f'VALUE {value:016X}'.encode()
        assert info[32:40]==pack('<Q',2**32+value)
        assert ram[5120:5120+10+len(src)]==frame(src,x)[:-2]
    assert ram[:3328]==b''.join((pack('<H',len(c))+c).ljust(656,b'\0')
                                  for c in expected).ljust(3328,b'\0')
    for j in range(6):
        trace=ram[3328+128*j:3456+128*j]
        if j>=done:
            assert trace==bytes(128)
            continue
        v,err,ip,cs,flags,sp,ss,value,code,stack,*_=unpack_from('<16Q',trace)
        assert (v,err)==((vector,error) if j==phase else (32,0)),(j,v,err,lines)
        assert (cs,ss)==(0x33,0x3b) and flags&0x3200==0x200
        assert code&~0x60==0x110005 and stack&~0x60==0x8000000000112007
        if v==32:
            assert 0x110000<=ip<0x111000 and sp==0x113000
        if j<phase:
            assert value==(len(expected[j]) if j<5 else int.from_bytes(info[32:40],'little'))
    return ram[:3328]+info[32:40]


def inject(kind):
    with TemporaryDirectory() as tmp:
        dest=Path(tmp)/'probe.img'
        subprocess.run(['nasm','-DUSER_TASK=1','-DTIMER_TASK=1','-DOBS_TASK=1',
                        '-DLISP_LAB=1','-DTEST_LISP_'+kind+'=1','-f','bin',
                        '-Werror','-w-reloc-abs-word','x64/boot.asm','-o',dest],check=True)
        return dest.read_bytes()


def replace_record(blob):
    assert len(blob)==4096
    return ORIGINAL[:0x2400]+blob+ORIGINAL[0x3400:]


def controls():
    count=0
    def case(name,packet,phase,image=ORIGINAL,**kw):
        nonlocal count
        print(name,flush=True)
        check(boot(packet,image),phase,**kw)
        count+=1
    probe=b'(+\tx 2)'
    case('tab',frame(probe,40),6,src=probe,x=40)
    case('older compiler refuses tab',frame(probe),3,inject('STALE'))
    case('third compiler accepts CR',frame(b'(+\rx 3)',9),6,
         replace_record(record(INITIAL,C)),compiler=C,src=b'(+\rx 3)',x=9)
    case('bad compiler',None,0,replace_record(record(INITIAL,B[:-2])))
    case('unchanged compiler',None,0,replace_record(record(INITIAL,A)))
    for code in (b'#',b'+',b'x?',b'x?#\x01!',b'x#\x01',b'xx?+:#\x00!',b'x?x:x:!',b'~'):
        case('bad bootstrap '+code.hex(),None,0,replace_record(record(code,B)))
    for name,phase,vector,error in [('SPIN',1,40,0),('WRITE',0,14,7),('EXEC',0,14,21),
                                    ('REBUILD',2,32,0),('PROGRAM',4,32,0),('COPY',5,32,0)]:
        case(name,frame(probe),phase,inject(name),src=probe,vector=vector,error=error,
             executed=name!='COPY')
    for src in (b' ',b')',b'()',b'(+ 1)',b'(+ 1 2 3)',b'(+ 1 2',b'(# 2)',b'(! 0)',
                b'(+ 2 256)',b'1 x',b'(+ 1x)',b'x\x00',b'(+\rx 3)',b'(? 0 1)',
                b'(g 0 1)',b'(+ 1 (+ 2 3)) tail',b'(? 1 3 (z 4))',b'(   + 1 2)'):
        try:
            tree(src)
        except ValueError:
            pass
        else:
            raise AssertionError(src)
        case('bad source '+repr(src),frame(src),3)
    for src in (b'(r x)',b'(f 0)',b'(g 8)',b'(s 8 0)',b'(e (- 0 1))',
                b'(? (< x 30) (+ (r (+ x 1)) (r (+ x 1))) 1)'):
        case('runtime stop '+repr(src),frame(src),5,src=src)
    for packet in (b'BAD!'+frame(probe)[4:],frame(probe)[:-1]+b'.',
                   frame(b''),frame(probe)[:-2]+b'\0\n',b'AX40'+pack('<HI',2049,0)):
        case('bad frame',packet,3,executed=False)
    print(count,'control boots passed',flush=True)


def challenges(seed):
    rng=Random(seed)
    def expr(d):
        if not d:
            return rng.choice([b'x',str(rng.randrange(256)).encode()])
        op=rng.choice([b'+',b'-',b'*',b'<',b'=',b'?'])
        args=[expr(rng.randrange(d)) for _ in range(3 if op==b'?' else 2)]
        return b'('+op+b' '+rng.choice([b' ',b'\t',b'\n']).join(args)+b')'

    fixed=[(b'(? x (* x (r (- x 1))) 1)',6),
           (b'(? x (+ x (r (- x 1))) 0)',25),
           (b'(; (s 2 (* x x)) (+ (g 2) 1))',12),
           (b'(? 0 (f 3) (? 1 x (g 8)))',123),
           (b'(? 1 (+ (e 5) (i 0)) (r x))',42),
           (b'(+ x 1)',0xffffffff),(b'(- x 1)',0),
           (b'(? (= x 1) 63 (? (< x 6) 58 33))',5)]
    rows=list(fixed)
    while len(rows)<72:
        src=expr(5)
        if all(src!=s for s,_ in rows):
            rows.append((src,rng.getrandbits(32)))
    evidence=sha256()
    inputs=sha256()
    for index,(src,x) in enumerate(rows):
        packet=frame(src,x)
        inputs.update(packet)
        transcript=boot(packet)
        evidence.update(check(transcript,6,src=src,x=x))
        if index<8 or index%8==7:
            print('program',index,transcript[0][-2],flush=True)
    print('8 constructed + 64 generated; seed',seed,'inputs',inputs.hexdigest(),
          'builds and results',evidence.hexdigest())


if __name__=='__main__':
    assert sys.argv[1:] in ([],['--check'],['--programs'])
    print('image',sha256(ORIGINAL).hexdigest(),flush=True)
    if '--programs' not in sys.argv:
        controls()
    if '--check' not in sys.argv:
        challenges(int(os.environ.get('LISP_SEED','4001')))
    assert IMAGE.read_bytes()==ORIGINAL
