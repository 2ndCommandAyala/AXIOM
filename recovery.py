"""Isolated two-floppy recovery test. No user-provided disk paths."""
from contextlib import contextmanager
from pathlib import Path
from tempfile import TemporaryDirectory
import hashlib, os, select, struct, subprocess, time

if not __debug__:
    raise RuntimeError('assertions required')
QEMU = os.getenv('QEMU','qemu-system-x86_64')
image = Path('build/lab.img').resolve()
boot = image.read_bytes()
assert len(boot)==1474560 and not any(boot[18*512:])
marker = b'AXIOM-DISPOSABLE-V2'.ljust(512,b'\0')
blank = marker.ljust(len(boot), b'\0')
checks = boots = 0

def read(proc, end=b'\r\n> '):
    data=bytearray()
    stop=time.monotonic()+10
    while not data.endswith(end):
        if not select.select([proc.stdout],[],[],max(0,stop-time.monotonic()))[0]:
            raise TimeoutError(bytes(data))
        block=os.read(proc.stdout.fileno(),2048)
        if not block:
            raise RuntimeError((proc.poll(),bytes(data)))
        data.extend(block)
    return data[:-len(end)].decode('ascii')

@contextmanager
def vm(seed, cut=0, readonly=False):
    global boots
    assert len(seed)==len(blank)
    with TemporaryDirectory() as tmp:
        drive=Path(tmp)/'disposable.img'
        drive.write_bytes(seed)
        img=image
        if cut:
            assert cut in (1,2,3)
            img=Path(tmp)/'cut.img'
            subprocess.run(['nasm','-f','bin','-Werror','-w-reloc-abs-word',
                            '-DLAB_JOURNAL=1',f'-DCUT_AFTER={cut}','seed.asm','-o',img],check=True)
        cmd=[QEMU,'-machine','pc,accel=tcg','-m','32M','-display','none','-vga','none',
             '-nic','none','-no-reboot','-monitor','none','-serial','stdio','-boot','a',
             '-drive',f'file={img},if=floppy,index=0,format=raw,readonly=on',
             '-drive',f'file={drive},if=floppy,index=1,format=raw,cache=writethrough'+
                      (',readonly=on' if readonly else '')]
        for env,opt in [('SEABIOS','-bios'),('QEMU_DATA','-L')]:
            if env in os.environ: cmd.extend([opt,os.environ[env]])
        with subprocess.Popen(cmd,stdin=subprocess.PIPE,stdout=subprocess.PIPE) as proc:
            try:
                assert read(proc)=='AXIOM seed 2 / journal lab'
                boots+=1
                def expect(line,expected):
                    global checks
                    proc.stdin.write(line.encode('ascii')+b'\n')
                    proc.stdin.flush()
                    if cut and line=='(save)':
                        assert read(proc,b'CUT!')==''
                        proc.kill()
                        proc.wait(timeout=4)
                        got='CUT'
                    else:
                        got=read(proc)
                    assert got==str(expected),(line,expected,got)
                    checks+=1
                yield expect,drive
            finally:
                if proc.poll() is None:
                    proc.terminate()
                    proc.wait(timeout=5)
        after=drive.read_bytes()
        assert len(after)==len(seed) and after[:512]==seed[:512] and after[2560:]==seed[2560:]
        assert image.read_bytes()==boot

base='(stage x)'
double='(stage (* x 2))'
equiv='(stage (+ x x))'
def inspect(live,previous='-'):
    return f'live={live}\r\nprior={previous}\r\nstaged=-'
def verify(seed,gen,live,prior,answer):
    with vm(seed) as (check,disk):
        check('(disk)',f'checkpoint={gen}')
        check('(inspect)',inspect(live,prior))
        check('(quota 34)',answer)
        assert disk.read_bytes()==seed

with vm(blank) as (check,disk):
    check('(disk)','checkpoint=0')
    check(double,'PASS 51/51 id=2')
    check('(activate 2)','live=2 prior=1 staged=0')
    check(base,'PASS 51/51 id=3')
    check('(save)','checkpoint=1')
    first=disk.read_bytes()
    check('(activate 3)','live=3 prior=2 staged=0')
    check('(save)','checkpoint=2')
    second=disk.read_bytes()
verify(first,1,double,base,68)
verify(second,2,base,double,34)
with vm(second) as (check,disk):
    check('(revert)','live=2 prior=0 staged=0')
    check('(save)','checkpoint=3')
    reverted=disk.read_bytes()
verify(reverted,3,double,'-',68)
print('guest-only replay, pending exclusion and durable revert passed',flush=True)

for phase in (1,2,3):
    with vm(second,cut=phase) as (check,disk):
        check(equiv,'PASS 51/51 id=4')
        check('(activate 4)','live=4 prior=3 staged=0')
        check('(save)','CUT')
        interrupted=disk.read_bytes()
        assert interrupted[1536:]==second[1536:]
    if phase<3:
        verify(interrupted,2,base,double,34)
    else:
        verify(interrupted,3,equiv,base,68)
    print('cut',phase,'recovered',2 if phase<3 else 3,flush=True)

def mutate(blob,offset,value):
    m=bytearray(blob)
    m[offset:offset+len(value)]=value
    return bytes(m)

# Corrupt either half of the latest pair; neither may become active.
for index in (1536+136,2048+136):
    verify(mutate(second,index,b'!'),1,double,base,68)
for offset,invalid in [(136,b'(stage (* x 3))\0'),(8,b'(stage x) extraneous\0'),
                       (136,b'(save)\0'),(136,b'X'*128),(8,b'(stage (- x 1))\0')]:
    payload=mutate(second[1536:2048],offset,invalid)
    pair=payload+bytes(255-b for b in payload)
    verify(mutate(second,1536,pair),1,double,base,68)
verify(mutate(mutate(second,512,b'!'),1536,b'!'),0,base,'-',34)
for wrong in (bytes(len(blank)),mutate(blank,300,b'!')):
    with vm(wrong) as (check,disk):
        check('(disk)','OFFLINE')
        check('(save)','ERR')
        assert disk.read_bytes()==wrong
with vm(first,readonly=True) as (check,disk):
    check('(disk)','checkpoint=1')
    check('(save)','ERR')
    check('(disk)','OFFLINE')
    assert disk.read_bytes()==first
print('Recovery boots:',boots,'serial expectations:',checks)
print('Image:',hashlib.sha256(boot).hexdigest())
