"""Fresh keyboard to receipt. Synthetic emulation only, no network or accounts."""
from contextlib import contextmanager
from hashlib import sha256
from pathlib import Path
from time import sleep
import sys
import link_test as w
import keeper_test as k
from link_test import l,t

assert __debug__
IMAGE=Path('build/route.img').read_bytes()
assert len(IMAGE)==1474560 and not any(IMAGE[0xb000:])
FLAG=0x11afff
ROLES=('SEND','COPY')
def mark(role):
    return w.marker(role).replace(b'AXIOM50',b'AXIOM53')

# Construct actual initial disks without accessing any reference history.
EMPTY=tuple(mark(role)+bytes(128*512)+bytes([0xd0+i])*(1048576-129*512)
            for i,role in enumerate(ROLES))
assert all(mark(role) in IMAGE and w.marker(role) not in IMAGE for role in ROLES)


def expected(q,n,acks=0):
    assert not acks or q==n==16
    disk=list(EMPTY)
    for i,old in enumerate(l.history(q,n)):
        disk[i]=disk[i][:512]+old[512:65*512]+disk[i][65*512:]
    for j in range(acks):
        disk[0]=t.put(disk[0],32+j,w.record(w.SEND,w.NOTICES[j]))
    return tuple(disk)


class Device(w.Media):
    def attach(self,root,args):
        super().attach(root,args)
        for role in ROLES:
            target=next(i for i,arg in enumerate(args) if arg.endswith('serial='+w.serial(role)))
            args[target]=args[target].replace('AXIOM50-','AXIOM53-')


boots=0
@contextmanager
def sender(media=EMPTY,legacy=False):
    global boots
    d=(w.Media if legacy else Device)(w.SEND,media,False)
    with t.boot(IMAGE,scratch_disk=d) as g:
        g.side=w.SEND
        g.medium,g.receipt=d.paths
        g.readback=lambda:tuple(p.read_bytes() for p in d.paths)
        with w.socket.socket(w.socket.AF_UNIX,w.socket.SOCK_STREAM) as s:
            s.settimeout(6)
            s.connect(str(d.uart))
            g.uart=s
            limit=w.monotonic()+30
            while not g.screen()[1].startswith('AXIOM'):
                assert w.monotonic()<limit,g.screen()[:9]
                sleep(.025)
            yield g
    boots+=1


def local(g):
    assert g.read(FLAG,1)==bytes(1)
    w.quiet(g)


