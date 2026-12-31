"""Same disposable files across operating, inspection and recipient boots.
Only QEMU connects to the serial wire. No NIC, rule on recovery or real storage.
"""
from contextlib import contextmanager, redirect_stdout
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
from time import monotonic_ns as now, monotonic, sleep
import sys
import inspect104_test as inspect
from inspect104_test import a, v, p, c, d, FULL
from link103_test import digest,q

assert __debug__

class Shift(a.Lab):
    def __init__(self,root,n=24,u=0,k=0):
        super().__init__(root)
        self.place(u,k)
        self.n=n
        self.vol=[self.root/f'h{i}.raw' for i in (0,1)]
        self.book=self.root/'rule.raw'
        for f,b in zip([*self.vol,self.book],(*v.pair(self.label,FULL,n),v.h.SOURCE),strict=True):
            with f.open('xb') as out:
                out.write(b)
        self.files=(*self.vol,self.book,self.path,self.seen)
        self.original=[f.stat().st_ino for f in self.files]
        assert len(set(self.original))==5
    def snapshot(self):
        assert self.original==[f.stat().st_ino for f in self.files]
        assert self.book.read_bytes()==v.h.SOURCE
        pair=tuple(f.read_bytes() for f in self.vol)
        assert pair==v.pair(self.label,FULL,self.n)
        return [self.n,*map(digest,pair),*self.state()]

class Sender:
    def attach(self,root,args):
        lab=self.lab
        assert args[args.index('-nic')+1]=='none'
        i=args.index('-serial')
        assert args[i+1]=='none'
        assert not lab.wire.exists()
        args[i:i+2]=['-chardev',f'socket,id=wire,path={lab.wire},server=on,wait=off','-serial','chardev:wire']
        args+=['-trace',f'enable=serial_write,file={self.trace}']
        for unit,(name,f,tag) in enumerate(zip(
            ('book','vol0','vol1','mail'),(lab.book,*lab.vol,lab.path),
            (p.e.SERIAL,*v.IDS[:2],a.IDS[0]),strict=True)):
            if not unit and self.recovery:
                continue
            assert f.parent==lab.root and f.is_file() and not f.is_symlink()
            sharing='share-rw=on,' if name=='mail' else ''
            args+=['-drive',f'file={f},format=raw,if=none,id={name},cache=writethrough',
                   '-device',f'ide-hd,drive={name},{sharing}bus=ide.{unit//2},unit={unit%2},serial={tag}']

def counters(g):
    b=g.lab
    z={v['device']:v['stats'] for v in g.call('query-blockstats') if v.get('device')}
    assert 'seen' not in z and ('book' in z)==(not g.recovery)
    count=[]
    for key in ('vol0','vol1','mail'):
        item=z[key]
        count.append(item['wr_operations'])
        assert item['wr_bytes']==512*count[-1] and not item.get('failed_wr_operations')
    assert all(not item['wr_operations'] for key,item in z.items() if key not in ('vol0','vol1','mail'))
    assert count==[*(x-y for x,y in zip(q.count(b.n),q.count(g.first))),g.written]
    if g.recovery:
        inspect.isolated(g)
    return count

def record(g,what,rows):
    g.lab.events.append([g.idx,what,counters(g),g.lab.snapshot(),rows])

@contextmanager
def sender(b,recovery=True,image=None):
    start=now()
    dev=Sender()
    dev.lab,dev.recovery=b,recovery
    i=len(b.boots)
    b.wire=b.root/f'direct{i}.sock'
    dev.trace=b.root/f'tx{i}.txt'
    blob=image or (inspect.IMAGE if recovery else a.IMAGES['shift'])
    data=dict(side='recovery' if recovery else 'shift',image=digest(blob),before=b.snapshot(),keys=[])
    with p.desk.boot(blob,scratch_disk=dev) as g:
        g.side,g.lab,g.idx,g.recovery,g.first='shift',b,i,recovery,b.n
        g.stale,g.written=False,0
        g.vol,g.book,g.file,g.doc=b.vol,b.book,b.book,p.RULE
        end=monotonic()+10
        while g.read(0x7c00,32)!=blob[:32]:
            assert monotonic()<end
            sleep(.02)
        if recovery:
            rows=inspect.display(g,b,b.n,b.used)
            assert not any(p.observe(g))
            record(g,'inspect',rows[4:18])
        else:
            try:
                p.wait(g,1,'Select')
                p.inspect(g)
            except AssertionError:
                print('Clock records',g.read(0x100e00,96).hex(),'writes',counters(g),file=sys.stderr)
                raise
            q.check(g,v.pair(b.label,FULL,b.n))
        assert counters(g)==[0,0,0]
        data['ready']=now()-start
        b.boots.append(data)
        send=g.key
        def key(k):
            data['keys'].append(k)
            send(k)
        g.key=key
        yield g
        data.update(after=b.snapshot(),writes=counters(g))
    data['tx']=a.traffic(dev.trace)
    data['elapsed']=now()-start

