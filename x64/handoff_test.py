"""A four-review sender and the unchanged Seed 51 recipient. No network."""
from contextlib import contextmanager
from functools import lru_cache
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
from time import monotonic,sleep
import socket
import subprocess
import sys

import progress59_test as p
import keeper_test as k
import link_test as link

assert __debug__
IMAGE=Path('build/handoff.img').read_bytes()
BASE=0x119800
FLAGS=(*p.FLAGS,'-DSHARED_LAB=1','-DREUSE_LAB=1','-DPROGRESS59_LAB=1',
       '-DHANDOFF_LAB=1','-DTEST_PAIR56=1')
SERIAL=tuple(s.replace('59','60') for s in p.SERIAL)
EMPTY=tuple(d.replace(b'AXIOM59',b'AXIOM60',1) for d in p.fresh())
N=0
BATCH=('0123','2222','0330','2101')
KINDS=(3,2,3,3)
TIMES=(1012,)*4


class Model:
    def __init__(self,obs=BATCH,kinds=KINDS,due=TIMES):
        self.obs,self.kinds,self.due=obs,kinds,due
        self.items=[]
        self.jobs=b''
        self.disks=EMPTY
        for i,(o,kind,t) in enumerate(zip(obs,kinds,due,strict=True)):
            if kind==0:
                continue
            pending=p.job(i,1,t,o)
            self.disks=p.apply(self.disks,i,p.record(i,1,pending))
            if kind==1:
                continue
            job=p.job(i,kind,t,o)
            self.jobs+=job
            self.disks=p.apply(self.disks,i,p.record(i,1,job))
            if kind==3:
                for j,ch in enumerate(o,1):
                    if ch in '12':
                        self.items.append(b'AX50N\1'+bytes([len(self.items)+1,i+1])+
                                f'{i+1:02}'.encode()+bytes([j,51,int(ch),j,0,0]))

    def sender(self,n=0,tail=False):
        a,b=self.disks
        assert n+int(tail)<=len(self.items)
        for i,item in enumerate(self.items[:n+int(tail)]):
            rec=(b'AX60TX01'+bytes(8)+item+self.jobs).ljust(512,b'\0')
            seal=bytes(x^255 for x in rec) if i<n else a[(66+2*i)*512:(67+2*i)*512]
            at=(65+2*i)*512
            a=a[:at]+rec+seal+a[at+1024:]
        return a,b

    def receiver(self,n):
        return tuple(k.drive(side,n,items=self.items) for side in (0,1))


def blank():
    # Seed 59 guards the entire unused region. Reserve exactly 32 pairs
    # for the bounded receipt scan; only the first 16 are writable.
    a,b=EMPTY
    return a[:65*512]+bytes(64*512)+a[129*512:],b


EMPTY=blank()


@lru_cache(None)
def fixture(*flags):
    with TemporaryDirectory() as d:
        out=Path(d)/'fixture.img'
        subprocess.run(['nasm',*FLAGS,*['-D'+f for f in flags],'-f','bin','-Werror',
                        '-w-reloc-abs-word','-o',out,'x64/boot.asm'],check=True)
        return out.read_bytes()


class Disks:
    def attach(self,root,args):
        self.paths=[]
        self.uart=root/'sender.sock'
        i=args.index('-serial')
        assert args[i+1]=='none' and args[args.index('-nic')+1]=='none'
        args[i:i+2]=['-chardev',f'socket,id=lab,path={self.uart},server=on,wait=off',
                     '-serial','chardev:lab']
        if not self.wall:
            args.extend(['-icount','shift=3,align=off,sleep=off'])
        args.extend(['-rtc','base=2028-02-29T23:59:55,clock=vm'])
        for i,(data,serial) in enumerate(zip(self.media,self.serial,strict=True)):
            assert i in (0,1) and serial in SERIAL+p.SERIAL+tuple(x.replace("60","62") for x in SERIAL)
            name=root/f'disk{i}.raw'
            self.paths.append(name)
            with name.open('xb') as f:
                f.write(data)
            args.extend(['-drive',f'file={name},format=raw,if=none,id=m{i},cache=writethrough',
                         '-device',f'ide-hd,drive=m{i},bus=ide.0,unit={i},serial='+serial])


