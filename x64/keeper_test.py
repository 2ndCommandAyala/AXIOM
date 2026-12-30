"""Acceptance history on two distinct disposable QEMU drives. No real transport."""
from contextlib import contextmanager
from ctypes import CDLL,c_uint,c_void_p
from hashlib import sha256
from pathlib import Path
from random import Random
from struct import pack
from tempfile import TemporaryDirectory
from time import monotonic,sleep
import socket
import subprocess
import sys

import link_test as link
import twin_test as t
from link_test import NOTICES,BASE,STATE,SEND,PEER,quiet,status,request,finish,offer,read_frame,envelope

IMAGE=Path('build/keeper.img')
LOCAL=BASE+2048
ROLES=('PEER','KEEP')
BOOTS=0


def serial(role):
    return 'AXIOM51-'+role+'-0000001'


def marker(role):
    return ('AXIOM51 '+role+' DISPOSABLE QEMU ONLY').encode().ljust(512,b'\0')


def row(side,item):
    return t.seal(((b'AX51RX01',b'AX51KP01')[side]+bytes(8)+item).ljust(512,b'\0'))


def drive(side,n,partial=False,items=NOTICES):
    assert 0<=n<=n+int(partial)<=len(items)<=32
    base=marker(ROLES[side])+bytes([0xa1+side])*(64*512)+bytes(64*512)
    base+=bytes([0xd1+side])*(1048576-len(base))
    for i in range(n+int(partial)):
        entry=row(side,items[i])
        base=t.put(base,32+i,entry[:512] if i==n else entry)
    return base


def pair(n,k=None,p=False,q=False):
    return drive(0,n,p),drive(1,n if k is None else k,q)


def snapshot(n,partial=False,items=NOTICES):
    return b''.join(items[:n+int(partial)]).ljust(512,b'\0')+pack('<II',n,int(partial))


class Devices:
    def __init__(self,media,wall,ids):
        self.media,self.wall,self.ids=media,wall,ids

    def attach(self,root,args):
        self.paths=[]
        self.uart=root/'keeper.sock'
        i=args.index('-serial')
        assert args[i+1]=='none' and args[args.index('-nic')+1]=='none'
        args[i:i+2]=['-chardev',f'socket,id=sim,path={self.uart},server=on,wait=off','-serial','chardev:sim']
        if not self.wall:
            args.extend(['-icount','shift=3,align=off,sleep=off'])
        for unit,(body,name) in enumerate(zip(self.media,self.ids,strict=True)):
            assert unit<2 and name in tuple(map(serial,ROLES))+(link.serial('PEER'),)+tuple(serial(r).replace('51','62') for r in ROLES)
            if body is None:
                self.paths.append(None)
                continue
            path=root/f'acceptance-{unit}.raw'
            with path.open('xb') as fd:
                fd.write(body)
            self.paths.append(path)
            args.extend(['-drive',f'file={path},format=raw,if=none,id=j{unit},cache=writethrough',
                         '-device',f'ide-hd,drive=j{unit},bus=ide.0,unit={unit},serial={name}'])


@contextmanager
def boot(media,image=None,wall=False,ids=tuple(map(serial,ROLES))):
    global BOOTS
    device=Devices(media,wall,ids)
    with t.boot(image or IMAGE.read_bytes(),scratch_disk=device) as g:
        g.side=PEER
        g.paths=device.paths
        g.readback=lambda:tuple(p.read_bytes() if p else None for p in device.paths)
        with socket.socket(socket.AF_UNIX,socket.SOCK_STREAM) as s:
            deadline=monotonic()+5
            while not device.uart.exists():
                assert monotonic()<deadline
                sleep(.01)
            s.settimeout(6)
            s.connect(str(device.uart))
            g.uart=s
            # QMP is available while SeaBIOS may still be loading the floppy.
            # Budget firmware separately; never change the guest PIT or the
            # normal six-second command response bound.
            start=monotonic()
            while True:
                rows=g.screen()
                if rows[1].startswith('AXIOM') or rows[6].startswith('STOPPED'):
                    break
                assert monotonic()-start<30,rows[:10]
                sleep(.04)
            if monotonic()-start>6:
                print('slow firmware/startup seconds',round(monotonic()-start,2),flush=True)
            yield g
    BOOTS+=1


