"""Three concurrent x86 VMs. The host delivers synthetic frames, not grants."""
from collections import Counter
from contextlib import contextmanager, ExitStack
from hashlib import sha256
import json
import os
from pathlib import Path
from random import Random
import select
import socket
import subprocess
import sys
from tempfile import TemporaryDirectory
from time import monotonic, sleep

if not __debug__:
    raise RuntimeError("assertions required")
IMAGE=Path('build/library.img')
OFFER,NEW,RECEIPT,ABSENT,TAKEN,REUSED,CLOSED,STALE,ROUTE,INVALID,OPENED,SHUT,UNCHANGED,EXHAUSTED=range(1,15)


def frame(row):
    data=b'AX39'+bytes(row)
    return data+bytes([sum(data)%256,10])


class Guest:
    def __init__(self,proc,sock,root):
        self.proc,self.sock,self.root=proc,sock,root
        self.reader=sock.makefile('rb')
        assert 'QMP' in json.loads(self.reader.readline())
        self.call('qmp_capabilities')

    def call(self,name,**kw):
        self.sock.sendall(json.dumps(dict(execute=name,arguments=kw)).encode()+b'\n')
        while True:
            obj=json.loads(self.reader.readline())
            if 'event' not in obj:
                assert 'return' in obj,obj
                return obj['return']

    def line(self):
        out=self.proc.stdout
        limit=monotonic()+8
        data=b''
        while not data.endswith(b'\r\n'):
            if not select.select([out],[],[],max(0,limit-monotonic()))[0]:
                raise TimeoutError(data)
            byte=out.read(1)
            assert byte and len(data)<200,data
            data+=byte
        return data[:-2]

    def key(self,name):
        events=[dict(type='key',data=dict(down=down,key=dict(type='qcode',data=name)))
                for down in [True,False]]
        self.call('input-send-event',events=events)

    def send(self,packet):
        assert self.proc.stdin.write(packet)==len(packet)

    def mem(self):
        path=self.root/'state'
        self.call('pmemsave',val=0x100100,size=48,filename=str(path))
        return path.read_bytes()

    def response(self):
        line=self.line()
        assert len(line)==16,line
        data=bytes.fromhex(line.decode())[::-1]
        ram=self.mem()
        assert ram[24:32]==data
        return data,ram[:18]


@contextmanager
def boot(node):
    with TemporaryDirectory() as tmp:
        root=Path(tmp)
        qmp=root/'qmp'
        cmd=[os.getenv('QEMU','qemu-system-x86_64'),'-machine','pc,accel=tcg',
             '-cpu','qemu64','-m','32M','-vga','none','-nic','none',
             '-display','none','-monitor','none','-serial','stdio','-no-reboot',
             '-qmp',f'unix:{qmp},server=on,wait=off','-boot','a',
             '-drive',f'file={IMAGE},if=floppy,format=raw,readonly=on']
        for env,flag in [('SEABIOS','-bios'),('QEMU_DATA','-L')]:
            if env in os.environ:
                cmd.extend([flag,os.environ[env]])
        with subprocess.Popen(cmd,stdout=subprocess.PIPE,stdin=subprocess.PIPE,bufsize=0) as proc:
            try:
                limit=monotonic()+5
                while not qmp.exists():
                    assert proc.poll() is None and monotonic()<limit
                    sleep(.01)
                with socket.socket(socket.AF_UNIX) as sock:
                    sock.settimeout(6)
                    sock.connect(str(qmp))
                    g=Guest(proc,sock,root)
                    try:
                        assert g.line()==b'AXIOM 39 / BIOS'
                        assert g.line()==b'CPU PAE MSR LM NX'
                        assert g.line()==b'E820 OK'
                        assert g.line().startswith(b'LONG64 RAM64 OK E820_COUNT=')
                        assert g.line()==b'LOCAL BRANCH?'
                        g.key(str(node))
                        assert g.line()==b'DESK CLOSED'
                        assert g.mem()==bytes(48)
                        yield g
                    finally:
                        g.reader.close()
            finally:
                if proc.poll() is None:
                    proc.terminate()
                proc.wait(timeout=5)