@contextmanager
def sender(media=EMPTY,*flags,wall=False,serial=SERIAL,refuse=False,bound=False):
    global N
    d=Disks()
    d.media,d.wall,d.serial=media,wall,serial
    assert not wall or not flags
    if bound:
        program=Path('build/batch62.img').read_bytes() if wall else fixture('BATCH62=1',*flags)
    else:
        program=IMAGE if wall else fixture(*flags)
    with p.boot(program,scratch_disk=d) as g:
        g.paths=d.paths
        g.snapshot=lambda:tuple(path.read_bytes() for path in g.paths)
        with socket.socket(socket.AF_UNIX,socket.SOCK_STREAM) as wire:
            start=monotonic()
            while not d.uart.exists():
                assert monotonic()-start<5
                sleep(.01)
            wire.settimeout(6)
            wire.connect(str(d.uart))
            g.uart=wire
            while True:
                rows=g.screen()
                if rows[1].startswith('AXIOM') and (rows[6].startswith('STOPPED')
                        or g.read(p.BASE+392,1)==b'\1'):
                    break
                assert monotonic()-start<30,rows
                sleep(.02)
            if refuse:
                p.stopped(g,'Shared drive')
            else:
                assert not rows[6].startswith('STOPPED') and ('SEED 62' if bound else 'SEED 60') in rows[1],rows
            p.verify(g,media)
            link.quiet(g)
            yield g
    N+=1


def screen(g,title,m,n):
    g.wait(lambda r:r[6].startswith('STOPPED') or
           (r[6].startswith(title+'  /') and g.read(BASE+1675,1)==b'\1'))
    rows=g.screen()
    assert rows[6].startswith(title+'  /'),rows
    assert 'Private serial link.' in rows[3] and 'does not verify its origin' in rows[18],rows
    assert rows[9]==f'Matching receipts: {n} of {len(m.items)}',rows
    assert int.from_bytes(g.read(BASE+512,4),'little')==n
    assert g.read(BASE+1152,512)==b''.join(m.items).ljust(512,b'\0')
    if title in ('PREVIEW','WAITING','ACKNOWLEDGED'):
        item=m.items[n-int(title=='ACKNOWLEDGED')]
        assert g.read(BASE+1696,16)==item
        assert rows[11].split()==['Notice',str(item[6]),'Queue',item[8:10].decode(),
                                   'Job',str(item[10]),'OPEN']
    return rows


def enter(g,m,n=0,tail=False):
    g.key('f2')
    screen(g,'IDLE',m,n)
    assert g.read(BASE+516,1)==bytes([tail])
    p.verify(g,m.sender(n,tail))
    link.quiet(g)


def preview(g,m,n):
    g.key('t')
    screen(g,'PREVIEW',m,n)
    link.quiet(g)


def request(g,m,n):
    preview(g,m,n)
    g.key('y')
    screen(g,'WAITING',m,n)
    packet=link.read_frame(g)
    assert packet==link.envelope(m.items[n])
    link.quiet(g)
    return packet


def accept(g,m,n,packet,replay=False):
    assert g.readback()==m.receiver(n+replay)
    link.offer(g,n+replay,packet,replay)
    g.key('y')
    link.status(g,'RECEIPT ONLY' if replay else 'ACCEPTED',n+1)
    ack=link.read_frame(g)
    assert ack==link.envelope(m.items[n],True)
    assert g.readback()==m.receiver(n+1)
    link.quiet(g)
    return ack


def finish(g,m,n,ack):
    g.uart.sendall(ack)
    screen(g,'ACKNOWLEDGED',m,n+1)
    p.verify(g,m.sender(n+1))
    link.quiet(g)


