"""Independent queue + disk snapshot matrix on the unchanged Seed 34 target."""
from collections import Counter
from contextlib import closing
from hashlib import sha256
from pathlib import Path
import sqlite3
from tempfile import TemporaryDirectory

from sender_test import (Trial, IMAGE, DISKS, PROOF_HASHES, schedule, collect,
                         ACTIONS, score, sender, flatten, pair, record, BLANK, state)
from vault_test import change
import restore

ENDS = [17,49,88,100,131,167,200]


def snapshot(db,path):
    with path.open('xb'):
        pass
    with closing(sqlite3.connect(db.resolve().as_uri()+'?mode=ro',uri=True)) as src:
        with closing(sqlite3.connect(path)) as dest:
            src.backup(dest)
            assert dest.execute('PRAGMA integrity_check').fetchall()==[('ok',)]


def refused(source,disk,target):
    before = [p.read_bytes() for p in (source,disk)]
    try:
        restore.stage(source,disk,target)
    except restore.Mismatch:
        pass
    else:
        raise AssertionError('bad recovery accepted')
    assert not target.exists()
    assert before==[p.read_bytes() for p in (source,disk)]


def controls(root):
    queue,media,target = root/'queue',root/'media',root/'blocked'
    rows=[(0,1,1),(0,2,2),(0,3,1),(0,4,3)]
    actions=b'3045'
    sender.initialize(queue,36)
    for i in (0,2):
        sender.enqueue(queue,36,i,flatten(rows[i:i+2]))
    def commit(values):
        replies=iter([b'ACTIONS '+values,b'RECEIPT '+values])
        return sender.advance(queue,lambda _:next(replies))

    def packed(gen):
        return record(36,gen,rows[:gen*2],actions[:gen*2])
    one=pair(BLANK,1,None,raw=packed(1))
    two=pair(one,2,None,raw=packed(2))
    media.write_bytes(one)
    decision=restore.compare(queue,media)
    assert decision.receipt_required and decision.resolved==0 and decision.committed==2
    media.write_bytes(two)
    refused(queue,media,target)                  # more than one ahead
    assert commit(b'30')==(0,2)
    assert restore.compare(queue,media).receipt_required
    assert commit(b'45')==(2,2)
    assert not restore.compare(queue,media).receipt_required
    media.write_bytes(one)
    refused(queue,media,target)                  # sender ahead
    bad = {
        'unbound':BLANK, 'size':two[:-1], 'marker':change(two,0),
        'tail':change(two,-2+len(two)), 'control':change(two,3072),
        'torn-enable':state(two,True,True), 'broken-seal':change(two,2048),
        'missing-prior':BLANK[:1536]+two[1536:],
        'wrong-parity':two[:512]+two[1536:2560]+two[512:1536]+two[2560:],
        'prior-change':pair(two,1,None,raw=change(packed(1),25)),
        'last-change':pair(two,2,None,raw=change(packed(2),31)),
        'different-evidence':pair(two,2,None,raw=change(packed(2),30)),
        'same-result-new-input':pair(two,2,None,raw=record(36,2,rows[:2]+[(0,3,2),rows[3]],actions)),
        'padding':pair(two,2,None,raw=change(packed(2),511)),
        'generation':pair(two,2,None,raw=change(packed(2),12)),
        'foreign':pair(two,2,None,raw=record(37,2,rows,actions)),
        'resplit':pair(two,1,None,raw=record(36,1,rows[:1],actions[:1])),
    }
    for name,payload in bad.items():
        media.write_bytes(payload)
        refused(queue,media,target)
    # Both records are validly sealed; the sender also has a valid digest,
    # but all agree on a quiet opening that should instead be an incident.
    other=root/'wrong'
    snapshot(queue,other)
    with closing(sqlite3.connect(other)) as db:
        db.execute('UPDATE batch SET actions=?,digest=? WHERE base=0',
                   (b'00',sender.digest(36,0,flatten(rows[:2]),b'00')))
        db.commit()
    assert restore.queue(other.read_bytes())[1][0][2]==b'00'
    wrong=pair(BLANK,1,None,raw=record(36,1,rows[:2],b'00'))
    media.write_bytes(pair(wrong,2,None,raw=record(36,2,rows,b'0045')))
    refused(other,media,target)
    media.write_bytes(two)
    for i,suffix in enumerate(('-wal','-journal','-shm')):
        trial=root/f'sidecar-{i}'
        snapshot(queue,trial)
        Path(str(trial)+suffix).write_bytes(b'pending')
        refused(trial,media,target)
    corrupt=root/'corrupt'
    corrupt.write_bytes(queue.read_bytes()[:-32])
    refused(corrupt,media,target)
    with closing(sqlite3.connect(other)) as db:
        db.execute('UPDATE batch SET actions=? WHERE base=0',(b'30',))
        db.commit()
    refused(other,media,target)
    occupied=root/'occupied'
    occupied.mkdir()
    (occupied/'guest.raw').write_bytes(b'keep')
    try:
        restore.stage(queue,media,occupied)
    except FileExistsError:
        pass
    else:
        raise AssertionError('existing destination reused')
    assert list(occupied.iterdir())==[occupied/'guest.raw']
    assert (occupied/'guest.raw').read_bytes()==b'keep'
    print(len(bad),'bad media variants plus mismatched progress, shared wrong answer, '
          'sidecars, damaged DB and existing destination refused',flush=True)


