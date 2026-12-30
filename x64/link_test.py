"""Synthetic point-to-point UART only. Private Unix sockets, no NIC or externally supplied files."""
from contextlib import contextmanager
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
from time import sleep,monotonic
import select
import socket
import subprocess
import sys
import ledger_test as l
import twin_test as t
import clock_test as c

SEND,PEER=0,1
ROLES=(('SEND','COPY'),('PEER',))
IMAGE=tuple(Path('build',k+'.img').read_bytes() for k in ('send','peer'))
BASE=0x11a000
STATE=BASE+1672
BOOTS=[0,0]


def marker(role):
    return ('AXIOM50 '+role+' DISPOSABLE QEMU ONLY').encode().ljust(512,b'\0')


def serial(role):
    return 'AXIOM50-'+role+'-0000001'


def reference():
    # Independent observation/decision model, in scheduled order.
    triples,actions,jobs=l.ORDER
    records=[]
    for k,action in enumerate(actions):
        j,r,s=triples[3*k:3*k+3]
        assert jobs[r,j]==action
        if action not in '345':
            continue
        key=t.CASES[r-1][0][:2].encode()
        body=b'AX50N\1'+bytes([len(records)+1,r])+key+bytes([j+1,ord(action),s,k%4+1,0,0])
        assert len(body)==16
        records.append(body)
    assert len(records)==len(set(v[8:11] for v in records))==17
    return records


NOTICES=reference()
SOURCE=l.history(16,16)


def envelope(body,ack=False):
    if ack:
        body=body[:4]+b'A'+body[5:]
    return body+bytes(255-b for b in body)


def record(side,body):
    return t.seal(((b'AX50TX01',b'AX50RX01')[side]+bytes(8)+body).ljust(512,b'\0'))


def disk(side,n=0,partial=False):
    result=[]
    for i,name in enumerate(ROLES[side]):
        base=marker(name)+(SOURCE[i][512:65*512] if side==SEND else bytes(64*512))
        base+=bytes(64*512)+bytes([0xd0+side*2+i])*(1048576-129*512)
        if i==0:
            for k in range(n+int(partial)):
                raw=record(side,NOTICES[k])
                base=t.put(base,32+k,raw[:512] if k==n else raw)
        result.append(base)
    return tuple(result)


class Media:
    def __init__(self,side,images,wall):
        self.side,self.images,self.wall=side,images,wall

    def attach(self,root,args):
        self.paths=[]
        self.uart=root/'link.sock'
        i=args.index('-serial')
        assert args[i+1]=='none' and args[args.index('-nic')+1]=='none'
        args[i:i+2]=['-chardev',f'socket,id=lab,path={self.uart},server=on,wait=off','-serial','chardev:lab']
        if not self.wall:
            args.extend(['-icount','shift=3,align=off,sleep=off'])
        for unit,(data,role) in enumerate(zip(self.images,ROLES[self.side],strict=True)):
            path=root/f'link-{unit}.raw'
            with path.open('xb') as h:
                h.write(data)
            self.paths.append(path)
            args.extend(['-drive',f'file={path},format=raw,if=none,id=j{unit},cache=writethrough',
                         '-device',f'ide-hd,drive=j{unit},bus=ide.0,unit={unit},serial={serial(role)}'])


@contextmanager
def session(side,n=0,media=None,image=None,wall=False,invalid=False):
    images=disk(side,n) if media is None else media
    device=Media(side,images,wall)
    with t.boot(IMAGE[side] if image is None else image,scratch_disk=device) as g:
        g.side=side
        g.readback=lambda:tuple(p.read_bytes() for p in device.paths)
        with socket.socket(socket.AF_UNIX,socket.SOCK_STREAM) as sock:
            deadline=monotonic()+4
            while not device.uart.exists():
                assert monotonic()<deadline
                sleep(.01)
            sock.settimeout(6)
            sock.connect(str(device.uart))
            g.uart=sock
            if not invalid:
                status(g,'IDLE',n)
                assert g.readback()==images and g.read(0x11a200,4)==n.to_bytes(4,'little')
                assert not any(g.read(STATE,3))
                assert g.read(BASE,16*n)==b''.join(NOTICES[:n]) if n else True
                assert all(g.read(p,4096)==bytes(4096) for p in (0x110000,0x112000,0x114000))
                for j,v in [(20,0x14001),(21,0x15001),(0x11a,0x800000000011a003)]:
                    assert int.from_bytes(g.read(0x4000+8*j,8),'little')&~0x60==v
                if side==SEND:
                    assert g.read(BASE+1152,16*17)==b''.join(NOTICES)
                quiet(g)
            yield g
    BOOTS[side]+=1