def schedule(g,wall=False,obs=BATCH,kinds=KINDS,model=Model):
    for i,o in enumerate(obs):
        p.command(g,i,o+'d')
        p.check(g,i,'PAUSED')
    due=tuple(row[1] for row in p.states(g))
    m=model(obs,kinds,due)
    p.verify(g,model(obs,(1,)*4,due).sender())
    link.quiet(g)
    for i in reversed(range(4)):
        p.command(g,i,'a' if kinds[i]==3 else 'c')
        p.check(g,i,'ARMED' if kinds[i]==3 else 'CANCELLED')
    if not wall:
        g.type('gtt')
    p.ready(g,['DONE' if z==3 else 'CANCELLED' for z in kinds],timeout=23)
    for i,row in enumerate(p.states(g)):
        assert row[5]==int(kinds[i]==3)
        if row[5]:
            assert due[i]<=row[8]<=due[i]+3
    p.verify(g,m.sender())
    p.clean(g)
    link.quiet(g)
    return m


def smoke():
    with sender() as s:
        m=schedule(s)
        assert len(m.items)==5
        print('terminal',m.due)
        enter(s,m)
        with k.boot(m.receiver(0)) as r:
            packet=request(s,m,0)
            ack=accept(r,m,0,packet)
            finish(s,m,0,ack)
        print('first receipt',s.screen()[11])


def _complete(g,m):
    g.key('t')
    screen(g,'COMPLETE',m,len(m.items))
    g.type('yty')
    screen(g,'COMPLETE',m,len(m.items))
    p.verify(g,m.sender(len(m.items)))
    link.quiet(g)


def _baseline(wall=False,obs=BATCH,kinds=KINDS):
    with sender(wall=wall) as s:
        m=schedule(s,wall,obs,kinds)
        if wall:
            s.capture('handoff60-schedule')
        enter(s,m)
        with k.boot(m.receiver(0),wall=wall) as r:
            for n in range(len(m.items)):
                packet=request(s,m,n)
                ack=accept(r,m,n,packet)
                finish(s,m,n,ack)
                if wall and n==0:
                    s.capture('handoff60-ack')
                    r.capture('handoff60-accepted')
                print('notice',n+1,packet[:16].hex())
            _complete(s,m)
            return m,s.snapshot(),r.readback()


def live():
    m,a,b=_baseline(True)
    print('ordinary due',m.due)
    with sender(a,wall=True) as s,k.boot(b,wall=True) as r:
        k.link.status(r,'IDLE',len(m.items))
        assert r.readback()==b
        assert not any(z[5] for z in p.states(s))
        enter(s,m,len(m.items))
        _complete(s,m)
        link.quiet(r)
        print('ordinary restored',len(m.items))


def full():
    m,a,b=_baseline(False,('1212','1122','2211','2112'),(3,)*4)
    assert len(m.items)==16
    with sender(a) as s:
        enter(s,m,16)
        _complete(s,m)


def loss():
    from contextlib import ExitStack
    m,expected_a,expected_b=_baseline()
    assert len(m.items)==5 and m.due==TIMES
    with ExitStack() as stx, ExitStack() as srx:
        s=stx.enter_context(sender())
        assert schedule(s).items==m.items
        enter(s,m)
        r=srx.enter_context(k.boot(m.receiver(0)))
        for n in range(len(m.items)):
            pkt=request(s,m,n)
            ack=accept(r,m,n,pkt)
            # Never pass this reply to the sender. Kill and restore the two
            # endpoints one at a time, alternating which goes first.
            for step in range(2):
                if (step+n)%2==0:
                    old=s.snapshot()
                    assert old==m.sender(n)
                    stx.close()
                    s=stx.enter_context(sender(old))
                    assert not any(z[5] for z in p.states(s))
                    enter(s,m,n)
                else:
                    old=r.readback()
                    assert old==m.receiver(n+1)
                    srx.close()
                    r=srx.enter_context(k.boot(old))
                    link.status(r,'IDLE',n+1)
                    link.quiet(r)
            retry=request(s,m,n)
            assert retry==pkt
            replay=accept(r,m,n,retry,True)
            assert replay==ack
            if n==0:
                r.capture('handoff60-replay')
            finish(s,m,n,replay)
            print('replayed',n+1,'sender first' if not n%2 else 'recipient first')
        _complete(s,m)
        assert (s.snapshot(),r.readback())==(expected_a,expected_b)
        print('identical disks',*[sha256(b).hexdigest() for b in expected_a+expected_b])