def idle(g,n,partial=False):
    r=status(g,'IDLE',n)
    assert g.read(BASE,520)==snapshot(n,partial)
    assert g.read(LOCAL,520)==snapshot(n)
    assert g.readback()==pair(n,q=partial)
    assert bool(r[13])==partial
    assert not any(g.read(STATE,3))
    assert all(g.read(p,4096)==bytes(4096) for p in (0x110000,0x112000,0x114000))
    quiet(g)


def gate(g,n,k,p=False):
    r=g.wait(lambda r:r[6].startswith('STOPPED') or
             (r[6].startswith('REPAIR ONLY') and g.read(STATE+3,1)==b'\1'))
    assert r[6].startswith('REPAIR ONLY'),r[6:22]
    assert r[9]=='Recipient records: '+str(n)
    assert r[11]=='Separate acceptance log: '+str(k)
    assert r[13]=='Missing local copies: '+str(k-n)
    assert g.read(BASE,520)==snapshot(k) and g.read(LOCAL,520)==snapshot(n,p)
    assert g.readback()==pair(n,k,p)
    quiet(g)
    return r


def repair(g,n,k,p=False,capture=False):
    start=gate(g,n,k,p)
    before=g.readback()
    g.type('ry')
    g.uart.sendall(envelope(NOTICES[n]))
    sleep(.04)
    assert gate(g,n,k,p)==start
    g.key('c+y')
    sleep(.04)
    assert gate(g,n,k,p)==start
    g.type('c\x1b')
    sleep(.04)
    assert gate(g,n,k,p)==start
    if capture:
        sleep(.08)
        g.capture('keeper-gate')
    g.key('c')
    g.wait(lambda r:r[21].startswith('Y copies only'))
    assert g.readback()==before
    g.key('y')
    deadline=monotonic()+24
    while True:
        rows=g.screen()
        if rows[6].startswith(('RESTORED','STOPPED')) and 'HLT=1' in g.call(
                'human-monitor-command',**{'command-line':'info registers'}):
            break
        assert monotonic()<deadline,rows[6:22]
        sleep(.02)
    rows=g.screen()
    assert rows[6].startswith('RESTORED') and rows[9]=='Recipient records: '+str(k),rows
    assert g.readback()==pair(k) and g.readback()[1]==before[1]
    g.type('ry')
    quiet(g)
    assert g.screen()==rows and g.readback()==pair(k)
    if capture:
        sleep(.08)
        g.capture('keeper-restored')
    return g.readback()


def reply(g,n,packet,replay=False):
    before=g.readback()
    g.key('y')
    done=n+int(not replay)
    status(g,'RECEIPT ONLY' if replay else 'ACCEPTED',done)
    ack=read_frame(g)
    assert ack==envelope(packet[:16],True)
    assert g.readback()==(before if replay else pair(done))
    return ack


def regression_case():
    # Use a genuine sender frame, not a host-created positive decision.
    with link.session(SEND,16) as s:
        item=request(s,16)
        with link.session(PEER,16) as old:
            offer(old,16,item)
            lost=link.confirm(old,16,item)
            assert old.readback()==link.disk(PEER,17)
        with boot(pair(16,17)) as g:
            restored=repair(g,16,17,capture=True)
        with boot(restored) as g:
            idle(g,17)
            offer(g,17,item,True)
            ack=reply(g,17,item,True)
            assert lost==ack
            finish(s,16,ack)
    print('Seed 50 accepted again; Seed 51 repaired first and replied without append',flush=True)