def quiet(g):
    assert not select.select([g.uart],[],[],.025)[0]


def status(g,title,n):
    match=('Matching receipts: '+str(n)+' of 17','Local acceptances: '+str(n))[g.side]
    g.wait(lambda r:r[6].startswith('STOPPED') or
           (r[6].startswith(title+'  /') and r[9]==match and g.read(STATE+3,1)==b'\1'))
    r=g.screen()
    assert r[6].startswith(title+'  /') and r[9]==match,(title,n,r[6:22],g.read(STATE,4))
    assert g.read(BASE+512,4)==n.to_bytes(4,'little')
    if title in ('REVIEW','REPLAY','ACCEPTED','RECEIPT ONLY','ACKNOWLEDGED'):
        item=g.read(BASE+1696,16)
        words=r[11].split()
        assert words==['Notice',str(item[6]),'Queue',item[8:10].decode(),'Job',str(item[10]),
                       {'3':'OPEN','4':'ESCALATE','5':'RECOVER'}[chr(item[11])]],r[11]
    return r


def read_frame(g):
    frame=g.uart.recv(32,socket.MSG_WAITALL)
    while len(frame)<32:
        part=g.uart.recv(32-len(frame))
        assert part
        frame+=part
    return frame


def request(s,n):
    before=s.readback()
    s.key('t')
    status(s,'WAITING',n)
    packet=read_frame(s)
    assert packet==envelope(NOTICES[n]) and before==s.readback()
    return packet


def offer(r,n,packet,replay=False):
    before=r.readback()
    r.key('r')
    status(r,'WAITING',n)
    r.uart.sendall(packet)
    status(r,'REPLAY' if replay else 'REVIEW',n)
    assert r.readback()==before and r.read(BASE+1696,16)==packet[:16]
    quiet(r)


def confirm(r,n,packet,replay=False):
    r.key('y')
    status(r,'RECEIPT ONLY' if replay else 'ACCEPTED',n+int(not replay))
    ack=read_frame(r)
    assert ack==envelope(packet[:16],True) and r.readback()==disk(PEER,n+int(not replay))
    return ack


def finish(s,n,ack):
    s.uart.sendall(ack)
    status(s,'ACKNOWLEDGED',n+1)
    assert s.readback()==disk(SEND,n+1)
    quiet(s)


def smoke():
    with session(SEND,wall=True) as s,session(PEER) as r:
        packet=request(s,0)
        offer(r,0,packet)
        ack=confirm(r,0,packet)
        s.key('esc')
        status(s,'IDLE',0)
        assert s.readback()==disk(SEND)
        assert request(s,0)==packet
        offer(r,1,packet,True)
        repeated=confirm(r,1,packet,True)
        assert ack==repeated
        finish(s,0,repeated)
        print('lost first reply, only one local acceptance',s.screen()[6:12],r.screen()[6:12],flush=True)

def baseline():
    wire=[]
    with session(SEND) as s,session(PEER) as r:
        for n in range(17):
            packet=request(s,n)
            offer(r,n,packet)
            ack=confirm(r,n,packet)
            finish(s,n,ack)
            wire.append((packet,ack))
        s.key('t')
        status(s,'COMPLETE',17)
        quiet(s)
        sleep(.1)
        s.capture('link-complete')
        expected=(s.readback(),r.readback())
    assert expected==(disk(SEND,17),disk(PEER,17))
    print('uninterrupted 17',*[sha256(d[0]).hexdigest() for d in expected],flush=True)
    return wire,expected