def enter(g,q):
    for i in (q-2,q-1):
        t.submit(g,i)
        line,use=t.CASES[i//2]
        t.state(g,expected(i+1,q-2)[0],i+1,line,t.score(line,use) if i%2 else None,
                published=bool(i%2))
        assert g.readback()==expected(i+1,q-2)
    l.command(g,q,q-2)
    l.pending(g,q,expected(q,q-1))
    local(g)


def verify(g,q):
    g.key('v')
    g.wait(lambda r:r[6].startswith('STOPPED') or g.read(l.f.BASE+3,1)==b'\1')
    rows=g.screen()
    assert rows[6].startswith('RECORDED'),rows[6:22]
    data,frames,timers=l.f.inspect(g)
    size=2*q
    actions=l.ORDER[1][:size]
    assert data[32:64]==bytes(map(int,l.RAW[:size])).ljust(32,b'\0')
    assert data[64:160]==l.ORDER[0][:3*size].ljust(96,b'\0')
    assert data[192:224]==actions.encode().ljust(32,b'\0')
    assert rows[13]=='Decisions:  '+l.f.grouped(''.join('-?HOER'[int(c)] for c in actions))
    assert rows[15]=='Proposed notices: '+str(sum(c in '345' for c in actions))
    for i in range(2):
        l.trace(frames[i],result=size)
        l.c.ok(timers[i],6+i)
    assert g.readback()==expected(q,q)
    l.f.reset(g,expected(q,q))
    local(g)
    print('checked round',q//2,actions[-4:])


def smoke():
    with sender() as g:
        t.ordinary(g,EMPTY,0)
        local(g)
        enter(g,2)
        verify(g,2)


def open_link(g,n):
    media=expected(16,16,n)
    assert g.readback()==media
    local(g)
    g.key('f2')
    w.status(g,'IDLE',n)
    assert g.read(FLAG,1)==b'\1' and g.readback()==media
    assert g.read(w.BASE+1152,272)==b''.join(w.NOTICES)
    g.type('npgovsy')
    w.status(g,'IDLE',n)
    assert g.readback()==media
    w.quiet(g)


def send(g,r,n,replay=False,drop=False):
    packet=w.request(g,n)
    w.offer(r,n+int(replay),packet,replay)
    ack=k.reply(r,n+int(replay),packet,replay)
    if drop:
        assert g.readback()==expected(16,16,n)
        w.status(g,'WAITING',n)
        return
    g.uart.sendall(ack)
    w.status(g,'ACKNOWLEDGED',n+1)
    assert g.readback()==expected(16,16,n+1)
    w.quiet(g)


def finish(g,r):
    g.key('t')
    w.status(g,'COMPLETE',17)
    w.quiet(g)
    w.quiet(r)
    disks=g.readback()+r.readback()
    assert disks==expected(16,16,17)+k.pair(17)
    return disks


def no_switch(g):
    before=g.readback()
    g.key('f2')
    sleep(.05)
    assert before==g.readback()
    local(g)


def ordinary():
    with sender() as g:
        t.ordinary(g,EMPTY,0)
        no_switch(g)
        for q in range(2,17,2):
            enter(g,q)
            no_switch(g)
            verify(g,q)
            if q<16:
                no_switch(g)
        open_link(g,0)
        with k.boot(k.pair(0)) as r:
            k.idle(r,0)
            for i in range(17):
                send(g,r,i)
                print('receipt',i+1)
            return finish(g,r)


def restart():
    with sender() as g:
        t.ordinary(g,EMPTY,0)
        for q in range(2,9,2):
            enter(g,q)
            if q!=8:
                verify(g,q)
        partial=g.readback()
    with sender(partial) as g:
        t.ordinary(g,partial,8)
        no_switch(g)
        g.key('o')
        l.pending(g,8,partial)
        verify(g,8)
        for q in range(10,17,2):
            enter(g,q)
            verify(g,q)
        open_link(g,0)
        with k.boot(k.pair(0)) as r:
            k.idle(r,0)
            for i in range(8):
                send(g,r,i)
            send(g,r,8,drop=True)
            left,right=g.readback(),r.readback()
            print('reply 9 dropped')
    with sender(left) as g,k.boot(right) as r:
        t.ordinary(g,left,16)
        k.idle(r,9)
        g.key('t')
        local(g)
        open_link(g,8)
        send(g,r,8,replay=True)
        assert r.readback()==right
        for i in range(9,17):
            send(g,r,i)
        return finish(g,r)


def routes():
    first=ordinary()
    print('uninterrupted',*(sha256(d).hexdigest() for d in first))
    last=restart()
    assert last==first
    print('restarted',*(sha256(d).hexdigest() for d in last))
    print('boots sender/recipient',boots,k.BOOTS,'image',sha256(IMAGE).hexdigest())


def refused():
    # Inject an otherwise valid receipt before the sender has ever run.
    orphan=(t.put(EMPTY[0],32,w.record(0,w.NOTICES[0])),EMPTY[1])
    for media,old in [(orphan,False),(EMPTY,True),
                      ((w.marker('SEND')+EMPTY[0][512:],EMPTY[1]),False)]:
        with sender(media,legacy=old) as g:
            w.stopped(g,media)
    print('orphan, wrong serial, wrong marker refused')
    with sender() as g:
        t.ordinary(g,EMPTY,0)
        g.uart.sendall(b'F2T')
        g.type('ty')
        no_switch(g)
        t.ordinary(g,EMPTY,0)
        g.key('f10')
        w.stopped(g,EMPTY)
    print('wire not a command; F10 stopped')


def empty_run():
    # A second all-verified stream with the same schedules, not a fixed
    # set of notices. No worker may open a failure in this run.
    raw='3'*32
    assert l.f.reference(raw,t.CASES)[1]=='0'*32
    with sender() as g:
        t.ordinary(g,EMPTY,0)
        for q in range(2,17,2):
            for i in (q-2,q-1):
                t.submit(g,i)
                g.wait(lambda r:r[9].startswith('PENDING' if i%2==0 else
                             'FULL' if q==16 else 'COMPLETED') and
                             g.read(0x117a00,1)==bytes([i+1]))
            g.type('o3333s')
            g.wait(lambda r:r[6].startswith('SAVED') and r[21].startswith('V runs'))
            g.key('v')
            g.wait(lambda r:g.read(l.f.BASE+3,1)==b'\1')
            assert g.read(l.f.BASE+192,q*2)==b'0'*(q*2)
            assert g.screen()[15]=='Proposed notices: 0'
            l.f.reset(g,g.readback())
        local(g)
        before=g.readback()
        assert all(d[65*512:]==empty[65*512:] for d,empty in zip(before,EMPTY))
        g.key('f2')
        g.wait(lambda r:r[6].startswith('IDLE') and r[9]=='Matching receipts: 0 of 0')
        g.key('t')
        g.wait(lambda r:r[6].startswith('COMPLETE'))
        w.quiet(g)
        assert g.readback()==before
        print('zero of 32 decisions proposed notices; no request')
    return before


def changes(accepted,blank):
    # Both histories were generated from the keyboard. Replace just the
    # outcome records with the other coherent history after local review.
    original=accepted[:2]
    for linked in (False,True):
        with sender(original) as g:
            t.ordinary(g,original,16)
            if linked:
                open_link(g,17)
            else:
                local(g)
            g.call('stop')
            for path,other in zip((g.medium,g.receipt),blank,strict=True):
                assert path.parent==g.root
                with path.open('r+b') as file:
                    file.seek(33*512)
                    assert file.write(other[33*512:65*512])==32*512
            swapped=g.readback()
            assert swapped!=original
            g.call('cont')
            g.key('t' if linked else 'f2')
            w.stopped(g,swapped)
        print('changed input stopped',linked)
    with sender(swapped) as g:
        t.ordinary(g,swapped,16)
        g.key('f2')
        w.stopped(g,swapped)
    print('incompatible receipt history stopped before transmission')


if __name__=='__main__':
    assert __debug__
    if sys.argv[1:]==['--routes']:
        routes()
    elif sys.argv[1:]==['--controls']:
        refused()
        changes(ordinary(),empty_run())
    else:
        assert not sys.argv[1:]
        refused()
        first=ordinary()
        last=restart()
        assert first==last
        print('four disks equal',*(sha256(d).hexdigest() for d in first))
        changes(first,empty_run())
    assert Path('build/route.img').read_bytes()==IMAGE
    print('complete sender/recipient boots',boots,k.BOOTS,'image',sha256(IMAGE).hexdigest())
