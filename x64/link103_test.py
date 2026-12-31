"""Two offline PCs, a disposable shared box and a direct virtual UART.
The test never connects to either UART. Decode QEMU's register trace only
after exit, excluding divisor-latch writes. All workloads are synthetic.
"""
from contextlib import contextmanager, redirect_stdout
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
from time import monotonic_ns as now, monotonic, sleep
from hashlib import sha256
import re, secrets, sys
import shift76_test as v
from shift76_test import p, c, d, q, FULL, NOTICES

assert __debug__
IDS = ('AXIOM03-MAIL-0000001','AXIOM03-SEEN-0000001')
IMAGES = {k:Path('build/'+k+'103.img').read_bytes() for k in ('shift','peer')}
def digest(x):
    return sha256(x).hexdigest()

PINS = {k:digest(x) for k,x in IMAGES.items()}
assert PINS == dict(shift='cfa4c3a585f0350fb7eb2c59278e3986af5f037a5dc6930f09ea5a0044bc79b9',
                    peer='cb2fde2bc85bad511cc96245cd1ca2ae7ce52ec83e0b7122a2964468e0636d1e')
assert v.PINS['shift']=='c52f7bd2ec3acdae73cfe8141d51cb9d4ab45dff5990561f816225a2f0f464f1'
assert v.PINS['peer']=='232e6edaa6e1828b30e8506ffe1e397a3ccf53d100f6e76b200b4883f86f55fe'
assert not any(IMAGES['peer'][0x2400:0x4800])
ACCEPT = 'Accepted locally. Reply on request.'
EARLY = 'No current request. No reply.'
CANCEL = 'Cancelled. Nothing armed.'
STOP = 'Session ended.'

