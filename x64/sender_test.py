"""Crash and resume a real queue owner. Never attach an existing device."""
from collections import Counter
from contextlib import closing, contextmanager
from hashlib import sha256
from pathlib import Path
import select
import signal
import sqlite3
import subprocess
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve()
TRIAGE = HERE.parents[1]/'workflows/triage'
sys.path.insert(0,str(TRIAGE))
import sender

# Only the instrumented child uses this entry. Production restarts use
# sender.py directly and get no prior state other than their queue path.
if __name__=='__main__':
    def checkpoint(phase):
        if phase==sys.argv[2]:
            print('AT '+phase,flush=True)
            sys.stdin.buffer.read(1)
            raise RuntimeError('an instrumented stop must end by SIGKILL')
    raise SystemExit(sender.main(sys.argv[1],checkpoint))

from pause_test import Operator, BLANK, SERIAL, state
from stream_test import request,record,pair,PROOF_HASHES,schedule,collect,ACTIONS,score

IMAGE = '5994eb063ea0968a41fbdc25e51afbfaf91c55f191733f1218f14e627461fd59'
DISKS = {3499638060:'e492155f275880e337c028b33e8514f82c2d95769933c9964f73ed9441860b08',
         4174687340:'6412aaf79c4a52df671d260a3cbfdca6b4e5e7d0cfc8b8d72513d7fb81d36367'}


def line(p):
    assert select.select([p.stdout],[],[],8)[0], 'sender timeout'
    s = p.stdout.readline(1500)
    assert s.endswith(b'\n'), (s,p.poll())
    return s[:-1]


def finish(p,expected):
    assert line(p)==expected
    assert p.wait(timeout=5)==(2 if expected==b'HOLD' else 0)
    assert p.stdout.read()==p.stderr.read()==b''


def kill(p):
    assert p.poll() is None
    p.kill()
    assert p.wait(timeout=5)==-signal.SIGKILL
    assert not p.stderr.read()


@contextmanager
def child(path,stop=''):
    args = [HERE,path,stop] if stop else [TRIAGE/'sender.py',path]
    with subprocess.Popen([sys.executable,'-I','-u',*args],bufsize=0,
                          stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                          stderr=subprocess.PIPE) as p:
        try:
            yield p
        finally:
            if p.poll() is None:
                p.kill()
                p.wait(timeout=5)


def read_tx(p):
    s = line(p)
    assert s.startswith(b'TX '),s
    return bytes.fromhex(s[3:].decode('ascii'))


def respond(p,raw):
    assert p.stdin.write(raw+b'\n')==len(raw)+1


def flatten(rows):
    return b''.join(map(bytes,rows))


def audit(path,key,rows,codes,ends,done):
    # A distinct connection, no sender snapshot or assumed in-memory cursor.
    with closing(sqlite3.connect(path.resolve().as_uri()+'?mode=rw',uri=True)) as db:
        assert db.execute('PRAGMA integrity_check').fetchall()==[('ok',)]
        assert db.execute('SELECT * FROM control').fetchall()==[(1,key,len(rows),done)]
        batches = db.execute('SELECT base,data,actions FROM batch ORDER BY base').fetchall()
    result = bytearray()
    for (pos,data,actions),start,end in zip(batches,[0]+ends[:-1],ends,strict=True):
        assert pos==start and data==flatten(rows[start:end])
        if start<done:
            assert actions==codes[start:end]
            result.extend(actions)
        else:
            assert actions is None
    assert bytes(result)==codes[:done]
    return bytes(result)


class SharedDisk(Operator):
    def attach(self,root,cmd):
        # Only the parent's exclusive, marked file. Reopen that exact file
        # across QEMU processes; no reconstructed snapshots between boots.
        assert self.path.is_file() and not self.path.is_symlink()
        assert self.path.read_bytes()==self.media and self.serial==SERIAL
        assert self.media[:512]==BLANK[:512] and len(self.media)==len(BLANK)
        self.keyboard = root/'keyboard'
        cmd.extend(['-drive', f'file={self.path},format=raw,if=none,id=stream,cache=writethrough',
                    '-device', f'ide-hd,drive=stream,bus=ide.0,unit=0,serial={SERIAL}',
                    '-qmp',f'unix:{self.keyboard},server=on,wait=off'])
        self.prompt = self.confirmed = False

    def verify(self,lines,field,mem):
        super().verify(lines,field,mem)
        if self.reply is not None:
            self.wire = lines[-2].encode('ascii')
            assert self.wire==self.kind.encode()+b' '+self.reply


