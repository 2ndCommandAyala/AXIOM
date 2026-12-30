"""Recovery against an independent record; labels are external to the sender."""
from collections import Counter
from contextlib import contextmanager
from hashlib import sha256
from pathlib import Path
import random
import subprocess
import sys
from tempfile import TemporaryDirectory

HERE=Path(__file__).resolve()
sys.path.insert(0,str(HERE.parents[1]/'workflows/triage'))
import progress
import restore
import sender

if __name__=='__main__':
    def checkpoint(phase):
        if phase==sys.argv[3]:
            print('AT '+phase,flush=True)
            sys.stdin.buffer.read(1)
            raise RuntimeError('expected SIGKILL')
    raise SystemExit(progress.run(sys.argv[1],sys.argv[2],checkpoint))

from restore_test import ENDS, snapshot, Recovered
from sender_test import (Trial, SharedDisk, SERIAL, DISKS, PROOF_HASHES, schedule,
                         collect, score, ACTIONS, finish, read_tx, respond, kill,
                         line, request, flatten, BLANK)
from vault_test import change


@contextmanager
def process(trial,stop=''):
    args=[HERE,trial.db,trial.supervisor,stop] if stop else [
        progress.__file__,trial.db,trial.supervisor]
    with subprocess.Popen([sys.executable,'-I','-u',*args],bufsize=0,stdin=subprocess.PIPE,
                          stdout=subprocess.PIPE,stderr=subprocess.PIPE) as p:
        try:
            yield p
        finally:
            if p.poll() is None:
                p.kill()
                p.wait(timeout=5)


def query(msg):
    raw=b'AX37'+msg[4:-2]
    return raw+bytes((sum(raw)%256,10))


class Supervised(Trial):
    def expected_request(self,start,end):
        msg=super().expected_request(start,end)
        return query(msg) if self.read_only else msg

    def dispatch(self,start,end,*,stop='',known=False,paused=False,wrong=False):
        prev=(self.supervisor/'confirmed').read_bytes()
        with process(self,stop) as p:
            for attempt in range(2):
                self.read_only=known or attempt==1
                msg=read_tx(p)
                assert msg==self.expected_request(start,end)
                name=f'{self.key}-{start}-{stop or "send"}-{attempt}'
                if paused:
                    assert attempt==0
                    self.boot(name,'paused')
                    respond(p,b'PAUSED')
                    finish(p,b'HOLD')
                    self.check(start)
                    assert (self.supervisor/'confirmed').read_bytes()==prev
                    return
                before=self.media.read_bytes()
                reply=self.boot(name,'RUN',msg,start,end)
                if self.read_only:
                    assert reply.startswith(b'RECEIPT ') and self.media.read_bytes()==before
                if wrong and attempt==1:
                    reply=reply[:-1]+bytes([reply[-1]^1])
                respond(p,reply)
            if stop:
                assert line(p)==b'AT '+stop.encode()
                with process(self) as contender:
                    finish(contender,b'HOLD')
                kill(p)
            else:
                finish(p,b'HOLD' if wrong else f'COMMIT {start} {end-start}'.encode())
        self.check(start if stop or wrong else end)
        after=(self.supervisor/'confirmed').read_bytes()
        if known or wrong or stop=='progress-staged':
            assert prev==after
        else:
            assert prev!=after
        assert progress.read(self.supervisor/'confirmed')[5]==(
            start if wrong or stop=='progress-staged' else end)


class Candidate(Supervised,Recovered):
    def __init__(self,folder,session,review,rows,codes,supervisor):
        Recovered.__init__(self,folder,session,review,rows,codes)
        self.supervisor=supervisor


def reject(db,disk,authority,target):
    paths=[db,disk]+[p for p in (authority/'confirmed',) if p.exists()]
    before=[p.read_bytes() for p in paths]
    try:
        progress.stage(db,disk,target,authority)
    except (ValueError,OSError):
        pass
    else:
        raise AssertionError('unexpected recovery')
    assert not target.exists() and before==[p.read_bytes() for p in paths]