class Ledger:
    """Independent append-only event history, not a mutable slot array."""
    def __init__(self):
        self.log=[]
        self.starts=0
        self.live=False

    def step(self,node,key,row):
        op,owner,epoch,slot,ticket=row
        history={(s,t):generation for generation,s,t in self.log}
        occupied={s for s,t in history}
        used={t for s,t in history}
        if key=='c':
            code,self.live=SHUT,False
        elif key=='o':
            if self.live:
                code=UNCHANGED
            elif self.starts<255:
                self.starts+=1
                code,self.live=OPENED,True
            else:
                code=EXHAUSTED
        elif owner!=node:
            code=ROUTE
        elif row==(1,node,0,0,0):
            code=OFFER
        elif not (op in (2,3) and slot in range(1,9) and ticket):
            code=INVALID
        elif not self.live:
            code=CLOSED
        elif epoch!=self.starts:
            code=STALE
        elif history.get((slot,ticket))==epoch:
            code=RECEIPT
        elif op==3:
            code=ABSENT
        elif slot in occupied:
            code=TAKEN
        elif ticket in used:
            code=REUSED
        else:
            code=NEW
            self.log.append((epoch,slot,ticket))
            occupied.add(slot)
        assert len(self.log)==len(occupied)==len({t for _,_,t in self.log})
        mask=255-sum(2**(s-1) for s in occupied) if self.live else 0
        return bytes([code,node,self.starts,mask,self.live,op,slot,ticket])

    def memory(self):
        data=bytearray([self.starts,self.live])+bytearray(16)
        for generation,s,t in self.log:
            data[1+s],data[9+s]=t,generation
        return data