def _halt(g,media):
    p.stopped(g)
    p.verify(g,media)
    assert not any(g.read(BASE,2048))
    link.quiet(g)


def _idle(g,media):
    link.quiet(g)
    assert g.read(0x11afff,1)==b'\0'
    p.verify(g,media)


def gates():
    m=Model()
    for media in (EMPTY,Model(kinds=(1,3,3,3)).sender(),
                  (m.disks[0],EMPTY[1]),Model(kinds=(3,3,2,0)).sender()):
        with sender(media) as g:
            g.key('f2')
            g.type('ty')
            sleep(.06)
            _idle(g,media)
    with sender(m.disks) as g:
        g.type('n3333dac')
        g.uart.sendall(b'yTY')
        _idle(g,m.disks)
        enter(g,m)
        g.type('yn0123da')
        screen(g,'IDLE',m,0)
        link.quiet(g)
        preview(g,m,0)
        g.uart.sendall(b'Y')
        g.key('t')
        screen(g,'PREVIEW',m,0)
        link.quiet(g)
        g.key('esc')
        screen(g,'IDLE',m,0)
        g.key('y')
        link.quiet(g)
        packet=request(g,m,0)
        ack=link.envelope(packet[:16],True)
        g.uart.sendall(ack[:31])
        sleep(.05)
        screen(g,'WAITING',m,0)
        assert g.read(BASE+1673,1)==bytes([31])
        p.verify(g,m.disks)
        g.key('esc')
        screen(g,'IDLE',m,0)
        g.uart.sendall(ack)
        sleep(.05)
        screen(g,'IDLE',m,0)
        p.verify(g,m.disks)
        link.quiet(g)
        g.key('f10')
        _halt(g,m.disks)
        print('cancelled before transmission and after short reply')
    with sender(m.disks) as g:
        enter(g,m)
        preview(g,m,0)
        g.key('f10')
        _halt(g,m.disks)
    with sender() as g:
        quiet=schedule(g,False,('0330','0000','3333','1111'),(3,3,3,2))
        assert not quiet.items
        enter(g,quiet)
        _complete(g,quiet)
    for side in range(2):
        ids=list(SERIAL)
        ids[side]=p.SERIAL[side]
        with sender(EMPTY,serial=ids,refuse=True) as g:
            pass
    print('silent, early, cancelled, stopped and wrong serial')


def faulty():
    for phase in (6,7):
        m=Model(kinds=(1,3,3,3),due=(1010,)*4)
        with sender(m.disks,'TEST_LANE56=0','TEST_PHASE56='+str(phase),'TEST_SPIN56') as g:
            g.type('ag')
            p.check(g,0,'CHECK DISK')
            assert p.states(g)[0][7]==40
            g.key('f2')
            g.type('ty')
            sleep(.05)
            _idle(g,p.mark(m.disks,0))
            p.clean(g)
            print('fault',phase)
    m=Model()
    for n,case in ((0,'damage'),(0,'request'),(0,'ahead'),(1,'stale')):
        data=m.sender(n)
        with sender(data) as g:
            enter(g,m,n)
            pkt=request(g,m,n)
            ack=link.envelope(pkt[:16],True)
            responses={'damage':ack[:-1]+bytes([ack[-1]^1]),'request':pkt,
                       'ahead':link.envelope(m.items[1],True),
                       'stale':link.envelope(m.items[0],True)}
            g.uart.sendall(responses[case])
            _halt(g,data)
            print('reply refused',case)
    # Negative control: a byte-perfect acknowledgment from the harness
    # is not a receipt from a person or even proof a recipient exists.
    with sender(m.disks) as g:
        enter(g,m)
        request(g,m,0)
        finish(g,m,0,link.envelope(m.items[0],True))
        print('matching test reply accepted without any recipient')