def controls(root,session):
    t=Supervised(root,session,37,[(0,1,1),(0,2,3),(1,1,2),(1,2,3)],b'3535',[1,2,3,4])
    t.supervisor=root/'independent'
    record=t.supervisor/'confirmed'
    target=root/'denied'
    with process(t) as p:
        finish(p,b'HOLD')
    assert not t.supervisor.exists()
    progress.provision(t.supervisor,t.db)
    initial=record.read_bytes()
    try:
        progress.provision(t.supervisor,t.db)
    except FileExistsError:
        pass
    else:
        raise AssertionError('record replaced')
    t.boot('enable','r')
    t.dispatch(0,1,stop='progress-staged')
    assert record.read_bytes()==initial and list(t.supervisor.glob('.pending-*'))
    reject(t.db,t.media,t.supervisor,target)
    t.dispatch(0,1)
    older=t.media.read_bytes()
    t.dispatch(1,2,stop='progress-committed')
    assert progress.qualify(t.db.read_bytes(),t.media.read_bytes(),progress.read(record)).receipt_required
    # Present a genuinely older device at the exact next append position.
    # A normal AX31 would append; a confirmed-only AX37 must refuse instead.
    old=root/'old.raw'
    old.write_bytes(older)
    with process(t) as p:
        msg=read_tx(p)
        assert msg==query(request(37,1,t.rows[1:2]))
        d=SharedDisk(older,msg,'stop',1,1,SERIAL,False)
        d.path,d.witness,d.control=old,True,None
        d.command,d.confirm='c',''
        d.expect_confirmation=d.offline=False
        d.early,d.write_sector=b'',0
        session('no-append-on-old-guest',disk=d)
        assert d.after==older and not d.reply
        respond(p,b'HOLD')
        finish(p,b'HOLD')
    t.check(1)
    t.dispatch(1,2,known=True)
    t.dispatch(2,3,wrong=True)
    t.dispatch(2,3)
    # Consistent guest/sender progress, but changed valid future input.
    pending=root/'future'
    sender.initialize(pending,37)
    for i,row in enumerate(t.rows[:3]+[(1,2,1)]):
        assert sender.enqueue(pending,37,i,bytes(row))
    for value in b'353':
        responses=iter([b'ACTIONS '+bytes([value]),b'RECEIPT '+bytes([value])])
        sender.advance(pending,lambda _:next(responses))
    assert restore.compare(pending,t.media).resolved==3
    reject(pending,t.media,t.supervisor,target)
    blocked=root/'bad'
    blocked.mkdir()
    reject(t.db,t.media,blocked,target)
    assert not (blocked/'confirmed').exists()
    for damaged in (initial,record.read_bytes()[:-1],change(record.read_bytes(),31),
                    progress.sealed(change(record.read_bytes()[:1024],616))):
        (blocked/'confirmed').write_bytes(damaged)
        reject(t.db,t.media,blocked,target)
    try:
        progress.provision(root/'re-enrolled',t.db)
    except ValueError:
        pass
    else:
        raise AssertionError('enrolled resolved work')
    t.dispatch(3,4)
    print('two sender kills recovered; older guest denied AX37; mismatched receipt and changed pending suffix blocked',flush=True)


def run(session,original,only_checks,arm):
    with TemporaryDirectory() as tmp:
        controls(Path(tmp),session)
    if only_checks:
        return
    complete(session,original,arm)


def capture(root,session,key,seed):
    cases=schedule(seed)
    rows=collect(cases)
    codes=bytes(49 if c.replay else 50 if c.action=='gap' else
                {None:48,'open':51,'escalate':52,'recover':53}[c.expected] for c in cases)
    assert sha256(codes+b'1'*200).hexdigest()==PROOF_HASHES[seed]
    backups=[]
    with TemporaryDirectory() as work,TemporaryDirectory() as authority:
        t=Supervised(Path(work),session,key,rows,codes,ENDS)
        t.supervisor=Path(authority)/'record'
        progress.provision(t.supervisor,t.db)
        t.boot(f'{key}-enable','r')
        start=0
        for end in ENDS:
            t.dispatch(start,end)
            if end==88:
                t.boot(f'{key}-pause','p')
            db,disk,supervisor=root/f'{key}-{end}.db',root/f'{key}-{end}.raw',root/f'{key}-{end}-record'
            snapshot(t.db,db)
            disk.write_bytes(t.media.read_bytes())
            supervisor.mkdir()
            (supervisor/'confirmed').write_bytes((t.supervisor/'confirmed').read_bytes())
            assert progress.read(supervisor/'confirmed')[5]==end
            backups.append((db,disk,supervisor))
            if end==88:
                t.boot(f'{key}-resume','r')
            start=end
        assert sha256(t.media.read_bytes()).hexdigest()==DISKS[seed]
    return cases,rows,codes,backups