def interrupted(wire,expected):
    from contextlib import ExitStack
    with ExitStack() as left,ExitStack() as right:
        s=left.enter_context(session(SEND))
        r=right.enter_context(session(PEER))
        for n,(packet,ack) in enumerate(wire):
            if n in (0,8,16):
                assert request(s,n)==packet   # drop the request, not an acknowledgment
                prior=s.readback()
                left.close()
                s=left.enter_context(session(SEND,n,prior))
                assert r.readback()==disk(PEER,n)
            retry=request(s,n)
            assert retry==packet
            offer(r,n,retry)
            lost=confirm(r,n,retry)
            assert lost==ack
            if n in (0,8,16):
                prior=r.readback()
                right.close()
                r=right.enter_context(session(PEER,n+1,prior))
            if n in (1,9,15):
                prior=s.readback()
                left.close()
                s=left.enter_context(session(SEND,n,prior))
            else:
                s.key('esc')
                status(s,'IDLE',n)
            retry=request(s,n)
            assert retry==packet
            offer(r,n+1,retry,True)
            prior=r.readback()
            reply=confirm(r,n+1,retry,True)
            assert reply==lost and prior==r.readback()
            if n==16:
                sleep(.1)
                r.capture('link-replay')
            finish(s,n,reply)
            print('lost receipt',n+1,'replayed without append',flush=True)
        assert (s.readback(),r.readback())==expected
    print('interrupted final files identical',BOOTS,flush=True)


def variant(side,stage):
    flags='USER_TASK TIMER_TASK OBS_TASK LISP_LAB DESK_LAB SELECT_LAB KEEP_LAB INBOX_LAB TWIN_LAB CLOCK_LAB FLOW_LAB LEDGER_LAB LINK_LAB'
    if side==PEER:
        flags+=' PEER_LAB'
    with TemporaryDirectory() as root:
        p=Path(root)/'cut.img'
        subprocess.run(['nasm',*['-D'+k+'=1' for k in flags.split()],'-DTEST_LINK_'+stage+'=1',
                        '-f','bin','-Werror','-w-reloc-abs-word','-o',p,'x64/boot.asm'],check=True)
        return p.read_bytes()


def stopped(g,media):
    rows=c.stop(g)
    assert rows[6].startswith('STOPPED  /  Link closed.'),rows[6:16]
    assert g.readback()==media
    g.type('rty')
    quiet(g)
    assert g.screen()==rows and g.readback()==media


def cuts(wire):
    n=5
    packet,ack=wire[n]
    for side in (PEER,SEND):
        for stage in ('PAY','SEAL'):
            committed=stage=='SEAL'
            after=n+int(committed)
            with session(side,n,image=variant(side,stage)) as g:
                if side==PEER:
                    offer(g,n,packet)
                    g.key('y')
                else:
                    assert request(g,n)==packet
                    g.uart.sendall(ack)
                stopped(g,disk(side,after,not committed))
                media=g.readback()
            with session(side,after,media) as g:
                if side==PEER:
                    offer(g,after,packet,committed)
                    assert confirm(g,after,packet,committed)==ack
                elif committed:
                    assert request(g,n+1)==wire[n+1][0]
                else:
                    assert request(g,n)==packet
                    finish(g,n,ack)
                assert g.readback()==disk(side,n+1)
            print('cut',side,stage,'recovered',flush=True)


def scored():
    smoke()
    wire,expected=baseline()
    interrupted(wire,expected)
    cuts(wire)
    print('scored boots',BOOTS,flush=True)
    return wire,expected

def key_event(g,down):
    g.call('input-send-event',events=[dict(type='key',data=dict(down=down,key=dict(type='qcode',data='y')))])