def interrupted():
    m=Model()
    for stage in ('PAY','SEAL'):
        with k.boot(m.receiver(0)) as r:
            with sender(m.disks,'TEST_LINK_'+stage) as g:
                enter(g,m)
                ack=accept(r,m,0,request(g,m,0))
                g.uart.sendall(ack)
                after=m.sender(0,True) if stage=='PAY' else m.sender(1)
                _halt(g,after)
                saved=g.snapshot()
            with sender(saved) as g:
                if stage=='PAY':
                    enter(g,m,0,True)
                    packet=request(g,m,0)
                    retry=accept(r,m,0,packet,True)
                    assert retry==ack
                    finish(g,m,0,retry)
                else:
                    enter(g,m,1)
                    preview(g,m,1)
                p.verify(g,m.sender(1))
                assert r.readback()==m.receiver(1)
                print('receipt interruption',stage)


def _substitute(g,disks):
    # Change only disposable files BETWEEN operations, never during ATA I/O.
    for path,blob in zip(g.paths,disks,strict=True):
        if path.read_bytes()==blob:
            continue
        with path.open('r+b') as stream:
            stream.write(blob)


def changes():
    m=Model()
    # All wire proposals are identical, but times changed on another
    # slot. Catch substitutions even of internally coherent pairs.
    other=Model(due=(1012,1013,1012,1012))
    assert m.items==other.items
    for stage in ('open','preview','send','ack'):
        for drop in ('queue','progress','both'):
            with sender(m.disks) as g:
                if stage!='open':
                    enter(g,m)
                if stage=='send':
                    preview(g,m,0)
                if stage=='ack':
                    request(g,m,0)
                disks=(m.disks[0] if drop=='progress' else other.disks[0],
                       m.disks[1] if drop=='queue' else other.disks[1])
                _substitute(g,disks)
                if stage=='ack':
                    g.uart.sendall(link.envelope(m.items[0],True))
                else:
                    g.key({'open':'f2','preview':'t','send':'y'}[stage])
                _halt(g,disks)
                print('refused substitution',stage,drop)
    # Old local receipts on different, otherwise valid terminal records.
    a=m.sender(1)[0]
    data=other.disks[0][:65*512]+a[65*512:],other.disks[1]
    with sender(data) as g:
        g.key('f2')
        _halt(g,data)
        print('cross-batch receipt refused')


def damage():
    m=Model()
    a,b=m.sender(2)
    for case in ('gap','half','moved','padding','both','unused'):
        d=bytearray(a)
        if case=='gap':
            d[65*512:67*512]=bytes(1024)
        if case=='half':
            d[66*512:67*512]=bytes(512)
        if case=='moved':
            d[65*512:67*512]=d[67*512:69*512]
        if case=='padding':
            d[68*512-2]^=1
        if case=='both':
            for j in (65,66):
                d[j*512+26]^=1
        if case=='unused':
            d[111*512]^=1
        pair=bytes(d),b
        with sender(pair) as g:
            g.key('f2')
            _halt(g,pair)
            print('bad receipt refused',case)
    # An unsolicited full reply, or a queued one before Y, is not a
    # matching response to an outstanding request.
    with sender(m.disks) as g:
        enter(g,m)
        preview(g,m,0)
        g.uart.sendall(link.envelope(m.items[0],True))
        sleep(.06)
        g.key('y')
        screen(g,'WAITING',m,0)
        assert link.read_frame(g)==link.envelope(m.items[0])
        sleep(.05)
        screen(g,'WAITING',m,0)
        p.verify(g,m.disks)
        link.quiet(g)
        print('early complete reply ignored')


def suite(groups):
    for name in sys.argv[1:] or groups:
        old=N,k.BOOTS
        groups[name]()
        assert IMAGE==Path('build/handoff.img').read_bytes()
        print(name,N-old[0],k.BOOTS-old[1],'sender/recipient boots passed')
    print('total',N,k.BOOTS,sha256(IMAGE).hexdigest())


if __name__=='__main__':
    suite({f.__name__:f for f in (smoke,changes,damage,gates,faulty,interrupted,live,full,loss,)})