class Trial:
    def __init__(self,folder,session,key,rows,codes,ends):
        self.db = folder/'sender.sqlite'
        self.media = folder/'guest.raw'
        with self.media.open('xb') as f:
            f.write(BLANK)
        self.inode = self.media.stat().st_ino
        self.session,self.key,self.rows,self.codes,self.ends = session,key,rows,codes,ends
        self.stats = Counter()
        self.generation = self.committed = 0
        sender.initialize(self.db,key)
        start = 0
        for end in ends:
            assert sender.enqueue(self.db,key,start,flatten(rows[start:end]))
            start=end
        self.check(0)

    def check(self,done):
        assert self.media.stat().st_ino==self.inode
        return audit(self.db,self.key,self.rows,self.codes,self.ends,done)

    def expected_request(self,start,end):
        return request(self.key,start,self.rows[start:end])

    def boot(self,name,op,frame=None,start=0,end=0):
        old = self.media.read_bytes()
        expected = old
        cut = op=='CUT3'
        kind = None
        count = 0
        if op in ('RUN','CUT3'):
            assert frame==self.expected_request(start,end)
            if start==self.committed:
                kind = 'ACTIONS'
                count = end
                raw = record(self.key,self.generation+1,self.rows[:end],self.codes[:end])
                expected = pair(old,self.generation+1,None,raw=raw)
            else:
                assert end<=self.committed and not cut
                kind = 'RECEIPT'
                count = self.committed
        elif op in ('r','p'):
            expected = state(old,op=='r')
        else:
            assert op=='paused'
        d = SharedDisk(old,frame,kind,self.generation,count,SERIAL,cut)
        d.path,d.witness,d.control = self.media,True,'CUT3' if cut else None
        d.command = op if op in ('r','p') else 'c'
        d.confirm = 'y' if op=='r' else ''
        d.expect_confirmation = op=='r'
        d.halt = 'RESUMED' if op=='r' else 'PAUSED'
        d.early,d.offline,d.write_sector = b'',False,6 if op in ('r','p') else 0
        self.session(name,disk=d,inject=d.control)
        assert d.after==expected
        if kind=='ACTIONS':
            self.generation += 1
            self.committed = end
        self.stats[op if cut or not kind else kind] += 1
        if kind and not cut:
            assert d.reply==self.codes[start:end] and d.full==self.codes[:count]
            return d.wire

    def attempt(self,start,end,mode='clean'):
        hook = mode if mode in ('before-send','after-reply','mid-transaction','after-commit') else ''
        tag = f'{self.key}-{start}-{mode}'
        with child(self.db,hook) as p:
            if mode=='before-send':
                assert line(p)==b'AT before-send'
                with child(self.db) as another:
                    finish(another,b'HOLD')
                kill(p)
            else:
                data = read_tx(p)
                assert data==request(self.key,start,self.rows[start:end])
                if mode=='paused':
                    self.boot(tag,'paused')
                    respond(p,b'NO WORK')
                    finish(p,b'HOLD')
                    self.check(start)
                    return
                reply = self.boot(tag,'CUT3' if mode=='cut3' else 'RUN',data,start,end)
                if mode in ('withheld','cut3'):
                    kill(p)
                else:
                    if mode=='wrong':
                        reply = reply[:-1]+bytes([reply[-1]^1])
                    respond(p,reply)
                    if mode!='after-reply':
                        assert read_tx(p)==data
                        again = self.boot(tag+'-confirm','RUN',data,start,end)
                        respond(p,again)
                    if hook:
                        assert line(p)==b'AT '+hook.encode()
                        if mode=='mid-transaction':
                            assert Path(str(self.db)+'-journal').stat().st_size>0
                        kill(p)
                    elif mode=='wrong':
                        finish(p,b'HOLD')
                        self.check(start)
                        return
                    else:
                        finish(p,f'COMMIT {start} {end-start}'.encode())
        if mode!='clean':
            self.stats['killed'] += 1
        self.check(end if mode in ('after-commit','clean') else start)