def controls(wire,expected):
    pkt,ack=wire[0]
    with session(PEER) as r:
        r.uart.sendall(pkt)
        sleep(.08)
        status(r,'IDLE',0)
        r.key('r')
        status(r,'WAITING',0)
        key_event(r,True)
        deadline=monotonic()+5
        while gkey(r)!=0x15:
            assert monotonic()<deadline
            sleep(.005)
        r.uart.sendall(pkt)
        status(r,'REVIEW',0)
        key_event(r,False)
        status(r,'IDLE',0)
        offer(r,0,pkt)
        r.key('esc')
        status(r,'IDLE',0)
        r.key('r')
        status(r,'WAITING',0)
        r.uart.sendall(pkt[:11])
        sleep(.05)
        assert r.read(STATE+1,1)==bytes([11])
        r.key('f10')
        stopped(r,disk(PEER))
    with session(SEND) as s:
        s.uart.sendall(ack)
        sleep(.05)
        status(s,'IDLE',0)
        assert request(s,0)==pkt
        s.uart.sendall(ack[:16])
        sleep(.05)
        s.key('esc')
        status(s,'IDLE',0)
        s.uart.sendall(ack[16:])
        sleep(.05)
        status(s,'IDLE',0)
        assert s.readback()==disk(SEND)
        quiet(s)
    print('idle input, held confirmation, partials and cancellation refused',flush=True)
    # These are deliberate negative fixtures, not a source of positive replies.
    def replace(packet,at,value):
        body=bytearray(packet[:16])
        assert body[at]!=value
        body[at]=value
        return envelope(bytes(body))
    for n,what,bad in [
        (0,'gap',wire[1][0]),(0,'reply as request',ack),(0,'wrong stream',replace(pkt,5,2)),
        (0,'bad mirror',pkt[:-1]+bytes([pkt[-1]^1])),(0,'padding',replace(pkt,15,1)),
        (0,'impossible action',replace(pkt,11,ord('2'))),(0,'mismatched signal',replace(pkt,12,3)),
        (1,'conflicting replay',replace(pkt,11,ord('4'))),
        (1,'duplicate job',replace(wire[1][0],10,pkt[10])),
        (1,'changed queue',replace(wire[1][0],8,ord('7')))]:
        with session(PEER,n) as g:
            g.key('r')
            status(g,'WAITING',n)
            g.uart.sendall(bad)
            stopped(g,disk(PEER,n))
        print('refused request',what,flush=True)
    for n,what,bad in [(0,'echo',pkt),(1,'stale',ack),(0,'other job',replace(ack,10,4)),
                       (0,'other stream',replace(ack,5,4)),(0,'future',wire[1][1])]:
        with session(SEND,n) as g:
            assert request(g,n)==wire[n][0]
            g.uart.sendall(bad)
            stopped(g,disk(SEND,n))
        print('refused reply',what,flush=True)
    # Every storage fixture starts as a fresh private regular file.
    def put(side,q,index,entry):
        images=disk(side,q)
        return (t.put(images[0],32+index,entry),)+images[1:]
    wrong=replace(ack,10,4)
    changed=wrong[:4]+b'N'+wrong[5:16]
    raw=record(PEER,pkt[:16])
    for side,what,bad in [
        (SEND,'earlier format',l.history(16,16)),
        (SEND,'missing source suffix',(disk(SEND)[0],disk(SEND)[1][:512]+l.history(16,15)[1][512:])),
        (SEND,'unexpected acknowledgment',put(SEND,1,0,record(SEND,changed))),
        (PEER,'sender marker',disk(SEND)[:1]),
        (PEER,'capacity',(disk(PEER)[0][:-512],)),
        (PEER,'hole',put(PEER,3,1,bytes(1024))),
        (PEER,'seal mismatch',put(PEER,1,0,raw[:-1]+bytes(1))),
        (PEER,'stale key in second slot',put(PEER,2,1,raw))]:
        with session(side,media=bad,invalid=True) as g:
            stopped(g,bad)
        print('refused media',what,flush=True)
    with session(PEER,0,disk(PEER,0,True)) as g:
        g.key('r')
        status(g,'WAITING',0)
        g.uart.sendall(replace(pkt,11,ord('4')))
        stopped(g,disk(PEER,0,True))
    with session(SEND,2) as s,session(PEER,17,expected[1]) as r:
        for n in range(2,17):
            item=request(s,n)
            offer(r,17,item,True)
            receipt=confirm(r,17,item,True)
            assert (item,receipt)==wire[n]
            finish(s,n,receipt)
        assert (s.readback(),r.readback())==expected
        print('sender rollback recovered with 15 receipt-only replies',flush=True)
    # The two separate snapshots cannot prove what happened between them.
    with session(PEER,15) as r:
        r.key('r')
        status(r,'WAITING',15)
        r.uart.sendall(wire[16][0])
        stopped(r,disk(PEER,15))
    with session(PEER,16) as r:
        offer(r,16,wire[16][0])
        assert confirm(r,16,wire[16][0])==wire[16][1]
        assert r.readback()==expected[1]
        print('recipient rollback accepted the previously committed last notice as new',flush=True)
    # A sender with all receipts cannot observe the peer losing a suffix.
    with session(SEND,17,expected[0]) as s:
        s.key('t')
        status(s,'COMPLETE',17)
        quiet(s)
    print('control boots incl baseline',BOOTS,flush=True)


def gkey(g):
    return g.read(0x100231,1)[0]


if __name__=='__main__':
    assert __debug__
    if '--controls' in sys.argv:
        captured=baseline()
    else:
        captured=scored()
    if '--scored' not in sys.argv:
        controls(*captured)
    for side,k in enumerate(('send','peer')):
        assert Path('build',k+'.img').read_bytes()==IMAGE[side]
        print(k,'boots',BOOTS[side],sha256(IMAGE[side]).hexdigest(),flush=True)
