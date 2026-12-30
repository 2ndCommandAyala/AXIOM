"""Two offline QEMU guests, three private drives and one disposable shared mailbox."""
from contextlib import contextmanager
from pathlib import Path
from hashlib import sha256
from tempfile import TemporaryDirectory
from time import monotonic,sleep,monotonic_ns as now
from struct import unpack
import json,socket,select,subprocess,sys,secrets
import direct75_test as d
from direct75_test import c,q,h,p,Model
sys.path.insert(0,str(Path('workflows/triage').resolve()))
from shift76_reference import TRACE,ACTIONS,NOTICES,classify

assert __debug__
IMAGES={k:Path('build/'+k+'76.img').read_bytes() for k in ('shift','peer','rescue')}
PINS={k:sha256(b).hexdigest() for k,b in IMAGES.items()}
assert not any(IMAGES['peer'][0x2400:0x4800]+IMAGES['rescue'][0x2400:0x4800])
BOOTS=[0,0,0]
IDS=tuple('AXIOM76-'+name+'-0000001' for name in ('BASE','KEEP','MAIL','SAFE'))
REFUSE='Mailbox refused. Preserve all drives.'
CRASH='Handoff unresolved. Reconcile first.'
CHANGED='Review changed. Reconcile first.'
SERIAL='No matching reply. No receipt written.'
ACCEPTED='Reply emitted. Not a sender receipt.'
APPROVED='Receipt committed against acceptance.'
OFFERED='Offer committed. No receipt yet.'
EVENTS=[(e[0].lower(),int(e[1:3]),'VFCD'.index(e[3])) for e in TRACE]
ADMITTED=[e for e,v in zip(EVENTS,ACTIONS) if v not in ('replay','refuse')]
FULL=Model(ADMITTED)


def emit(kind,**data):
    print(json.dumps(dict(kind=kind,**data),sort_keys=True),flush=True)


def mark(label,role):
    assert len(label)==8
    return (IDS[role]+' DISPOSABLE QEMU ONLY 76').encode().ljust(504,b'\0')+label


def pair(label,m,limit=None):
    out=[]
    for j,tag in enumerate([b'AX76EVNT',b'AX76KEEP']):
        b=mark(label,j)
        for start in range(0,len(m.log),1024):
            part=tag+m.log[start+8:start+480]+label+bytes(23)+b'\x76'
            assert len(part)==512
            b+=part+h.flip(part)
        if limit is not None:
            b=b[:512*(1+q.count(limit)[j])]
        out.append(b.ljust(1<<20,b'\0'))
    return tuple(out)


def tuple76(row):
    j,k,action=row
    return bytes([int(j=='B'),k,p.ACTIONS.index(action)])


def ack(label,rank):
    return b'AX76'+label+bytes([rank])+tuple76(NOTICES[rank-1])