class Recovered(Trial):
    def __init__(self,path,session,review,rows,codes):
        # No copy of the live sender, guest memory or original Trial state.
        self.db,self.media=path/'sender.sqlite',path/'guest.raw'
        self.inode=self.media.stat().st_ino
        self.session,self.key,self.rows,self.codes,self.ends=session,review.stream,rows,codes,ENDS
        self.stats=Counter()
        self.generation,self.committed=review.generation,review.committed
        self.check(review.resolved)


def capture(root,session,key,seed):
    cases=schedule(seed)
    rows=collect(cases)
    expected=bytes(49 if c.replay else 50 if c.action=='gap' else
                   {None:48,'open':51,'escalate':52,'recover':53}[c.expected] for c in cases)
    assert sha256(expected+b'1'*200).hexdigest()==PROOF_HASHES[seed]
    backups=[]
    with TemporaryDirectory() as work:
        a=Trial(Path(work),session,key,rows,expected,ENDS)
        a.boot(f'{key}-enable','r')
        start=0
        for end in ENDS:
            a.attempt(start,end)
            if end==88:
                a.boot(f'{key}-pause','p')
            db,disk=root/f'{key}-{end}.db',root/f'{key}-{end}.raw'
            snapshot(a.db,db)
            with disk.open('xb') as f:
                f.write(a.media.read_bytes())
            backups.append((db,disk))
            if end==88:
                a.boot(f'{key}-continue','r')
            start=end
        assert sha256(a.media.read_bytes()).hexdigest()==DISKS[seed]
    return cases,rows,expected,backups


def matrix(root,tests):
    outcomes=Counter()
    for skey,(_,_,_,send) in tests.items():
        for dkey,(_,_,_,disks) in tests.items():
            for i,(db,_) in enumerate(send):
                for j,(_,disk) in enumerate(disks):
                    if skey!=dkey or j<i or j>i+1:
                        refused(db,disk,root/'refused')
                        outcomes['foreign' if skey!=dkey else 'sender ahead' if j<i else 'guest gap']+=1
                    else:
                        info=restore.compare(db,disk)
                        assert info==restore.Review(skey,ENDS[i],ENDS[j],j+1,j==2)
                        outcomes['receipt' if info.receipt_required else 'match']+=1
        # Both at 17 still qualify in spite of completed snapshots at 200.
        # Internal consistency is not an independent freshness proof.
        assert restore.compare(*send[0]).committed==17
    assert outcomes=={'foreign':98,'sender ahead':42,'guest gap':30,'match':14,'receipt':12}
    print(sum(outcomes.values()),'offline comparisons:',dict(outcomes),flush=True)


def recover(root,session,key,seed,case,j):
    cases,rows,expected,snapshots=case
    db,disk=snapshots[2][0],snapshots[j][1]
    dest=root/f'staged-{key}-{j}'
    review=restore.stage(db,disk,dest)
    assert review==restore.Review(key,88,ENDS[j],j+1,True)
    a=Recovered(dest,session,review,rows,expected)
    assert a.media.read_bytes()==state(disk.read_bytes(),False)
    assert a.db.read_bytes()==db.read_bytes()
    a.attempt(88,100,'paused')
    a.boot(f'{key}-{j}-confirm','r')
    start=88
    for end in ENDS[3:]:
        before=a.media.read_bytes()
        a.attempt(start,end)
        if start==88 and j==3:
            assert a.media.read_bytes()==before
            assert a.stats['RECEIPT']==2 and not a.stats['ACTIONS']
        start=end
    actual=a.check(200)
    summary=score(cases,[ACTIONS.get(v) for v in actual],0)
    assert summary['matched']==80 and sum(summary.values())==80
    assert a.media.read_bytes()==snapshots[-1][1].read_bytes()
    assert sha256(a.media.read_bytes()).hexdigest()==DISKS[seed]
    assert a.stats=={'r':1,'paused':1,'ACTIONS':6-j,'RECEIPT':2+j}
    print(seed,'restored from 88 +',ENDS[j],'200 decisions; 80 notices; matched disk',dict(a.stats),flush=True)


def run(session,original,only_checks,arm=False):
    assert sha256(original).hexdigest()==IMAGE
    with TemporaryDirectory() as tmp:
        controls(Path(tmp))
    if only_checks:
        return
    with TemporaryDirectory() as tmp:
        root=Path(tmp)
        tests={k:capture(root,session,k,seed) for k,seed in enumerate(DISKS,1)}
        sources={p:sha256(p.read_bytes()).digest() for p in root.iterdir()}
        assert len(sources)==28
        matrix(root,tests)
        if arm:
            import sys
            sys.path.insert(0,str(Path('arm64').resolve()))
            from arm_review import review
            review(tests)
        for k,seed in enumerate(DISKS,1):
            for j in (2,3):
                recover(root,session,k,seed,tests[k],j)
        assert sources=={p:sha256(p.read_bytes()).digest() for p in root.iterdir() if p.is_file()}
        print('28 backup originals unchanged; old matched pairs still qualify',flush=True)
