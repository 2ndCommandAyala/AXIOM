"""Black-box boot of a read-only recovery console with emulated keys."""
from contextlib import contextmanager
from pathlib import Path
from tempfile import TemporaryDirectory
import json, os, select, socket, subprocess, time

if not __debug__:
    raise RuntimeError('assertions required')
lab=Path('build/lab.img')
console=Path('build/console.img')
images=[x.read_bytes() for x in (lab,console)]
assert all(len(im)==1474560 and not any(im[18*512:]) for im in images)
marker=b'AXIOM-DISPOSABLE-V2'.ljust(1474560,b'\0')
boots=checks=0

def read(p,term=b'\r\n> '):
    data=b''
    end=time.monotonic()+8
    while not data.endswith(term):
        if not select.select([p.stdout],[],[],max(0,end-time.monotonic()))[0]:
            raise TimeoutError(data)
        block=os.read(p.stdout.fileno(),4096)
        if not block:raise RuntimeError((p.poll(),data))
        data+=block
    return data[:-len(term)].decode('ascii')

@contextmanager
def machine(media,writer=False,vga=False,uart=True):
    global boots
    with TemporaryDirectory() as t:
        folder=Path(t)
        qmp=folder/'monitor'
        disk=folder/'disposable.img'
        assert len(media)==len(marker)
        disk.write_bytes(media)
        img=lab if writer else console
        args=[os.getenv('QEMU','qemu-system-x86_64'),'-machine','pc,accel=tcg',
              '-m','32M','-display','none','-monitor','none','-vga','none',
              '-nic','none','-no-reboot','-serial','stdio' if uart else 'none','-boot','a',
              '-qmp',f'unix:{qmp},server=on,wait=off',
              '-drive',f'file={img},format=raw,if=floppy,index=0,readonly=on',
              '-drive',f'file={disk},format=raw,if=floppy,index=1,'+
              ('cache=writethrough' if writer else 'readonly=on')]
        for key,opt in [('SEABIOS','-bios'),('QEMU_DATA','-L')]:
            if key in os.environ:args.extend([opt,os.environ[key]])
        if vga:
            device='VGA'
            if 'SEABIOS' in os.environ:
                device+=',romfile='+str(Path(os.environ['SEABIOS']).with_name('vgabios-stdvga.bin'))
            args+=['-device',device]
        with subprocess.Popen(args,stdin=subprocess.PIPE,stdout=subprocess.PIPE) as p:
            try:
                if not uart:
                    assert not writer and vga
                    menu=''
                    boots+=1
                    deadline=time.monotonic()+4
                    while not qmp.exists() and time.monotonic()<deadline:
                        time.sleep(0.02)
                elif writer:
                    assert read(p)=='AXIOM seed 2 / journal lab'
                    menu=''
                else:
                    menu=read(p,b'Select 1, 2 or 0: ')
                    assert 'RECOVERY CONSOLE' in menu
                    boots+=1
                with socket.socket(socket.AF_UNIX) as s:
                    s.settimeout(5)
                    s.connect(str(qmp))
                    f=s.makefile('rwb',buffering=0)
                    assert 'QMP' in json.loads(f.readline())
                    def q(command,**kw):
                        f.write(json.dumps(dict(execute=command,arguments=kw)).encode()+b'\n')
                        while True:
                            msg=json.loads(f.readline())
                            if 'event' not in msg:
                                assert 'return' in msg,msg
                                return msg['return']
                    q('qmp_capabilities')
                    def key(k):
                        keys=[dict(type='qcode',data=n) for n in k.split('+')]
                        q('send-key',keys=keys,**{'hold-time':12})
                        time.sleep(0.045)
                    def send(line):
                        p.stdin.write(line.encode('ascii'))
                        p.stdin.flush()
                    def expect(wanted):
                        global checks
                        got=read(p)
                        assert got==str(wanted),(got,wanted)
                        checks+=1
                    def serial(line,wanted):
                        send(line+'\n')
                        expect(wanted)
                    def rows():
                        target=folder/'screen.bin'
                        q('pmemsave',val=0xb8000,size=4000,filename=str(target))
                        text=target.read_bytes()[::2].decode('cp437')
                        return [text[n:n+80].strip() for n in range(0,2000,80)]
                    yield menu,key,send,expect,serial,q,rows,disk,p
                    f.close()
            finally:
                if p.poll() is None:
                    p.terminate()
                    p.wait(timeout=5)
        if not writer:assert disk.read_bytes()==media
        assert [x.read_bytes() for x in (lab,console)]==images