def trial():
    wire=[]
    with link.session(SEND) as s,boot(pair(0),wall=True) as r:
        idle(r,0)
        for n in range(17):
            packet=request(s,n)
            offer(r,n,packet)
            ack=reply(r,n,packet)
            # Lose every initial reply. No new authority from repeated bytes.
            s.key('esc')
            status(s,'IDLE',n)
            assert request(s,n)==packet
            offer(r,n+1,packet,True)
            assert reply(r,n+1,packet,True)==ack
            finish(s,n,ack)
            wire.append((packet,ack))
        assert s.readback()==link.disk(SEND,17)
        complete=r.readback()
        assert complete==pair(17)
    print('17 accepted, 17 replies lost, 17 receipt-only retries',*[sha256(d).hexdigest() for d in complete],flush=True)
    # Lost entire local history; keeper retained. No acceptance during repair.
    with boot((pair(0)[0],complete[1])) as r:
        restored=repair(r,0,17)
        assert restored==complete
    with link.session(SEND,2) as old,boot(restored) as r:
        idle(r,17)
        for n in range(2,17):
            packet=request(old,n)
            assert packet==wire[n][0]
            offer(r,17,packet,True)
            ack=reply(r,17,packet,True)
            assert ack==wire[n][1]
            finish(old,n,ack)
        assert old.readback()==link.disk(SEND,17) and r.readback()==complete
    print('complete view rebuilt; stale sender recovered 15 replies',flush=True)
    return wire


def variant(cut,bound=False):
    flags='USER_TASK TIMER_TASK OBS_TASK LISP_LAB DESK_LAB SELECT_LAB KEEP_LAB INBOX_LAB TWIN_LAB CLOCK_LAB FLOW_LAB LEDGER_LAB LINK_LAB PEER_LAB KEEPER_LAB'
    if bound:
        flags+=' BATCH62'
    with TemporaryDirectory() as root:
        p=Path(root)/'cut.img'
        subprocess.run(['nasm',*['-D'+k+'=1' for k in flags.split()],'-DTEST_KEEPER_CUT='+str(cut),
                        '-f','bin','-Werror','-w-reloc-abs-word','-o',p,'x64/boot.asm'],check=True)
        return p.read_bytes()


def cuts(wire):
    n=8
    packet,ack=wire[n]
    for cut in (1,2,3,4):
        shape=[None,(n,n,False,True),(n,n+1,False,False),
               (n,n+1,True,False),(n+1,n+1,False,False)][cut]
        with boot(pair(n),variant(cut)) as g:
            idle(g,n)
            offer(g,n,packet)
            g.key('y')
            link.stopped(g,pair(*shape))
            media=g.readback()
        if cut in (2,3):
            with boot(media) as g:
                media=repair(g,n,n+1,cut==3)
        with boot(media) as g:
            done=n+int(cut>1)
            idle(g,done,cut==1)
            offer(g,done,packet,cut>1)
            assert reply(g,done,packet,cut>1)==ack
            assert g.readback()==pair(n+1)
        print('acceptance cut',cut,'recovered',flush=True)
    for cut in (1,2,5):
        # Third interrupted repair stops after the third payload, with
        # two complete rows already added. The original keeper never changes.
        n,k=10,17
        local=n+cut//2
        partial=bool(cut%2)
        with boot(pair(n,k),variant(cut)) as g:
            gate(g,n,k)
            g.type('cy')
            link.stopped(g,pair(local,k,partial))
            media=g.readback()
        with boot(media) as g:
            media=repair(g,local,k,partial)
        with boot(media) as g:
            idle(g,k)
            offer(g,k,wire[-1][0],True)
            assert reply(g,k,wire[-1][0],True)==wire[-1][1]
            assert g.readback()==pair(k)
        print('repair cut',cut,'recovered',flush=True)
    print('history boots',BOOTS,link.BOOTS,flush=True)