def controls(session):
    with TemporaryDirectory() as t:
        root=Path(t)
        path=root/'queue.db'
        with child(path) as p:
            finish(p,b'HOLD')
        assert not path.exists()
        sender.initialize(path,35)
        row = bytes([0,1,1])
        assert sender.enqueue(path,35,0,row)
        assert not sender.enqueue(path,35,0,row)
        for key,base,body in [(34,0,row),(35,0,row*2),(35,0,bytes([0,1,2])),
                              (35,2,row),(35,1,bytes([8,1,1])),(35,1,b''),
                              (35,1,bytes([0,3,1])),(35,1,bytes([0,1,3])),(35,1,row*200)]:
            try:
                sender.enqueue(path,key,base,body)
            except ValueError:
                pass
            else:
                raise AssertionError('invalid enqueue')
        for bad in [(b'ACTIONS ',),(b'ACTIONS 13',),(b'DELIVER 3',),(b'ACTIONS 9',),
                    (b'RECEIPT 3',b'ACTIONS 3'),(b'ACTIONS 3',b'RECEIPT 0')]:
            with child(path) as p:
                for reply in bad:
                    assert read_tx(p)==request(35,0,[row])
                    respond(p,reply)
                finish(p,b'HOLD')
            audit(path,35,[row],b'3',[1],0)
        with closing(sqlite3.connect(path)) as db:
            db.execute("UPDATE batch SET data=X'000102'")
            db.commit()
        with child(path) as p:
            finish(p,b'HOLD')
    with TemporaryDirectory() as t:
        a=Trial(Path(t),session,35,[(0,1,1),(0,2,3)],b'35',[2])
        a.boot('operator-enable','r')
        a.attempt(0,2,'cut3')
        a.attempt(0,2)
        assert a.stats==dict(r=1,CUT3=1,killed=1,RECEIPT=2)
        with child(a.db) as p:
            finish(p,b'IDLE')
        print('post-seal cut and sender death recovered from two read-only receipts',flush=True)


def run(session,original,only_checks):
    assert sha256(original).hexdigest()==IMAGE
    controls(session)
    if only_checks:
        return
    for key,seed in enumerate(DISKS,1):
        cases = schedule(seed)
        rows = collect(cases)
        expected = bytes(49 if c.replay else 50 if c.action=='gap' else
                         {None:48,'open':51,'escalate':52,'recover':53}[c.expected] for c in cases)
        assert sha256(expected+b'1'*200).hexdigest()==PROOF_HASHES[seed]
        ends = [17,49,88,100,131,167,200]
        modes = ['before-send','withheld','after-reply','mid-transaction','after-commit','wrong','clean']
        with TemporaryDirectory() as t:
            a=Trial(Path(t),session,key,rows,expected,ends)
            a.boot(f'{key}-enable','r')
            start = 0
            for end,mode in zip(ends,modes,strict=True):
                if start==88:
                    a.boot(f'{key}-pause','p')
                    for _ in range(2):
                        a.attempt(start,end,'paused')
                    a.boot(f'{key}-resume','r')
                a.attempt(start,end,mode)
                if mode not in ('after-commit','clean'):
                    a.attempt(start,end)
                assert not sender.enqueue(a.db,key,start,flatten(rows[start:end]))
                start=end
            with child(a.db) as p:
                finish(p,b'IDLE')
            actual = a.check(200)
            report = score(cases,[ACTIONS.get(i) for i in actual],0)
            assert report['matched']==80 and sum(report.values())==80
            assert sha256(a.media.read_bytes()).hexdigest()==DISKS[seed]
            assert a.stats==dict(ACTIONS=7,RECEIPT=13,killed=5,r=2,p=1,paused=2),a.stats
            print(seed,'200 decisions, 80 notices; final disk',DISKS[seed],dict(a.stats),flush=True)