def mailbox(label,used,notices=NOTICES):
    b=mark(label,2)
    for pos in range(used):
        tag=(b'AX76SEND',b'AX76TAKE',b'AX76RCPT')[pos%6//2]
        rank=pos//6+1
        block=tag+label+bytes([rank])+bytes(x+1 for v in notices[:rank] for x in tuple76(v))
        sector=block.ljust(511,b'\0')+b'\x76'
        b+=h.flip(sector) if pos%2 else sector
    return b.ljust(1<<20,b'\0')


class Shift:
    def __init__(self,root,label=None):
        self.label=label or secrets.token_hex(4).upper().encode()
        self.path=Path(root)/'mail.raw'
        self.put(0)
    def put(self,used,body=None):
        self.used=used
        self.raw=body if body is not None else mailbox(self.label,used)
        self.path.write_bytes(self.raw)
    def check(self):
        assert self.path.read_bytes()==self.raw
    def changed(self,g,n):
        self.used+=n
        self.raw=mailbox(self.label,self.used)
        g.written+=n
        self.check()
        count(g)


def count(g):
    stats={i['device']:i['stats'] for i in g.call('query-blockstats') if i.get('device')}
    z=stats['mail']
    assert (z['wr_operations'],z['wr_bytes'])==(g.written,512*g.written)
    return g.written


class DiskSet(q.Drives):
    def attach(self,root,args):
        if self.side=='shift':
            super().attach(root,args)
        assert args[args.index('-nic')+1]=='none'
        self.uart=root/'wire.sock'
        i=args.index('-serial')
        assert args[i+1]=='none'
        args[i:i+2]=['-chardev',f'socket,id=wire,path={self.uart},server=on,wait=off','-serial','chardev:wire']
        j=int(self.side=='shift')
        path=self.shift.path
        assert path.is_file() and not path.is_symlink()
        args+=['-drive',f'file={path},format=raw,id=mail,cache=writethrough,if=none',
               '-device',f'ide-hd,drive=mail,share-rw=on,bus=ide.{j},unit={j},serial={IDS[2]}']


@contextmanager
def boot(lab,side='shift',m=None,disks=None,image=None,invalid=False):
    dev=DiskSet()
    dev.shift,dev.side,dev.ids,dev.clock=lab,side,IDS[:2],False
    dev.bodies=disks or pair(lab.label,m or Model())
    blob=image or IMAGES[side]
    start=now()
    with p.desk.boot(blob,scratch_disk=dev) as g,socket.socket(socket.AF_UNIX,socket.SOCK_STREAM) as wire:
        until=monotonic()+10
        while not dev.uart.exists():
            assert monotonic()<until
            sleep(.01)
        wire.settimeout(4)
        wire.connect(str(dev.uart))
        g.wire,g.written,g.side,g.stale=wire,0,side,False
        while g.read(0x7c00,32)!=blob[:32]:
            assert monotonic()<until
            sleep(.02)
        if side=='shift':
            g.vol,g.book,g.file,g.doc=dev.vol,dev.p,dev.p,p.RULE
            p.wait(g,1,'Select')
            p.inspect(g)
            q.check(g,dev.bodies)
        elif not invalid:
            menu(g,lab)
            d.isolated(g)
        if not invalid:
            assert int.from_bytes(g.read(0x4098,8),'little')&~0x60==0x13001
        g.ready_ns=now()-start
        count(g)
        lab.check()
        yield g
        count(g)
        lab.check()
        if side=='shift':
            q.check(g,g.bodies,g.writes)
    BOOTS[int(side=='peer')]+=1


def menu(g,lab,reason=None):
    _,r=p.wait(g,14,'OUTBOX' if g.side=='shift' else 'RECIPIENT')
    n=lab.used
    assert r[5].split()==['Shift:',lab.label.decode()],r
    assert r[7].split()==['Offers:',str((n+4)//6),'Accepted:',str((n+2)//6),'Receipts:',str(n//6)],r
    if reason:
        assert r[13]==reason,r
    return r


def refresh(g,lab):
    g.key('spc')
    target=['Offers:',str((lab.used+4)//6),'Accepted:',str((lab.used+2)//6),'Receipts:',str(lab.used//6)]
    g.wait(lambda r:r[7].split()==target and r[13]=='Nothing armed.')
    return menu(g,lab)


def preview(g,lab,kind):
    g.key('t' if kind=='OFFER' else 'r')
    _,r=p.wait(g,15,kind)
    rank=lab.used//6+1
    j,k,act=NOTICES[rank-1]
    assert r[10].split()==c.label(j.lower(),k)+[act.upper(),'Notice:',str(rank)],r
    assert 'Y confirms' in r[15]
    lab.check()
    count(g)


def outbox(g,lab):
    g.key('f2')
    return menu(g,lab)


def intake(g,lab,m,active):
    metrics=[]
    for item,decision in zip(EVENTS,ACTIONS):
        start=now()
        c.enter(g,item,active)
        if item[1]==10 and item[1]>=m.state[2*(item[0]=='b')]:
            c.review(g,m,item)
            g.key('y')
        _,r=p.wait(g,6,'CHECKED' if active else 'ORIGINAL')
        duration=now()-start
        actual='refuse' if r[4].startswith('Conflict.') else r[12].split()[1].lower()
        assert actual==decision,(item,decision,r)
        delta=0 if decision in ('replay','refuse') else 2
        if delta:
            m.add(item)
            c.verify(g,m,active)
        else:
            assert p.observe(g)[2:8]==m.state[:6] and 'No write or notice.' in r[4]
        q.check(g,pair(lab.label,m),tuple(w+delta for w in g.writes))
        lab.check()
        assert count(g)==0
        metrics.append([actual,delta*2,duration])
    assert m.state==FULL.state
    return metrics


def quiet(g):
    assert not select.select([g.wire],[],[],.03)[0]


def offer(s,lab):
    preview(s,lab,'OFFER')
    tick=now()
    s.key('y')
    n=2-lab.used%2
    lab.used+=n
    menu(s,lab,OFFERED)
    lab.used-=n
    lab.changed(s,n)
    quiet(s)
    return now()-tick


def reply(r,lab,replay=False):
    preview(r,lab,'REPLY ONLY' if replay else 'ACCEPT')
    tick=now()
    r.key('y')
    frame=b''
    while len(frame)<16:
        part=r.wire.recv(16-len(frame))
        assert part
        frame+=part
    assert frame==ack(lab.label,lab.used//6+1)
    n=0 if replay else 2-lab.used%2
    lab.changed(r,n)
    menu(r,lab,ACCEPTED)
    quiet(r)
    return frame,now()-tick


def receive(s,lab,wire):
    preview(s,lab,'RECEIPT')
    tick=now()
    s.wire.sendall(wire)
    s.key('y')
    n=2-lab.used%2
    lab.used+=n
    menu(s,lab,APPROVED)
    lab.used-=n
    lab.changed(s,n)
    return now()-tick


def trial(active,loss):
    with TemporaryDirectory() as tmp:
        lab=Shift(tmp)
        m=Model()
        timings=[]
        records=[]
        for part in range(1+int(loss)):
            with boot(lab,m=m,disks=None if not part else disks) as s:
                c.choose(s,m,active and not part)
                if not part:
                    inputs=intake(s,lab,m,active)
                disks=tuple(f.read_bytes() for f in s.vol)
                outbox(s,lab)
                with boot(lab,'peer') as r:
                    timings.append([s.ready_ns,r.ready_ns])
                    quiet(s);quiet(r)
                    for i in range(3 if part else 1,5):
                        replay=bool(part and i==3)
                        if replay:
                            assert lab.used==16 and 'Acceptance exists' in menu(s,lab)[15]
                            assert 'Already accepted' in menu(r,lab)[15]
                            send_ns=0
                        else:
                            send_ns=offer(s,lab)
                            refresh(r,lab)
                        frame,peer_ns=reply(r,lab,replay)
                        refresh(s,lab)
                        drop=loss and not part and i==3
                        receipt_ns=0 if drop else receive(s,lab,frame)
                        records.append([i,frame.hex(),send_ns,peer_ns,receipt_ns,lab.used,count(s),count(r)])
                        assert not any(p.observe(r))
                        q.check(s,disks,s.writes)
                        if drop:
                            assert lab.used==16 and 'Acceptance exists' in menu(s,lab)[15]
                            break
                        refresh(r,lab)
                    quiet(s);quiet(r)
                    if part or not loss:
                        assert 'No outstanding' in menu(s,lab)[15]
                        assert lab.used==24
        assert records[-1][-1]+(records[2][-1] if loss else 0)==8
        emit('trial',label=lab.label.decode(),checked=active,loss=loss,boots=timings,inputs=inputs,
             records=records,disks=[sha256(b).hexdigest() for b in (*disks,lab.raw)])


def build_fault(side,flag):
    with TemporaryDirectory() as tmp:
        path=Path(tmp)
        lines=Path('Makefile').read_text().splitlines()
        def args(prefix):
            return next(z.split('=',1)[1].strip().split() for z in lines if z.startswith(prefix+' ='))
        flags=args('RECEIPT_CFLAGS')+args('WS63_CFLAGS')[1:]+args('SHIFT76_FLAGS')
        if side=='peer':
            flags+=['-DPEER76']
        subprocess.run(['cc',*flags,'-D'+flag,'-c','x64/note66.c','-o',path/'x.o'],check=True)
        subprocess.run(['ld','-T','x64/shift76.ld','-o',path/'x.elf',path/'x.o'],check=True)
        subprocess.run(['objcopy','-O','binary','-j','.text',path/'x.elf',path/'x.bin'],check=True)
        b=(path/'x.bin').read_bytes()
        assert len(b)<=16384 and b!=Path('build/'+side+'76.bin').read_bytes()
        img=IMAGES[side]
        b=b.ljust(16384,b'\0')
        return img[:0x4800]+b[:8192]+img[0x6800:0x6c00]+b[8192:]+img[0x8c00:]


def controls_cut(n):
    side='peer' if n in (3,4) else 'shift'
    image=build_fault(side,'TEST76_CUT='+str(n))
    for i in range(4):
        with TemporaryDirectory() as tmp:
            lab=Shift(tmp)
            start=i*6
            lab.put(start+2*((n-1)//2))
            with boot(lab,side,m=FULL,image=image) as g:
                if side=='shift':
                    c.choose(g,FULL)
                    outbox(g,lab)
                preview(g,lab,('OFFER','ACCEPT','RECEIPT')[(n-1)//2])
                if n>=5:
                    g.wire.sendall(ack(lab.label,i+1))
                g.key('y')
                if side=='peer':
                    d.halt(g,CRASH)
                    d.isolated(g)
                else:
                    p.halt(g,CRASH)
                lab.changed(g,1+(n%2==0))
                assert lab.used==start+n
                quiet(g)
                cut_digest=sha256(lab.raw).hexdigest()
            with boot(lab,m=FULL) as s:
                c.choose(s,FULL)
                outbox(s,lab)
                with boot(lab,'peer') as r:
                    quiet(r);quiet(s)
                    if n==1:
                        offer(s,lab)
                        refresh(r,lab)
                    if n!=6:
                        wire,_=reply(r,lab,n>=4)
                        refresh(s,lab)
                        receive(s,lab,wire)
                    assert lab.used==start+6 and lab.raw==mailbox(lab.label,start+6)
                    assert count(s)+count(r)==6-n
                    assert count(r)==max(0,4-max(2,n))
                    emit('cut',label=lab.label.decode(),rank=i+1,phase=n,cut=cut_digest,
                         remaining=[count(s),count(r)],final=sha256(lab.raw).hexdigest())


def events_cut(n):
    image=build_fault('shift','TEST72_CUT='+str(n))
    for i,item in enumerate(ADMITTED):
        with TemporaryDirectory() as tmp:
            lab=Shift(tmp)
            m=Model(ADMITTED[:i])
            expected=Model(ADMITTED[:i+1])
            with boot(lab,m=m,image=image) as s:
                c.choose(s,m)
                c.enter(s,item)
                if item[1]==10:
                    c.review(s,m,item)
                    s.key('y')
                p.halt(s,h.UNRESOLVED)
                q.check(s,pair(lab.label,expected,4*i+n),q.count(n))
                actual=tuple(f.read_bytes() for f in s.vol)
                assert count(s)==0
            with boot(lab,disks=actual) as s:
                c.choose(s,expected if n==4 else m)
                if n<4:
                    s.key('f2')
                    c.review(s,m,item,n)
                    s.key('y')
                    c.verify(s,expected)
                q.check(s,pair(lab.label,expected),tuple(2-x for x in q.count(n)))
                outbox(s,lab)
                quiet(s)
                assert count(s)==0
                emit('incident',label=lab.label.decode(),event=i+1,phase=n,remaining=list(s.writes),
                     disks=[sha256(v.read_bytes()).hexdigest() for v in s.vol])


def refusals():
    for side,used,kind in [('shift',0,'OFFER'),('peer',2,'ACCEPT'),
                           ('shift',4,'RECEIPT'),('peer',4,'REPLY ONLY')]:
        with TemporaryDirectory() as tmp:
            lab=Shift(tmp)
            lab.put(used)
            for event in ('reboot','cancel','substitute'):
                with boot(lab,side,m=FULL) as g:
                    if side=='shift':
                        c.choose(g,FULL)
                        outbox(g,lab)
                    g.key('y')
                    preview(g,lab,kind)
                    if event=='cancel':
                        for key in ('esc','n'):
                            g.key(key)
                            menu(g,lab,'Cancelled. Nothing armed.')
                            preview(g,lab,kind)
                        g.key('f10')
                        (d if side=='peer' else p).halt(g,'Session ended.')
                    if event=='substitute':
                        lab.put(2 if not used else 0)
                        g.key('y')
                        (d if side=='peer' else p).halt(g,CHANGED)
                    quiet(g)
                    assert count(g)==0
            emit('withdraw',label=lab.label.decode(),side=side,stage=kind,writes=0)
    with TemporaryDirectory() as tmp:
        lab=Shift(tmp)
        with boot(lab,m=FULL) as s:
            c.choose(s,FULL,True)
            outbox(s,lab)
            s.key('esc')
            c.verify(s,FULL,True)
            outbox(s,lab)
            preview(s,lab,'OFFER')
            s.key('f4')
            assert 'Rolled back.' in c.verify(s,FULL)[4]
            quiet(s)
            assert not count(s)
        emit('rollback',label=lab.label.decode(),writes=0)
    with TemporaryDirectory() as tmp:
        lab=Shift(tmp)
        lab.put(16)
        with boot(lab,m=FULL) as s:
            c.choose(s,FULL)
            outbox(s,lab)
            correct=ack(lab.label,3)
            bad=[correct[:i]+bytes([x])+correct[i+1:] for i,x in
                 [(0,0),(5,0),(12,2),(13,1),(14,0),(15,3)]]
            for frame in [*bad,correct[:15],b'']:
                assert frame!=correct
                preview(s,lab,'RECEIPT')
                s.wire.sendall(frame)
                s.key('y')
                menu(s,lab,SERIAL)
                assert not count(s)
                lab.check()
            # A full valid reply cannot stand in for acceptance on disk.
            lab.put(14)
            refresh(s,lab)
            s.key('r')
            s.wire.sendall(correct)
            s.key('y')
            s.key('esc')
            c.verify(s,FULL)
            assert not count(s)
        emit('reply-refusal',label=lab.label.decode(),bad=8,without_acceptance=1,writes=0)


def reject(lab,media,reason=REFUSE):
    with boot(lab,disks=media) as s:
        s.key('f8')
        p.halt(s,reason)
        assert not count(s)
        quiet(s)


def media_checks():
    with TemporaryDirectory() as tmp:
        lab=Shift(tmp)
        other=bytes([lab.label[0]^1])+lab.label[1:]
        other=(b'Z' if lab.label[0]!=90 else b'Y')+other[1:]
        disks=pair(lab.label,FULL)
        lab.put(0)
        reject(lab,(disks[0],pair(other,FULL)[1]),q.REFUSE)
        lab.put(6,mailbox(other,6))
        reject(lab,disks)
        for variant in ((('B',0,'escalate'),*NOTICES[1:]),(NOTICES[1],NOTICES[0],*NOTICES[2:]),
                        (*NOTICES[:2],('A',0,'escalate'),NOTICES[3])):
            lab.put(16,mailbox(lab.label,16,variant))
            reject(lab,disks)
        for i in (0,1,2,3,4,5,6):
            b=bytearray(mailbox(lab.label,6))
            if i in (3,4):
                b[i*512:(i+1)*512]=bytes(512)
            else:
                b[i*512+24]^=1
            lab.put(6,bytes(b))
            reject(lab,disks)
            with boot(lab,'peer',invalid=True) as r:
                d.halt(r,REFUSE)
                d.isolated(r)
                quiet(r)
                assert not count(r)
        emit('media',label=lab.label.decode(),sender=12,recipient=7,writes=0)


def archive(label,m):
    sec=b'AX76SAFE'+pair(label,m)[0][512*(2*m.state[4]-1)+8:512*(2*m.state[4])]
    assert len(sec)==512
    return (mark(label,3)+sec+h.flip(sec)).ljust(1<<20,b'\0')


def recovery(lab,m,backup,source):
    dev=q.Drives()
    volumes=pair(lab.label,m if backup else Model())
    dev.bodies,dev.ids,dev.clock,dev.body,dev.serial=volumes,IDS[:2],False,source,IDS[3]
    with p.desk.boot(IMAGES['rescue'],scratch_disk=dev) as g:
        g.book,g.vol=dev.p,dev.vol
        p.wait(g,1,'RECOVERY')
        assert int.from_bytes(g.read(0x4098,8),'little')&~0x60==0x13001
        d.isolated(g)
        d.a.check(g,source,volumes)
        d.a.review(g,backup,m)
        d.isolated(g)
        g.key('y')
        d.halt(g,d.a.SAVED if backup else d.a.RESTORED)
        d.isolated(g)
        d.a.check(g,archive(lab.label,m),pair(lab.label,m),(2,0,0) if backup else (0,*q.count(4*m.state[4])))
        result=g.book.read_bytes() if backup else tuple(f.read_bytes() for f in g.vol)
    lab.check()
    BOOTS[2]+=1
    return result


def restore():
    with TemporaryDirectory() as tmp:
        lab=Shift(tmp)
        lab.put(16)
        for m in (Model(ADMITTED[:3]),FULL):
            saved=recovery(lab,m,True,mark(lab.label,3).ljust(1<<20,b'\0'))
            media=recovery(lab,m,False,saved)
            if m is not FULL:
                reject(lab,media)
            else:
                with boot(lab,disks=media) as s,boot(lab,'peer') as r:
                    c.choose(s,m)
                    outbox(s,lab)
                    wire,_=reply(r,lab,True)
                    receive(s,lab,wire)
                    assert not count(r) and count(s)==2 and lab.used==18
            emit('restore',label=lab.label.decode(),events=m.state[4],refused=m is not FULL,
                 archive=sha256(saved).hexdigest(),disks=[sha256(v).hexdigest() for v in media],
                 sectors=lab.used)
        # All copies coherent but old: repeat rank three after deliberate rollback.
        lab.put(12)
        with boot(lab,disks=media) as s,boot(lab,'peer') as r:
            c.choose(s,FULL)
            outbox(s,lab)
            offer(s,lab)
            refresh(r,lab)
            wire,_=reply(r,lab)
            assert count(r)==2 and lab.used==16
            emit('counterexample',label=lab.label.decode(),repeated=wire.hex(),acceptance_writes=2)


if __name__=='__main__':
    for k in sys.argv[1:] or ['trials','withdraw','media','restore',
                             'm1','m2','m3','m4','m5','m6','e1','e2','e3','e4']:
        BOOTS[:]=[0]*3
        if k=='trials':
            for active,loss in ((True,False),(False,False),(True,True),(False,True)):
                trial(active,loss)
        elif k in ('withdraw','media','restore'):
            {'withdraw':refusals,'media':media_checks,'restore':restore}[k]()
        else:
            assert len(k)==2 and k[0] in 'me' and 1<=int(k[1])<=(6 if k[0]=='m' else 4)
            (controls_cut if k[0]=='m' else events_cut)(int(k[1]))
        emit('boots',group=k,boots=BOOTS,images=PINS)
