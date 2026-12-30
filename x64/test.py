"""Observe QEMU processor state and physical page tables, not just guest text."""
from pathlib import Path
import hashlib, json, os, re, select, socket, struct, subprocess, tempfile, time

if not __debug__:
    raise RuntimeError("assertions required")
image = Path('build/x64.img').resolve()
original = image.read_bytes()
assert len(original)==1474560 and original[510:512]==b'\x55\xaa'
assert not any(original[0x2400:])
nx = 1 << 63
passed=[]

def build(dest, inject):
    options = [f'-DTEST_{inject}=1'] if inject else []
    subprocess.run(['nasm','-f','bin','-Werror','-w-reloc-abs-word',
                    *options,'x64/boot.asm','-o',dest],check=True)

def session(case, cpu='qemu64', memory=32, inject=None, refuse=None, trap=None):
    with tempfile.TemporaryDirectory() as tmp:
        root=Path(tmp)
        qmp=root/'qmp'
        use=image
        if inject:
            use=root/'probe.img'
            build(use,inject)
        before=use.read_bytes()
        cmd=[os.getenv('QEMU','qemu-system-x86_64'),'-machine','pc,accel=tcg',
             '-cpu',cpu,'-m',f'{memory}M','-vga','none','-nic','none',
             '-display','none','-monitor','none','-serial','stdio','-no-reboot',
             '-qmp',f'unix:{qmp},server=on,wait=off','-boot','a',
             '-drive',f'file={use},if=floppy,format=raw,readonly=on']
        for env,flag in [('SEABIOS','-bios'),('QEMU_DATA','-L')]:
            if env in os.environ:cmd.extend([flag,os.environ[env]])
        with subprocess.Popen(cmd,stdout=subprocess.PIPE,stdin=subprocess.DEVNULL,
                              stderr=subprocess.PIPE) as proc:
            try:
                data=b''
                limit=time.monotonic()+7
                while not re.search(rb'(?:READY64|HALT [A-Z0-9_/]+| HALTED)\r\n$',data):
                    if not select.select([proc.stdout],[],[],max(0,limit-time.monotonic()))[0]:
                        raise TimeoutError((case,data))
                    block=os.read(proc.stdout.fileno(),2048)
                    if not block: raise RuntimeError((case,data,proc.stderr.read(512)))
                    data+=block
                lines=data.decode('ascii').splitlines()
                assert lines[0]=='AXIOM 04 / BIOS',lines
                with socket.socket(socket.AF_UNIX) as sock:
                    sock.settimeout(4)
                    sock.connect(str(qmp))
                    io=sock.makefile('rwb',buffering=0)
                    assert 'QMP' in json.loads(io.readline())
                    def call(name,**kwargs):
                        sock.sendall(json.dumps(dict(execute=name,arguments=kwargs)).encode()+b'\n')
                        while True:
                            obj=json.loads(io.readline())
                            if 'event' not in obj:
                                assert 'return' in obj,obj
                                return obj['return']
                    call('qmp_capabilities')
                    def registers():
                        return call('human-monitor-command', **{'command-line':'info registers'})
                    def field(name):
                        return int(re.search(r'\b'+name+r'\s*=\s*([0-9a-fA-F]+)',regs)[1],16)
                    def mem(addr,length):
                        dst=root/'bytes'
                        call('pmemsave',val=addr,size=length,filename=str(dst))
                        return dst.read_bytes()
                    for _ in range(10):
                        regs=registers()
                        if 'HLT=1' in regs:break
                        time.sleep(.01)
                    assert 'HLT=1' in regs,regs[:700]
                    if refuse:
                        assert lines[-1]=='HALT '+refuse,(lines,refuse)
                        assert 'CS64' not in regs and not field('CR0') & 0x80000001
                        assert not any('READY64' in l or 'LONG64' in l for l in lines)
                    else:
                        assert 'CS64' in regs and 'CPL=0' in regs and 'A20=1' in regs
                        assert field('CR0') & 0x80010001 == 0x80010001
                        assert field('CR3')==0x1000 and field('CR4') & 32
                        assert field('EFER') & 0xd00==0xd00 and field('IDT')==0xa000
                        assert field('GDT')==0xb000 and field('TR')==0x20
                        assert mem(0xb100+36,8)==struct.pack('<Q',0x1d000)
                        assert lines[1:3]==['CPU PAE MSR LM NX','E820 OK']
                        assert 0<int(re.fullmatch('LONG64 RAM64 OK E820_COUNT=([0-9A-F]{16})',lines[3])[1],16)<=64
                        entries=struct.unpack('<2048Q',mem(0x1000,0x4000))
                        actual={i:value & ~0x60 for i,value in enumerate(entries) if value}
                        want={0:0x2003,512:0x3003,1024:0x4003}
                        for page in (1,2,3,4,5,8,9,10,11,28,31,256):
                            flags=1 if page in (8,9) else (nx|1 if page in (5,10,11) else nx|3)
                            want[1536+page]=(page<<12)|flags
                        assert actual==want,actual
                        if trap:
                            m=re.fullmatch(r'FAULT VECTOR=(\w+) ERROR=(\w+) RIP=(\w+)(?: CR2=(\w+))? HALTED',lines[-1])
                            assert m,lines
                            vec,err,ip,addr=[int(v,16) if v else None for v in m.groups()]
                            assert 0x1c000<=field('RSP')<0x1d000
                            if inject=='STACK':
                                assert mem(field('RSP')+40,8)==struct.pack('<Q',0x1f000)
                            assert (vec,err,addr)==trap,(lines,trap)
                            if addr is not None:assert field('CR2')==addr
                            assert (ip==0x100000 if inject=='NX' else 0x8000<=ip<0xa000)
                            assert not any('READY64' in line for line in lines)
                        else:
                            assert lines[-1]=='READY64' and field('RSP')==0x20000
                            assert mem(0x100000,8)==struct.pack('<Q',0x4158494f4d363421)
                    io.close()
            finally:
                if proc.poll() is None:
                    proc.terminate()
                    proc.wait(timeout=5)
        assert use.read_bytes()==before and image.read_bytes()==original
        passed.append((case,lines[-1]))
        print(case,lines[-1],flush=True)

with tempfile.TemporaryDirectory() as tmp:
    rebuilt=Path(tmp)/'rebuilt.img'
    build(rebuilt,None)
    assert rebuilt.read_bytes()==original
session('8MiB',memory=8)
session('32MiB')
session('128MiB',cpu='max',memory=128)
session('no-long-mode',cpu='qemu32',refuse='LONG_MODE')
session('no-nx',cpu='qemu64,-nx',refuse='NX')
session('no-pae',cpu='qemu64,-pae',refuse='PAE/MSR')
session('low-memory',memory=2,refuse='E820')
session('conflicting-map',inject='CONFLICT',refuse='E820')
session('wrapped-map',inject='WRAP',refuse='E820')
session('invalid-instruction',inject='UD',trap=(6,0,None))
session('unmapped-guard',inject='GUARD',trap=(14,0,0x1eff8))
session('stack-exhaustion',inject='STACK',trap=(14,2,0x1eff8))
session('read-only-code',inject='CODE',trap=(14,3,0x8000))
session('nonexecutable-data',inject='NX',trap=(14,17,0x100000))
print(len(passed),'boots passed; SHA256',hashlib.sha256(original).hexdigest())