with machine(marker,writer=True) as (_,_,_,_,serial,_,_,disk,_):
    serial('(stage (* x 2))','PASS 51/51 id=2')
    serial('(activate 2)','live=2 prior=1 staged=0')
    serial('(save)','checkpoint=1')
    serial('(stage x)','PASS 51/51 id=3')
    serial('(activate 3)','live=3 prior=2 staged=0')
    serial('(save)','checkpoint=2')
    seed=disk.read_bytes()

banner='AXIOM seed 3 / read only'
with machine(seed,vga=True) as (menu,key,send,expect,serial,q,rows,disk,p):
    assert 'checkpoint=1   units=68' in menu and 'checkpoint=2   units=34' in menu,menu
    assert 'checkpoint=1   units=68' in rows()[6] and 'checkpoint=2   units=34' in rows()[10]
    q('screendump',filename=str(Path('build/recovery-menu.ppm').resolve()))
    key('9')
    assert not select.select([p.stdout],[],[],0.12)[0]
    key('1')
    expect(banner)
    assert 'checkpoint=1' in rows()[18]
    # Type (quota 35<backspace>4) on an emulated PS/2 keyboard.
    for k in ('shift+9','q','u','o','t','a','spc','3','5','backspace','4','shift+0'):
        key(k)
    assert rows()[23]=='(quota 34)',rows()[23]
    key('ret')
    expect(68)
    assert 'x=34 y=68' in rows()[16]
    serial('(disk)','checkpoint=1')
    serial('(save)','ERR')
    serial('(revert)','live=2 prior=0 staged=0')
    serial('(quota 34)',34)
    send('(quo')
    time.sleep(.1)
    key('a')
    send('ta 34)\n')
    expect(34)
    print('PS/2 selection, editing, rollback, mixed-input isolation passed',flush=True)

def verify(media,choice,status,value,disabled=''):
    with machine(media) as (menu,key,send,expect,serial,q,rows,disk,p):
        if disabled:
            assert '['+disabled+']' in menu and 'UNAVAILABLE' in menu.split('['+disabled+']')[1].split('\r')[0]
            send(disabled)
            assert not select.select([p.stdout],[],[],0.1)[0]
        send(choice)
        expect(banner)
        serial('(disk)',status)
        serial('(quota 34)',value)
        serial('(save)','ERR')

verify(seed,'2','checkpoint=2',34)
verify(seed,'0','checkpoint=0',34)
verify(marker,'0','checkpoint=0',34,'1')
verify(bytes(len(seed)),'0','OFFLINE',34,'2')
broken=bytearray(seed)
broken[2048]^=1
verify(broken,'1','checkpoint=1',68,'2')
for offset,bad in [(136,b'(stage (* x 3))\0'),(8,b'(save)\0'),(136,b'Z'*128)]:
    damaged=bytearray(seed)
    damaged[512+offset:512+offset+len(bad)]=bad
    damaged[1024:1536]=bytes(255-x for x in damaged[512:1024])
    verify(damaged,'2','checkpoint=2',34,'1')
with machine(seed,vga=True,uart=False) as (_,key,_,_,_,_,rows,_,_):
    def wait_for(row,part):
        start=time.monotonic()
        while time.monotonic()-start<6:
            if part in rows()[row]:
                return
            time.sleep(.05)
        raise AssertionError(rows())
    wait_for(20,'Select 1, 2 or 0')
    key('2')
    wait_for(18,'checkpoint=2')
    for code in ('shift+9','q','u','o','t','a','spc','3','4','shift+0','ret'):
        key(code)
    wait_for(16,'x=34 y=34')
    print('VGA and PS/2 only without COM1 passed')
print('Read-only boots:',boots,'serial expectations:',checks,'all media unchanged')