def review(g):
    g.key('f8')
    _,r=p.wait(g,2,'START ORIGINAL')
    assert 'Y selects original only.' in r[20] and not any(p.observe(g))
    record(g,'review',r[4:18])

def choose(g,checked=False):
    m=v.Model(v.ADMITTED[:g.lab.n//4])
    if g.recovery:
        assert not checked
        review(g)
        g.key('y')
        c.verify(g,m)
    else:
        with redirect_stdout(StringIO()):
            c.choose(g,m,checked)
    record(g,'checked' if checked else 'original',list(p.observe(g)[:10]))
    return m

def stop(g,why=a.STOP,send=True):
    if send:
        g.key('f10')
    (d if g.recovery else p).halt(g,why)
    record(g,'halt',[g.screen()[5]])

def outbox(s):
    r=v.outbox(s,s.lab)
    record(s,'outbox',[r[7],r[10],r[15]])

def preview(s,kind):
    v.preview(s,s.lab,kind)
    r=s.screen()
    record(s,kind,[r[7],r[10],r[15]])

def press(s,add,msg,cut=False):
    b=s.lab
    s.key('y')
    b.used+=add
    s.written+=add
    b.raw=a.volume(b.label,b.used)
    if cut:
        stop(s,v.CRASH,False)
        return
    r=v.menu(s,b,msg)
    record(s,'commit',[r[7],r[10],r[13]])

def offer(s,r):
    preview(s,'OFFER')
    press(s,2-s.lab.used%2,v.OFFERED)
    a.show(r,'refresh')

def accept(s,r):
    b=s.lab
    k=b.kept-2*(b.used//6)
    a.review(r,('ACCEPT','FINISH','PUBLISH')[k])
    a.press(r,a.ACCEPT,2-b.used%2,2-k)
    rows=v.refresh(s,b)
    record(s,'refresh',[rows[7],rows[10],rows[15]])

def receive(s,r,drop=False,cut=0):
    preview(s,'RECEIPT')
    a.review(r,'REPLY ONLY')
    a.press(r,v.ACCEPTED)
    if not drop:
        press(s,cut or 2-s.lab.used%2,v.APPROVED,bool(cut))
        if not cut:
            a.show(r,'refresh')

def pending(s,mode):
    b=s.lab
    s.key('f7')
    _,r=p.wait(s,11,'PENDING')
    j,k,signal=v.ADMITTED[b.n//4]
    assert r[6].split()==c.label(j,k) and r[8].startswith(p.SIGNALS[signal].upper())
    assert r[10].split()[-1]==str(b.n%4)
    record(s,'pending',[r[6],r[8],r[10]])
    s.key(mode)
    if mode=='y':
        b.n+=4-b.n%4
    c.verify(s,v.Model(v.ADMITTED[:b.n//4]))
    record(s,mode,list(p.observe(s)[:10]))

def incident(i,n):
    with TemporaryDirectory() as tmp:
        b=Shift(tmp,4*i)
        item=v.ADMITTED[i]
        image=Path(f'build/event104_{n}.img').read_bytes()
        with sender(b,image=image) as s:
            choose(s)
            c.enter(s,item)
            if item[1]==10:
                p.wait(s,13,'NEW CYCLE')
                s.key('y')
            b.n+=n
            stop(s,v.h.UNRESOLVED,False)
        with sender(b) as s:
            choose(s)
            if n<4:
                pending(s,'esc')
                pending(s,'y')
            assert b.n==4*(i+1)
            stop(s)
        b.report('incident',event=i+1,phase=n)

def handoff(n):
    with TemporaryDirectory() as tmp:
        u,k=(12,4) if n<3 else (14,4) if n<7 else (16,6)
        b=Shift(tmp,24,u,k)
        cut=Path(f'build/cut103_{n}.img').read_bytes()
        if n<=2 or n>=7:
            with sender(b,False,cut) as s:
                choose(s)
                outbox(s)
                if n<=2:
                    preview(s,'OFFER')
                    press(s,n,v.CRASH,True)
                else:
                    with a.boot(b,'peer') as r:
                        receive(s,r,cut=n-6)
        else:
            with a.boot(b,'peer',blob=cut,connected=False) as r:
                a.review(r,'ACCEPT')
                a.press(r,v.CRASH,max(0,n-4),min(2,n-2),halt=True)
        interrupted=b.snapshot()
        with sender(b) as s:
            choose(s)
            outbox(s)
            with a.boot(b,'peer') as r:
                if n==1:
                    offer(s,r)
                if n<6:
                    accept(s,r)
                if n<8:
                    receive(s,r)
                assert (b.used,b.kept)==(18,6)
                stop(s)
        b.report('handoff',phase=n,cut=interrupted)

def shift():
    with TemporaryDirectory() as tmp:
        b=Shift(tmp,0)
        with sender(b,False) as s:
            m=choose(s,True)
            inputs=v.intake(s,b,m,True)
            b.n=24
            record(s,'intake',list(p.observe(s)[:10]))
            outbox(s)
            with a.boot(b,'peer') as r:
                for j in (1,2,3):
                    offer(s,r)
                    accept(s,r)
                    receive(s,r,drop=j==3)
                assert (b.used,b.kept)==(16,6)
                record(s,'disconnect',[s.screen()[2]])
        # No sender confirmation and no host byte relay. The pending
        # frame dies with the disconnected virtual UART.
        with sender(b) as s:
            review(s)
            s.key('esc')
            rows=inspect.display(s,b,24,16)
            record(s,'withdraw',rows[4:18])
            review(s)
            stop(s)
        with sender(b) as s:
            choose(s)
            outbox(s)
            with a.boot(b,'peer') as r:
                receive(s,r)
                assert a.writes(r)==[0,0] and (b.used,b.kept)==(18,6)
                stop(s)
        with sender(b,False) as s:
            choose(s)
            outbox(s)
            with a.boot(b,'peer') as r:
                offer(s,r)
                accept(s,r)
                receive(s,r)
                assert (b.used,b.kept)==(24,8)
                stop(s)
        b.report('rejoin',inputs=inputs)

def changed(at):
    # Only the legitimate peer writes. Inspection is still showing
    # the preceding sealed offer when the operator tries to advance.
    with TemporaryDirectory() as tmp:
        b=Shift(tmp,24,14,4)
        with sender(b) as s,a.boot(b,'peer') as r:
            if at=='y':
                review(s)
            a.review(r,'ACCEPT')
            a.press(r,a.ACCEPT,2,2)
            s.key(at)
            stop(s,v.CHANGED,False)
            assert counters(s)==[0,0,0]
        with sender(b) as s:
            stop(s)
        b.report('changed',at=at)

def rewind():
    with TemporaryDirectory() as tmp:
        b=Shift(tmp,24,14,4)
        mail,prior=b.raw,b.saved
        for j in range(3):
            if j:
                # Offline rewind of the same inodes, not a live edit.
                b.place(14,6 if j==1 else 4,mail,b.saved if j==1 else prior)
            with sender(b) as s,a.boot(b,'peer') as r:
                choose(s)
                outbox(s)
                accept(s,r)
                receive(s,r)
                assert a.writes(r)==[2,0 if j==1 else 2]
                stop(s)
            if j==0:
                end=b.snapshot()
            else:
                assert end==b.snapshot()
        b.report('rewind')

if __name__=='__main__':
    assert len(sys.argv)==1
    shift()
    for key in ('f8','y'):
        changed(key)
    rewind()
    for n in range(1,9):
        handoff(n)
    for i in range(6):
        for n in range(1,5):
            incident(i,n)
