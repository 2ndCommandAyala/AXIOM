"""Run-labelled QEMU-only desk. Independent model for raw registers, frames and files."""
from hashlib import sha256
from pathlib import Path
from itertools import product
import sys

import handoff_test as h
from handoff_test import k,link,p

assert __debug__
A=b'EXAMPLE1'
B=b'EXAMPLE2'
TX=tuple(x.replace('60','62') for x in h.SERIAL)
RX=tuple(k.serial(x).replace('51','62') for x in k.ROLES)
ACCEPT=Path('build/accept62.img').read_bytes()


def stamp(d,label):
    assert len(label)==8 and d.startswith(b'AXIOM')
    return b'AXIOM62'+d[7:504]+label+d[512:]


def log(d,tag,m,rank):
    assert 0<=rank<=2*len(m.items)
    out=bytearray(d)
    for i in range((rank+1)//2):
        at=(65+2*i)*512
        rec=(tag+m.label+m.items[i]+m.jobs).ljust(512,b'\0')
        assert len(rec)==512
        payload=link.envelope(rec) if 2*i+2<=rank else rec
        out[at:at+len(payload)]=payload
    return bytes(out)


class Model(h.Model):
    def __init__(self,*args,label=A,**kwargs):
        super().__init__(*args,**kwargs)
        self.label=label
        self.disks=tuple(stamp(d,label) for d in self.disks)
        self.items=[b'AX62'+it[4:] for it in self.items]

    def sender(self,n=0,tail=False):
        a,b=self.disks
        return log(a,b'AX62TX01',self,n*2+int(tail)),b

    def receiver(self,n,other=None,tail=False,dirty=False):
        other=n if other is None else other
        return tuple(log(stamp(k.drive(i,0),self.label),tag,self,rank) for i,(tag,rank)
                     in enumerate(((b'AX62RX01',2*n+int(tail)),(b'AX62KP01',2*other+int(dirty)))))

    def wire(self,n,ack=False):
        raw=self.items[n]+self.label+self.jobs
        assert len(raw)==88
        return link.envelope(raw,ack)


def tx(pair,*flags,**kwargs):
    return h.sender(pair,*flags,serial=TX,bound=True,**kwargs)


def rx(pair,cut=0,wall=False):
    return k.boot(pair,k.variant(cut,True) if cut else ACCEPT,wall,ids=RX)


def read(g,want):
    raw=b''
    while len(raw)<len(want):
        nxt=g.uart.recv(len(want)-len(raw))
        assert nxt
        raw+=nxt
    assert raw==want,(raw,want)
    link.quiet(g)
    return raw


def send(g,m,n):
    h.preview(g,m,n)
    label(g,m)
    g.key('y')
    h.screen(g,'WAITING',m,n)
    return read(g,m.wire(n))


def reply(g,m,n,frame,replay=False):
    link.offer(g,n+int(replay),frame,replay)
    label(g,m)
    g.key('y')
    link.status(g,'RECEIPT ONLY' if replay else 'ACCEPTED',n+1)
    assert g.readback()==m.receiver(n+1)
    return read(g,m.wire(n,True))


def complete(obs=h.BATCH,kinds=h.KINDS,wall=False):
    with tx(tuple(stamp(d,A) for d in h.EMPTY),wall=wall) as s:
        m=h.schedule(s,wall,obs,kinds,Model)
        h.enter(s,m)
        with rx(m.receiver(0),wall=wall) as r:
            link.status(r,'IDLE',0)
            for n in range(len(m.items)):
                packet=send(s,m,n)
                ack=reply(r,m,n,packet)
                h.finish(s,m,n,ack)
            h._complete(s,m)
            assert r.readback()==m.receiver(len(m.items))
            print('complete',len(m.items),m.due,*[sha256(d).hexdigest()[:16]
                  for d in s.snapshot()+r.readback()])
            return m


def label(g,m):
    assert g.screen()[15]=='Full simulated schedule travels both ways. Run: '+m.label.hex().upper(),g.screen()
    assert g.read(0x11af80,8)==m.label
    assert g.read(0x11ae00,64)==m.jobs


def runs():
    complete(wall=True)
    complete(('1212',)*4,(3,)*4)
    complete(('0000',)*4,(3,)*4)
    m=Model()
    with tx(m.sender()) as s, rx(m.receiver(0)) as r:
        h.enter(s,m)
        h.preview(s,m,0)
        s.key('esc')
        h.screen(s,'IDLE',m,0)
        link.quiet(s)
        packet=send(s,m,0)
        link.offer(r,0,packet)
        r.key('esc')
        link.status(r,'IDLE',0)
        link.quiet(r)
        assert r.readback()==m.receiver(0)
        ack=reply(r,m,0,packet)
        before=s.snapshot(),r.readback()
        assert before==(m.sender(),m.receiver(1))
    with rx(before[1]) as r, tx(before[0]) as s:
        h.enter(s,m)
        retry=send(s,m,0)
        assert retry==packet and reply(r,m,0,retry,True)==ack
        h.finish(s,m,0,ack)
        assert r.readback()==before[1]
    print('lost response + cold restarts: receipt only; both previews cancellable')


def repair(r,m,have,want,tail=False,cut=0):
    rows=r.wait(lambda z:z[6].startswith('REPAIR ONLY') and r.read(link.STATE+3,1)==b'\1')
    assert rows[9]=='Recipient records: '+str(have)
    assert rows[11]=='Separate acceptance log: '+str(want)
    assert r.readback()==m.receiver(have,want,tail)
    link.quiet(r)
    r.key('c')
    r.wait(lambda z:z[21].startswith('Y copies only'))
    r.key('y')
    if cut:
        link.stopped(r,m.receiver(have+cut//2,want,cut%2))
    else:
        r.wait(lambda z:z[6].startswith('RESTORED') and 'HLT=1' in
               r.call('human-monitor-command',**{'command-line':'info registers'}))
        assert r.readback()==m.receiver(want)
        link.quiet(r)
    return r.readback()


def cuts():
    m=Model()
    for cut,shape in enumerate(((0,0,False,True),(0,1),(0,1,True),(1,)),1):
        with rx(m.receiver(0),cut) as r:
            link.offer(r,0,m.wire(0))
            r.key('y')
            link.stopped(r,m.receiver(*shape))
            media=r.readback()
        if cut in (2,3):
            with rx(media) as r:
                media=repair(r,m,0,1,cut==3)
        with rx(media) as r:
            assert reply(r,m,0,m.wire(0),cut>1)==m.wire(0,True)
        print('recipient interruption',cut,'recovered')
    with rx(m.receiver(0,5),3) as r:
        after=repair(r,m,0,5,cut=3)
    with rx(after) as r:
        repair(r,m,1,5,True)
    print('interrupted manual repair resumed')
    for stage in ('PAY','SEAL'):
        with rx(m.receiver(0)) as r:
            with tx(m.sender(),'TEST_LINK_'+stage) as s:
                h.enter(s,m)
                ack=reply(r,m,0,send(s,m,0))
                s.uart.sendall(ack)
                h._halt(s,m.sender(int(stage=='SEAL'),stage=='PAY'))
                after=s.snapshot()
            with tx(after) as s:
                h.enter(s,m,int(stage=='SEAL'),stage=='PAY')
                if stage=='PAY':
                    retry=reply(r,m,0,send(s,m,0),True)
                    assert retry==ack
                    h.finish(s,m,0,retry)
                assert s.snapshot()==m.sender(1) and r.readback()==m.receiver(1)
        print('sender interruption',stage,'recovered')



def different():
    # The final deadline differs even though all five OPENs are unchanged.
    m=Model(due=(1012,1012,1012,1013))
    assert m.items==Model().items and m.jobs!=Model().jobs
    return m


def refuse():
    m=Model()
    b=Model(label=B)
    alt=different()
    z=Model(label=bytes(8))
    def no_accept(pair,packet,why):
        with rx(pair) as r:
            r.key('r')
            link.status(r,'WAITING',0 if pair==m.receiver(0) or pair==m.receiver(0,0,False,True) else 1)
            r.uart.sendall(packet)
            link.stopped(r,pair)
        print('refused request',why)

    no_accept(m.receiver(0),b.wire(0),'new pair, different label')
    no_accept(m.receiver(1),b.wire(0),'different label on replay')
    no_accept(m.receiver(1),alt.wire(0),'different deadline on replay')
    no_accept(m.receiver(1),alt.wire(1),'different deadline, next item')
    no_accept(m.receiver(0,0,False,True),alt.wire(0),'different deadline, pending first item')
    high=Model(due=(1012+(1<<31),1012,1012,1012))
    valid=bytearray(m.wire(0)[:88])
    valid[31]^=128
    assert link.envelope(valid)==high.wire(0)
    with rx(m.receiver(0)) as r:
        link.offer(r,0,high.wire(0))
        r.key('esc')
        link.status(r,'IDLE',0)
        assert r.readback()==m.receiver(0)
        reply(r,m,0,m.wire(0))
    no_accept(m.receiver(1),high.wire(0),'valid high-bit deadline after pinning')
    for i in (0,4,6,7,8,9,10,11,12,13,14,15,16,24,25,31,32,36,40,52,87):
        body=bytearray(m.wire(0)[:88])
        body[i]^=255 if i==31 else 128
        no_accept(m.receiver(0),link.envelope(body),'paired damage '+str(i))
    no_accept(m.receiver(0),m.wire(0)[:-1]+b'\0','complement')
    for test in [z.receiver(0),m.receiver(0)[:1]+b.receiver(0)[1:],
                 m.receiver(1)[:1]+alt.receiver(1)[1:],h.Model().receiver(0)]:
        with rx(test) as r:
            link.stopped(r,test)
        print('refused recipient media')
    for src in (b,alt):
        with tx(m.sender()) as s:
            h.enter(s,m)
            send(s,m,0)
            s.uart.sendall(src.wire(0,True))
            h._halt(s,m.sender())
        print('refused cross-batch reply')
    for test in [z.sender(),m.sender()[:1]+b.sender()[1:],h.Model().sender()]:
        with tx(test,refuse=True) as s:
            link.quiet(s)
        print('refused sender media')
    for src in (b,alt):
        a,c=m.sender()
        old=src.sender(1)[0]
        a=a[:65*512]+old[65*512:]
        with tx((a,c)) as s:
            s.key('f2')
            h._halt(s,(a,c))
        print('refused transplanted receipt')


def limits():
    m=Model()
    with tx(m.sender()) as s:
        h.enter(s,m)
        packet=send(s,m,0)
        ack=m.wire(0,True)
        h.finish(s,m,0,ack)
        print('no recipient: matching synthetic reply saved')
    with rx(m.receiver(0)) as r:
        assert reply(r,m,0,packet)==ack
    with rx(m.receiver(0)) as r:
        assert reply(r,m,0,packet)==ack
        print('both recipient disks rolled back + reused label: accepted again')
    # With no prior binding, label reuse alone cannot identify the right
    # schedule. A local operator can approve a different valid descriptor.
    other=different()
    with rx(m.receiver(0)) as r:
        assert reply(r,other,0,other.wire(0))==other.wire(0,True)
        print('valid alternative with same label on blank media: accepted')



def compare():
    from ctypes import CDLL,c_uint32,c_char_p
    import reconcile_test as oracle
    f=CDLL(str(Path('build/check62.so').resolve())).reconcile
    f.argtypes=[c_char_p]*4
    f.restype=c_uint32
    def checked(disks,want):
        assert all(len(d)>=oracle.SIZE for d in disks)
        actual=f(*disks)
        assert actual==want,(hex(actual),hex(want))
    m=Model()
    alt=different()
    b=Model(label=B)
    same=Model()
    full=Model(('1212',)*4,(3,)*4)
    quiet=Model(('0000',)*4,(3,)*4)
    # The original ambiguity is reproducible with the old parser.
    old=h.Model()
    later=h.Model(due=alt.due)
    ok=oracle.verdict(5,10,10,10)
    oracle.checked(later.sender(5)+old.receiver(5),ok)
    assert old.items==later.items and old.jobs!=later.jobs
    print('Seed 61: old recipient + changed deadline still MATCH')
    for model in (m,full):
        size=len(model.items)
        n=2*size+1
        txs=[model.sender(j//2,j%2)[0][:oracle.SIZE] for j in range(n)]
        rows=[tuple(d[:oracle.SIZE] for d in model.receiver(j//2,None,j%2,j%2))
              for j in range(n)]
        pb=model.disks[1][:oracle.SIZE]
        for i,j,l in product(range(n),repeat=3):
            checked((txs[i],pb,rows[j][0],rows[l][1]),oracle.verdict(size,i,j,l))
        print('prefix triples',size,n**3)
    all4=m.sender(5)+m.receiver(5)
    for d in range(4):
        for i in range(8):
            checked(oracle.alter(all4,d,504+i),0)
    for d in (0,2,3):
        for i in range(8,96):
            off=65*512+i
            checked(oracle.alter(all4,d,off,off+512),0)
    print('32 changed marker bytes and 264 resealed alterations rejected')
    image=Path('build/check62.img').read_bytes()
    for disks,want in [
        (all4,ok),
        (m.sender()+m.receiver(1),oracle.verdict(5,0,2,2)),
        (m.sender(1)+m.receiver(0),oracle.verdict(5,2,0,0)),
        (alt.sender(5)+m.receiver(5),0),
        (b.sender(5)+m.receiver(5),0),
        (m.sender(5)+alt.receiver(5),0),
        (m.sender(5)+b.receiver(5),0),
        (m.sender(5)+m.receiver(5)[:1]+alt.receiver(5)[1:],0),
        (m.sender(2)+same.receiver(2),oracle.verdict(5,4,4,4)),
        (full.sender(16)+full.receiver(16),oracle.verdict(16,32,32,32)),
        (quiet.sender()+quiet.receiver(0),8),
        (old.sender(5)+old.receiver(5),0)]:
        oracle.audit(disks,want,ids=TX+RX,bound=(image,checked,62))
    print(oracle.RUNS,'read-only audit boots')


def suite(groups):
    for name in groups:
        before=h.N,k.BOOTS
        {fn.__name__:fn for fn in (runs,cuts,refuse,limits,compare)}[name]()
        print(name,'passed',h.N-before[0],'sender',k.BOOTS-before[1],'recipient boots')


if __name__=='__main__':
    suite(sys.argv[1:] or ('runs','cuts','refuse','limits','compare'))