def volume(label,n,private=False,notices=NOTICES):
    b=(IDS[private]+' DISPOSABLE QEMU ONLY 76').encode().ljust(504,b'\0')+label
    for pos in range(n):
        rank=pos//(2 if private else 6)+1
        role=b'SEEN' if private else (b'SEND',b'TAKE',b'RCPT')[pos%6//2]
        prefix=bytes(x+1 for row in notices[:rank] for x in v.tuple76(row))
        part=(b'A103'+role+label+bytes([rank])+prefix).ljust(511,b'\0')+bytes([103])
        b+=v.h.flip(part) if pos%2 else part
    return b.ljust(1<<20,b'\0')

class Lab:
    def __init__(self,root):
        self.label=secrets.token_hex(4).upper().encode()
        self.root=Path(root)
        self.path,self.seen=(self.root/n for n in ('box.raw','seen.raw'))
        self.events,self.boots=[],[]
        self.place(0,0)
    def place(self,u,k,mail=None,seen=None):
        self.used,self.kept=u,k
        self.raw=volume(self.label,u) if mail is None else mail
        self.saved=volume(self.label,k,True) if seen is None else seen
        self.path.write_bytes(self.raw)
        self.seen.write_bytes(self.saved)
        self.inodes=[x.stat().st_ino for x in (self.path,self.seen)]
        assert len(set(self.inodes))==2
    def check(self):
        assert [x.stat().st_ino for x in (self.path,self.seen)]==self.inodes
        assert self.path.read_bytes()==self.raw and self.seen.read_bytes()==self.saved
    def state(self):
        self.check()
        return [self.used,self.kept,digest(self.raw),digest(self.saved)]
    def report(self,name,**extra):
        v.emit(name,label=self.label.decode(),boots=self.boots,events=self.events,**extra)

class Direct(v.DiskSet):
    def attach(self,root,args):
        super().attach(root,args)
        lab=self.shift
        assert args[args.index('-nic')+1]=='none'
        assert args[-1].endswith(v.IDS[2])
        args[-1]=args[-1][:-20]+IDS[0]
        server=self.side=='shift' or not self.connected
        path=lab.wire if self.connected else root/'open.sock'
        assert not path.exists() if server else path.is_socket()
        args[args.index('-chardev')+1]=f'socket,id=wire,path={path},server='+('on,wait=off' if server else 'off')
        if self.side=='peer' and not self.missing:
            args+=['-drive',f'file={lab.seen},format=raw,id=seen,cache=writethrough,if=none',
                   '-device',f'ide-hd,drive=seen,bus=ide.1,unit=0,serial={IDS[1]}']
        assert sum('share-rw=on' in a for a in args)==1
        args+=['-trace',f'enable=serial_write,file={self.trace}']

def traffic(trace):
    control=0
    payload=[]
    for line in trace.read_text().splitlines():
        m=re.fullmatch(r'serial_write \[0x([0-9a-f]+)\] <- 0x([0-9a-f]+)',line)
        assert m,line
        port,value=(int(s,16) for s in m.groups())
        if port==3:
            control=value
        if port==0 and not control&128:
            payload.append(value)
    return bytes(payload).hex()

def writes(g):
    z={e['device']:e['stats'] for e in g.call('query-blockstats') if e.get('device')}
    assert ('seen' in z)==(g.side=='peer' and not g.missing)
    for name in ('book','vol0','vol1'):
        assert (name in z)==(g.side=='shift')
    a=[]
    for name in ('mail','seen'):
        t=z.get(name,{})
        count=t.get('wr_operations',0)
        assert t.get('wr_bytes',0)==512*count
        assert not t.get('failed_wr_operations',0)
        a.append(count)
    assert a==[g.written,g.local],a
    return a

def stamp(g,op,start,screen):
    b=g.lab
    if screen[2].startswith('STOPPED'):
        info=[screen[5]]
    else:
        n=b.used
        assert screen[5].split()==['Shift:',b.label.decode()]
        assert screen[7].split()==['Offers:',str((n+4)//6),'Accepted:',str((n+2)//6),'Receipts:',str(n//6)]
        if g.side=='peer':
            assert screen[8].split()[0:3]==['Private','seals:',str(b.kept//2)]
            assert ('Intent only' in screen[8])==bool(b.kept%2)
        info=[screen[i] for i in (2,7,8,10,13,15)]
    b.events.append([g.idx,op,now()-start,b.state(),writes(g),info])

@contextmanager
def boot(lab,side,m=FULL,*,blob=None,connected=True,missing=False,invalid=False,media=None):
    dev=Direct()
    dev.shift,dev.side,dev.ids,dev.clock=lab,side,v.IDS[:2],False
    dev.bodies=media or v.pair(lab.label,m)
    dev.connected,dev.missing=connected,missing
    idx=len(lab.boots)
    if side=='shift':
        lab.wire=lab.root/f'direct{idx}.sock'
    dev.trace=lab.root/f'tx{idx}.txt'
    blob=blob or IMAGES[side]
    tick=now()
    with p.desk.boot(blob,scratch_disk=dev) as g:
        g.written,g.local,g.side,g.stale,g.missing=0,0,side,False,missing
        g.lab,g.idx=lab,idx
        until=monotonic()+10
        while g.read(0x7c00,32)!=blob[:32]:
            assert monotonic()<until
            sleep(.02)
        if side=='shift':
            g.vol,g.book,g.file,g.doc=dev.vol,dev.p,dev.p,p.RULE
            try:
                p.wait(g,1,'Select')
                p.inspect(g)
            except AssertionError:
                print('Startup stop; clock records:',g.read(0x100e00,96).hex(),file=sys.stderr)
                print('Initial block writes:',writes(g),file=sys.stderr)
                raise
            q.check(g,dev.bodies)
        elif not invalid:
            v.menu(g,lab)
            d.isolated(g)
        else:
            d.halt(g,v.REFUSE)
        if not invalid:
            assert int.from_bytes(g.read(0x4098,8),'little')&~96==0x13001
        keys=[]
        send=g.key
        def key(k):
            keys.append(k)
            send(k)
        g.key=key
        record=dict(side=side,image=digest(blob),ready=now()-tick,keys=keys,
                    initial=lab.state(),connected=connected,missing=missing)
        lab.boots.append(record)
        writes(g)
        yield g
        record.update(final=lab.state(),writes=writes(g))
        if side=='shift':
            q.check(g,g.bodies,g.writes)
            record.update(history=[digest(b) for b in g.bodies],journal=list(g.writes))
        else:
            d.isolated(g)
    record['tx']=traffic(dev.trace)

def show(g,op):
    t=now()
    rows=(v.outbox if op=='outbox' else v.refresh)(g,g.lab)
    stamp(g,op,t,rows)

def review(g,what):
    t=now()
    v.preview(g,g.lab,what)
    stamp(g,what,t,g.screen())

def press(g,msg,mail=0,seen=0,key='y',halt=False):
    t=now()
    b=g.lab
    g.key(key)
    if mail:
        b.used+=mail
        g.written+=mail
        b.raw=volume(b.label,b.used)
    if seen:
        b.kept+=seen
        g.local+=seen
        b.saved=volume(b.label,b.kept,True)
    if halt:
        (p if g.side=='shift' else d).halt(g,msg)
        r=g.screen()
    else:
        r=v.menu(g,b,msg)
    stamp(g,key,t,r)

def offer(s,r):
    review(s,'OFFER')
    press(s,v.OFFERED,2-s.lab.used%2)
    show(r,'refresh')

def accept(s,r):
    b=s.lab
    k=b.kept-2*(b.used//6)
    review(r,('ACCEPT','FINISH','PUBLISH')[k])
    press(r,ACCEPT,2-b.used%2,2-k)
    show(s,'refresh')

def request(s,r):
    review(s,'RECEIPT')
    review(r,'REPLY ONLY')
    press(r,v.ACCEPTED)

def close(s,r):
    press(s,v.APPROVED,2-s.lab.used%2)
    show(r,'refresh')

def trial(checked,loss):
    with TemporaryDirectory() as tmp:
        lab=Lab(tmp)
        model=v.Model()
        before=None
        for i in range(1+int(loss)):
            with boot(lab,'shift',model,media=before) as s:
                with redirect_stdout(StringIO()) as table:
                    c.choose(s,model,checked and not i)
                if not i:
                    inputs=v.intake(s,lab,model,checked)
                before=tuple(f.read_bytes() for f in s.vol)
                assert before==v.pair(lab.label,FULL)
                show(s,'outbox')
                with boot(lab,'peer') as r:
                    for j in range(3 if i else 1,5):
                        if i and j==3:
                            assert lab.used==16 and lab.kept==6
                            assert 'Already accepted' in v.menu(r,lab)[15]
                        else:
                            offer(s,r)
                            accept(s,r)
                        request(s,r)
                        if j==3 and loss and not i:
                            # Terminate both emulators before the sender consumes
                            # reply three; no frame survives into the new socket.
                            assert lab.used==16 and lab.kept==6
                            break
                        close(s,r)
                        assert not any(p.observe(r))
        assert (lab.used,lab.kept)==(24,8)
        lab.report('shift',checked=checked,loss=loss,inputs=inputs)


@contextmanager
def both(b,cut=0,linked=True):
    image=Path(f'build/cut103_{cut}.img').read_bytes() if cut else None
    peer=3<=cut<=6
    with boot(b,'shift',blob=None if peer else image,connected=linked) as s:
        c.choose(s,FULL)
        show(s,'outbox')
        with boot(b,'peer',blob=image if peer else None,connected=linked) as r:
            stamp(r,'start',now(),v.menu(r,b))
            yield s,r

def interrupt(n,rank):
    with TemporaryDirectory() as tmp:
        b=Lab(tmp)
        u,k=6*(rank-1),2*(rank-1)
        b.place(u,k)
        with both(b,n) as (s,r):
            if n<=2:
                review(s,'OFFER')
                press(s,v.CRASH,n,halt=True)
            else:
                offer(s,r)
                if n<=6:
                    review(r,'ACCEPT')
                    press(r,v.CRASH,max(0,n-4),min(2,n-2),halt=True)
                else:
                    accept(s,r)
                    request(s,r)
                    press(s,v.CRASH,n-6,halt=True)
        cut=b.state()
        with both(b) as (s,r):
            if n<2:
                offer(s,r)
            if n<6:
                accept(s,r)
            if n<8:
                request(s,r)
                close(s,r)
            assert (b.used,b.kept)==(u+6,k+2)
        b.report('cut',rank=rank,phase=n,cut=cut)

def controls(target):
    with TemporaryDirectory() as tmp:
        b=Lab(tmp)
        with both(b) as (s,r):
            if target=='OFFER':
                g=s
            else:
                offer(s,r)
                if target=='ACCEPT':
                    g=r
                else:
                    accept(s,r)
                    g=s if target=='RECEIPT' else r
            review(g,target)
            press(g,CANCEL,key='esc')
            review(g,target)
            press(g,STOP,key='f10',halt=True)
        b.report('control',target=target)

def line(case):
    with TemporaryDirectory() as tmp:
        b=Lab(tmp)
        with both(b,linked=case!='absent') as (s,r):
            offer(s,r)
            accept(s,r)
            if case=='early':
                review(r,'REPLY ONLY')
                press(r,EARLY)
                request(s,r)
                close(s,r)
            elif case=='absent':
                review(s,'RECEIPT')
                review(r,'REPLY ONLY')
                press(r,EARLY)
                press(s,v.SERIAL)
            elif case=='stale':
                request(s,r)
                press(s,CANCEL,key='esc')
                review(s,'RECEIPT')
                press(s,v.SERIAL)
            else:
                assert case=='restart'
        if case!='early':
            assert (b.used,b.kept)==(4,2)
            with both(b) as (s,r):
                request(s,r)
                close(s,r)
        assert (b.used,b.kept)==(6,2)
        b.report('wire',case=case)

def rewind():
    with TemporaryDirectory() as tmp:
        b=Lab(tmp)
        with both(b) as (s,r):
            offer(s,r)
            box,private=b.raw,b.saved
            accept(s,r)
            request(s,r)
            close(s,r)
        final=b.state()
        # Offline restore. The same valid offer with retained progress
        # may publish, but can never grant a second private acceptance.
        b.place(2,2,box,b.saved)
        with both(b) as (s,r):
            review(r,'PUBLISH')
            press(r,CANCEL,key='esc')
            accept(s,r)
            request(s,r)
            close(s,r)
            assert writes(r)==[2,0] and b.state()==final
        # Restore every record of acceptance. This is a required negative.
        b.place(2,0,box,private)
        with both(b) as (s,r):
            accept(s,r)
            request(s,r)
            close(s,r)
            assert writes(r)==[2,2] and b.state()==final
        b.report('rewind')

def refusal(name):
    with TemporaryDirectory() as tmp:
        b=Lab(tmp)
        L=b.label
        different=(('B',1,'open'),)+NOTICES[1:]
        old=v.mailbox(L,4)
        box=volume(L,4)
        other=volume(L,2,True,different)
        u,k,mail,seen={
            'lost':(4,2,None,None), 'unmarked':(4,2,None,bytes(1<<20)),
            'empty':(4,0,None,None), 'behind':(10,2,None,None),
            'ahead':(2,4,None,None), 'conflict':(2,2,None,other),
            'rewound':(0,2,None,None), 'label':(4,2,None,volume(b'Z'+L[1:],2,True)),
            'old':(4,2,old,None), 'format':(4,2,box[:512]+old[512:],None),
            'sender-old':(4,2,old,None),
            'sender-conflict':(4,2,volume(L,4,False,different),None),
        }[name]
        b.place(u,k,mail,seen)
        sender=name.startswith('sender')
        with boot(b,'shift' if sender else 'peer',connected=False,missing=name=='lost',invalid=True) as g:
            t=now()
            if sender:
                g.key('f8')
                p.halt(g,v.REFUSE)
            stamp(g,'refused',t,g.screen())
            assert writes(g)==[0,0]
        b.report('refusal',case=name)

if __name__=='__main__':
    assert len(sys.argv)==1
    for checked,loss in ((True,False),(False,False),(True,True),(False,True)):
        trial(checked,loss)
    for name in ('absent','early','stale','restart'):
        line(name)
    for target in ('OFFER','ACCEPT','REPLY ONLY','RECEIPT'):
        controls(target)
    rewind()
    for name in ('lost','unmarked','empty','behind','ahead','conflict','rewound','label',
                 'old','format','sender-old','sender-conflict'):
        refusal(name)
    for rank in range(1,5):
        for n in range(1,9):
            interrupt(n,rank)