def matrix():
    # Rank 2n = n complete. Rank 2n+1 also has the next payload, unsealed.
    # An even keeper may restore any earlier compatible local prefix.
    # An odd keeper admits only exactly the underlying complete local view.
    examples=[]
    prefixes=[snapshot(i//2,i%2) for i in range(35)]
    for i,left in enumerate(prefixes):
        for j,right in enumerate(prefixes):
            expected=0
            if j%2==0:
                if i==j:
                    expected=1
                elif i<j:
                    expected=2
            elif i==j-1:
                expected=3
            examples.append((left,right,expected))
    print('ordered pairs by refusal / exact / repair / pending',
          [sum(e==k for _,_,e in examples) for k in range(4)],flush=True)
    good=snapshot(17)
    def alter(s,i):
        return s[:i]+bytes([s[i]^128])+s[i+1:]
    for i in range(16):
        bad=alter(good,i)
        examples.extend([(bad,good,0),(good,bad,0),(bad,bad,0)])
    full=[b'AX50N\1'+bytes([i+1,i//4+1])+('%02d'%(i//4+1)).encode()+
          bytes([i%4+1,51,1,i%4+1,0,0]) for i in range(32)]
    last=snapshot(32,items=full)
    changed=good[:11]+b'4'+good[12:]
    examples.extend([(last,last,1),(snapshot(31,True,full),last,2),
                     (last,last[:516]+pack('<I',1),0),(changed,good,0)])
    for pos in [400,516,519]:
        bad=alter(good,pos)
        examples.append((bad,bad,0))
    assert len(examples)==1280 and all(len(a)==len(b)==520 for a,b,_ in examples)
    fn=CDLL(str(Path('build/keeper.so').resolve())).keeper_check
    fn.argtypes=[c_void_p,c_void_p]
    fn.restype=c_uint
    for i,(a,b,want) in enumerate(examples):
        assert fn(a,b)==want,(i,want,fn(a,b))
    return examples


def arm():
    sys.path.insert(0,str(Path('arm64').resolve()))
    from arm_review import run_image
    examples=matrix()
    elf=Path('build/keeper-arm.elf')
    frozen=elf.read_bytes()
    assert frozen[:6]==b'\x7fELF\x02\x01' and frozen[18:20]==b'\xb7\x00'
    results=[]
    for seed in (5101,5102):
        shuffled=Random(seed).sample(examples,len(examples))
        payload=b''.join(a+b for a,b,_ in shuffled)
        expect=bytes(result for _,_,result in shuffled)
        got=run_image(str(elf),[('pairs',0x42200000,payload)],b'51')
        assert got==expect and frozen==elf.read_bytes()
        results.append(got)
        print('ARM match',seed,len(got),'UART=RAM, input unchanged',
              sha256(got).hexdigest(),flush=True)
    assert results[0]!=results[1]
    print('ARM ELF',sha256(frozen).hexdigest(),flush=True)

def negative():
    ids=tuple(map(serial,ROLES))
    base=pair(17)
    # The changed first action is legal in isolation. Equal lengths cannot
    # replace full prefix comparison. All mutations are on private test files.
    other=list(NOTICES)
    other[0]=other[0][:11]+b'4'+other[0][12:]
    assert other[0]!=NOTICES[0]
    changed=(drive(0,17,items=other),drive(1,17,items=other))
    torn=t.put(base[1],48,row(1,NOTICES[-1])[:-1]+b'\0')
    for name,images,roles in [
        ('missing keeper',(base[0],None),ids),
        ('missing view',(None,base[1]),ids),
        ('wrong capacity',(base[0],base[1][:-512]),ids),
        ('old recipient',(link.disk(PEER,17)[0],base[1]),ids),
        ('exchanged devices',base[::-1],ids),
        ('exchanged serials',base,ids[::-1]),
        ('old serial',base,(link.serial('PEER'),ids[1])),
        ('older keeper',pair(17,16),ids),
        ('unbacked local tail',pair(16,16,True),ids),
        ('ambiguous pending tails',pair(16,16,True,True),ids),
        ('incomplete keeper and gap',pair(14,16,False,True),ids),
        ('mismatched prefix',(changed[0],base[1]),ids),
        ('different valid longer copy',(drive(0,1,items=other),base[1]),ids),
        ('different partial local',(drive(0,0,True,other),base[1]),ids),
        ('bad seal',(base[0],torn),ids),
        ('keeper hole',(base[0],t.put(base[1],34,bytes(1024))),ids),
        ('view hole',(t.put(base[0],39,bytes(1024)),base[1]),ids),
        ('duplicate ordinal',tuple(t.put(d,34,row(i,NOTICES[0])) for i,d in enumerate(base)),ids)]:
        with boot(images,ids=roles) as g:
            link.stopped(g,images)
        print('denied',name,flush=True)
    with link.session(PEER,media=base[:1],invalid=True) as earlier:
        link.stopped(earlier,base[:1])
    with boot(pair(16,17)) as g:
        gate(g,16,17)
        g.key('c')
        g.wait(lambda r:r[21].startswith('Y copies only'))
        g.key('f10')
        link.stopped(g,pair(16,17))
    print('reverse compatibility and stop controls',flush=True)
    for n in (16,17):
        initial=pair(n,17)
        replacement=drive(0,n,items=other),changed[1]
        with boot(initial) as g:
            if n==16:
                gate(g,16,17)
                g.key('c')
                g.wait(lambda r:r[21].startswith('Y copies only'))
            else:
                idle(g,17)
                offer(g,17,envelope(NOTICES[-1]),True)
            g.call('stop')
            for unit,path in enumerate(g.paths):
                assert path.parent==g.root and path.name==f'acceptance-{unit}.raw'
                with path.open('r+b') as fd:
                    fd.seek(65*512)
                    assert fd.write(replacement[unit][65*512:67*512])==1024
            assert g.readback()==replacement
            g.call('cont')
            g.key('y')
            link.stopped(g,replacement)
    print('both copies changed after preview, repair and replay blocked',flush=True)
    with boot(pair(0,q=True)) as g:
        idle(g,0,True)
        g.key('r')
        status(g,'WAITING',0)
        g.uart.sendall(envelope(other[0]))
        link.stopped(g,pair(0,q=True))
    with link.session(SEND,16) as s,boot(pair(16)) as g:
        # Joint loss is still invisible: both copies forgot notice 17.
        idle(g,16)
        packet=request(s,16)
        g.key('r')
        status(g,'WAITING',16)
        link.key_event(g,True)
        limit=monotonic()+5
        while link.gkey(g)!=0x15:
            assert monotonic()<limit
            sleep(.01)
        g.uart.sendall(packet)
        status(g,'REVIEW',16)
        link.key_event(g,False)
        idle(g,16)
        offer(g,16,packet)
        ack=reply(g,16,packet)
        finish(s,16,ack)
        assert g.readback()==base
    print('held Y refused; joint rollback permitted a repeat acceptance',flush=True)
    print('control boots',BOOTS,link.BOOTS,flush=True)


if __name__=='__main__':
    assert __debug__
    if '--arm' in sys.argv:
        arm()
    else:
        frozen=IMAGE.read_bytes()
        assert len(frozen)==1474560 and not any(frozen[0xb000:])
        assert frozen.count(Path('build/keeper.bin').read_bytes())==1
        matrix()
        if '--controls' not in sys.argv:
            regression_case()
            cuts(trial())
        if '--history' not in sys.argv:
            negative()
        assert frozen==IMAGE.read_bytes()
        print('total boots',BOOTS+sum(link.BOOTS),'keeper sha256',sha256(frozen).hexdigest(),flush=True)