def compare_matrix(root,tests,arm):
    ids=[(key,j) for key in tests for j in range(7)]
    snapshots={(key,i):tests[key][3][i] for key,i in ids}
    dbs={k:v[0].read_bytes() for k,v in snapshots.items()}
    wires={k:progress.encode(*restore.queue(data)) for k,data in dbs.items()}
    disks={k:v[1].read_bytes() for k,v in snapshots.items()}
    records={k:progress.read(v[2]/'confirmed') for k,v in snapshots.items()}
    if arm:
        sys.path.insert(0,str(HERE.parents[1]/'arm64'))
        from arm_review import run_arm
        elf=Path('build/progress-arm.elf')
        original=elf.read_bytes()
    counts=Counter()
    for frontier in range(7):
        rng=random.Random(3700+frontier)
        qids=rng.sample(ids,len(ids))
        dids=rng.sample(ids,len(ids))
        payload=b''.join(wires[k] for k in qids)
        images=b''.join(disks[k] for k in dids)
        proofs=b''.join(records[key,frontier] for key,i in qids)
        expected=bytearray()
        for key,i in qids:
            for other,j in dids:
                actual=0
                try:
                    actual=progress.qualify(dbs[key,i],disks[other,j],records[key,frontier]).generation
                except restore.Mismatch:
                    pass
                known=j+1 if key==other and j==frontier and j in (i,i+1) else 0
                assert actual==known,(key,i,other,j,frontier,actual,known)
                expected.append(known)
                outcome=('exact' if i==j else 'receipt') if known else 'hold'
                counts[outcome]+=1
        if arm:
            output=run_arm(payload,images,proofs)
            assert output==expected and elf.read_bytes()==original
        print('frontier',ENDS[frontier],len(expected),'comparisons;',
              expected.count(0),'refused;', 'ARM matched' if arm else 'host only',flush=True)
    assert counts==dict(exact=14,receipt=12,hold=1346),counts
    for key in tests:
        early,first,old=snapshots[key,0]
        latest,last,live=snapshots[key,6]
        assert restore.compare(early,first).committed==17
        reject(early,first,live,root/'stale')
        reject(latest,last,old,root/'newer')
        reject(latest,last,snapshots[3-key,6][2],root/'foreign')
        # Deliberately demonstrate the limit: a rollback of the separately
        # held record along with both backups cannot be detected here.
        assert progress.stage(early,first,root/f'joint-{key}',old).committed==17
        # Rebuild only the first two batch boundaries while retaining all
        # observations, codes and both checkpoints. Seed 36 alone accepts.
        alternate=root/f'resplit-{key}'
        sender.initialize(alternate,key)
        _,rows,codes,_=tests[key]
        start=0
        for end in [16]+ENDS[1:]:
            assert sender.enqueue(alternate,key,start,flatten(rows[start:end]))
            seq=iter([b'ACTIONS '+codes[start:end],b'RECEIPT '+codes[start:end]])
            sender.advance(alternate,lambda _:next(seq))
            start=end
        assert restore.compare(alternate,last).committed==200
        reject(alternate,last,live,root/'split')
    print('1372 outcomes',dict(counts),'joint rollback still qualifies',flush=True)


def resume(root,session,key,seed,case,i):
    cases,rows,codes,snapshots=case
    db=snapshots[i][0]
    _,disk,authority=snapshots[3]
    live=root/f'live-{key}-{i}'
    # A separate working copy of the retained lab record, never a
    # reconstruction from the sender / guest snapshots under review.
    live.mkdir()
    (live/'confirmed').write_bytes((authority/'confirmed').read_bytes())
    dest=root/f'staged-{key}-{i}'
    result=progress.stage(db,disk,dest,live)
    assert result==restore.Review(key,ENDS[i],100,4,True)
    t=Candidate(dest,session,result,rows,codes,live)
    known=i==2
    t.dispatch(ENDS[i],ENDS[i+1],known=known,paused=True)
    t.boot(f'{key}-{i}-confirm','r')
    for j in range(i,6):
        t.dispatch(ENDS[j],ENDS[j+1],known=(j==2))
    actual=t.check(200)
    report=score(cases,[ACTIONS.get(a) for a in actual],0)
    assert report['matched']==80 and sum(report.values())==80
    assert t.media.read_bytes()==snapshots[-1][1].read_bytes()
    assert sha256(t.media.read_bytes()).hexdigest()==DISKS[seed]
    assert (live/'confirmed').read_bytes()==(snapshots[-1][2]/'confirmed').read_bytes()
    assert t.stats=={'paused':1,'r':1,'ACTIONS':3,'RECEIPT':5 if known else 3}
    print(seed,'sender',ENDS[i],'guest 100; guest and record identical; 80 notice positions matched',flush=True)


def complete(session,original,arm):
    assert b'AXIOM 37 / BIOS' in original
    with TemporaryDirectory() as tmp:
        root=Path(tmp)
        tests={k:capture(root,session,k,s) for k,s in enumerate(DISKS,1)}
        all_paths=[p for _,_,_,b in tests.values() for db,disk,a in b
                   for p in (db,disk,a/'confirmed')]
        saved=[sha256(p.read_bytes()).digest() for p in all_paths]
        assert len(saved)==42
        compare_matrix(root,tests,arm)
        for k,s in enumerate(DISKS,1):
            for i in (2,3):
                resume(root,session,k,s,tests[k],i)
        assert saved==[sha256(p.read_bytes()).digest() for p in all_paths]
        print('42 originals unchanged',flush=True)