class Trial:
    def __init__(self,guests):
        self.guests=guests
        self.books={n:Ledger() for n in guests}
        self.events=bytearray()
        self.results=bytearray()
        self.counts=Counter()

    def do(self,n,event,expected=None,skip=0):
        guest=self.guests[n]
        key=event if isinstance(event,str) else ''
        row=(0,)*5 if key else event
        if key:
            guest.key(key)
        else:
            guest.send(frame(row)[skip:])
        actual,state=guest.response()
        want=self.books[n].step(n,key,row)
        assert actual==want,(len(self.results)//8,n,event,actual,want)
        assert state==self.books[n].memory()
        if expected is not None:
            assert actual[0]==expected,(n,event,actual,expected)
        self.events+=bytes([n,ord(key) if key else 0,*row])
        self.results+=actual
        self.counts[actual[0]]+=1
        return actual

    def partial(self,n,event):
        packet=frame(event)
        guest=self.guests[n]
        guest.send(packet[:8])
        limit=monotonic()+3
        while guest.mem()[32:40]!=packet[:8]:
            assert monotonic()<limit
            sleep(.002)
        self.do(n,'c',SHUT)
        self.do(n,event,CLOSED,skip=8)


def run_city():
    with ExitStack() as stack:
        guests={n:stack.enter_context(boot(n)) for n in range(1,4)}
        trial=Trial(guests)
        do=trial.do
        for n in guests:
            do(n,(1,n,0,0,0),OFFER)
            do(n,(ord('o'),n,0,0,0),INVALID)
            do(n,(2,n,1,1,1),CLOSED)
            do(n,'o',OPENED)
            do(n,'o',UNCHANGED)
        # Independent readers see the same availability. Reverse delivery;
        # drop the first answer from the relay, then replay the winning request.
        a=do(1,(1,1,0,0,0),OFFER)
        b=do(1,(1,1,0,0,0),OFFER)
        assert a==b and a[3]==255
        earlier=(2,1,a[2],1,10)
        later=(2,1,b[2],1,20)
        do(1,later,NEW)
        do(1,earlier,TAKEN)
        do(1,later,RECEIPT)
        do(1,(2,1,b[2],2,20),REUSED)
        do(2,later,ROUTE)
        do(1,(3,1,a[2],1,10),ABSENT)
        do(1,(3,1,b[2],1,20),RECEIPT)
        offer=do(1,(1,1,0,0,0),OFFER)
        queue=[(2,1,offer[2],2,i) for i in [30,31]]
        # Withhold all city traffic to branch 1, not its local keyboard.
        do(1,'c',SHUT)
        for n in (2,3):
            o=do(n,(1,n,0,0,0),OFFER)
            do(n,(2,n,o[2],1,40+n),NEW)
        # Snapshot-only admission would accept slot 2 on the closed desk.
        assert offer[3]&2
        do(1,queue.pop(),CLOSED)
        do(1,(ord('o'),1,0,0,0),INVALID)
        do(1,(3,1,b[2],1,20),CLOSED)
        do(1,'o',OPENED)
        do(1,queue.pop(),STALE)
        do(1,(3,1,b[2],1,20),STALE)
        do(1,(3,1,2,1,20),ABSENT)
        do(1,(2,1,2,1,20),TAKEN)
        do(1,(2,1,2,2,20),REUSED)
        do(1,(2,1,2,2,31),NEW)
        trial.partial(1,(2,1,2,3,32))
        do(1,'o',OPENED)
        do(1,(2,1,3,3,32),NEW)
        for row in [(1,1,3,0,0),(2,1,3,0,8),(2,1,3,9,8),(2,1,3,4,0),
                    (3,1,3,255,1),(0,1,0,0,0),(ord('c'),1,3,0,0)]:
            do(1,row,INVALID)
        do(1,(2,1,4,4,8),STALE)
        # Observe every generation and try to wrap back to a stale grant.
        for generation in range(2,256):
            do(3,'c',SHUT)
            assert do(3,'o',OPENED)[2]==generation
        do(3,(2,3,255,8,255),NEW)
        do(3,'c',SHUT)
        do(3,'o',EXHAUSTED)
        do(3,(2,3,1,3,9),CLOSED)
        rng=Random(3901)
        backlog=[]
        while len(trial.results)<2048*8:
            n=rng.choice([1,2])
            epoch=trial.books[n].starts
            action=rng.randrange(16)
            if action==0:
                do(n,rng.choice(['o','o','c']))
            elif action==1:
                do(n,(1,n,0,0,0))
            elif action<5 and backlog:
                target,row=rng.choice(backlog)
                do(n if action==2 else target,row)
            else:
                row=(rng.choice([2,2,3]),n,rng.choice([epoch,epoch,epoch,epoch-1]),
                     rng.randint(1,8),rng.randint(1,24))
                backlog.append((n,row))
                do(n,row)
        assert set(trial.counts)==set(range(1,15))
        assert all(len(b.log)>=2 for b in trial.books.values())
        assert sum(len(b.log) for b in trial.books.values())==trial.counts[NEW]
        for n,g in guests.items():
            assert g.mem()[:18]==trial.books[n].memory()
        print('new per branch',[len(b.log) for b in trial.books.values()])
        print('codes 1..14',[trial.counts[i] for i in range(1,15)])
        print('events',sha256(trial.events).hexdigest(),'responses',sha256(trial.results).hexdigest())
        return trial.events,trial.results


def controls():
    # A cold guest has no knowledge of the previous booking. Demonstrate
    # why one must not reuse this protocol across days or process restarts.
    row=(2,1,1,1,20)
    with boot(1) as g:
        t=Trial({1:g})
        t.do(1,row,CLOSED)
        t.do(1,'o',OPENED)
        t.do(1,row,NEW)
    for index in (0,9,10):
        with boot(1) as g:
            t=Trial({1:g})
            t.do(1,'o',OPENED)
            packet=bytearray(frame(row))
            packet[index]^=1
            if index==0:
                packet[9]=sum(packet[:9])%256
            g.send(packet)
            assert g.line()==b'HALT DESK'
            assert g.mem()[:18]==t.books[1].memory()
    print('restart limitation reproduced; three malformed frames halted')


if __name__=='__main__':
    assert sys.argv[1:] in ([],['--arm'])
    image=IMAGE.read_bytes()
    assert len(image)==1474560 and not any(image[0x2400:])
    events,results=run_city()
    controls()
    assert IMAGE.read_bytes()==image
    if sys.argv[1:]:
        sys.path.insert(0,str(Path('arm64').resolve()))
        from arm_review import run_image
        assert len(events)==2048*7
        replay=run_image('build/library-arm.elf',[('city',0x42000000,events)],b'39')
        assert replay==results
        print('ARM64 matched all 2048 decisions')
