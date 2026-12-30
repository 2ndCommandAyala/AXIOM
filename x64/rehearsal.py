"""One offline host/guest rehearsal. No notifications. Save synthetic evidence only."""
import json,random,sys
from contextlib import closing
from pathlib import Path
from tempfile import TemporaryDirectory
from time import monotonic_ns as now
from hashlib import sha256
sys.path.insert(0,str(Path(__file__).resolve().parent))
import fresh72_test as q
sys.path.insert(0,str(Path('workflows/triage').resolve()))
import triage as t

assert __debug__
assert sha256(q.IMAGE).hexdigest()=='fa26ff1e5f15055cc854bd86153aebacb500ee987a773c9818ee4a359c235144'
assert sha256(Path('build/triage.so').read_bytes()).hexdigest()=='14faa42856582617ebded4cef7ff473ab9dc8b951ef541f3de2a5aaa89811c95'
STEP=t.load_policy()


def trace(rng):
    # Each job gets six distinct increasing sequences and four old/repeated samples.
    histories=[]
    for job in 'ab':
        seq=sorted(rng.sample(range(10),6))
        signals=[1,2,3,0,rng.randrange(4),rng.randrange(4)]
        if rng.randrange(2): signals[1:3]=reversed(signals[1:3])
        stream=[]
        for k,s in zip(seq,signals):
            stream.append((job,k,s))
        for _ in range(4):
            pos=rng.randint(1,len(stream))
            stream.insert(pos,rng.choice(stream[:pos]))
        histories.append(stream)
    events=[]
    while any(histories):
        events.append(rng.choice([v for v in histories if v]).pop(0))
    return events


def portable_state(m):
    return {job:[r-1,t.SIGNALS[k] if k!=3 else 'unknown']
            for job,r,k in [('A',*m.state[:2]),('B',*m.state[2:4])] if r}


def host(db,i,e):
    before=now()
    try:
        result=t.ingest(db,[(i,e[0].upper(),*e[1:])],STEP)
        action=result['decisions'][0][1]
        proposals=result['new_proposals']
    except ValueError as err:
        if str(err)!='conflicting event for a recorded sequence':
            raise
        action,proposals='refuse',[]
    return action,proposals,now()-before


def run_one(index,events,log):
    m=q.Model()
    disks=q.pair(m)
    proposals=[]
    with TemporaryDirectory() as tmp:
        path=Path(tmp)/'trial.db'
        for start in (0,10):
            tick=now()
            with closing(t.open_db(path,create=start==0)) as db:
                state=t.status(db)
                open_ns=now()-tick
                assert state['jobs']==portable_state(m) and state['proposals']==proposals
                tick=now()
                with q.boot(disks) as g:
                    active=start==0
                    q.choose(g,m,active)
                    ready_ns=now()-tick
                    log(dict(kind='ready',case=index,start=start,checked=active,
                             host_ns=open_ns,guest_ns=ready_ns,prior=state))
                    for i,e in enumerate(events[start:start+10],start+1):
                        decision,additional,host_ns=host(db,i,e)
                        tick=now()
                        q.h.enter(g,e,active)
                        _,rows=q.p.wait(g,6,'CHECKED' if active else 'ORIGINAL')
                        guest_ns=now()-tick
                        result=rows[12].split()[1].lower()
                        m.add(e)
                        q.h.verify(g,m,active)
                        q.check(g,q.pair(m),tuple(x+2 for x in g.writes))
                        expected=t.ACTIONS[m.state[6]]
                        state=t.status(db)
                        if result in t.NOTICE: proposals.append([e[0].upper(),e[1],result])
                        log(dict(kind='sample',case=index,i=i,event=e,host=decision,guest=result,
                                 oracle=expected,proposed=additional,host_ns=host_ns,guest_ns=guest_ns,
                                 state=state['jobs'],guest_state=list(q.p.observe(g)[2:6])))
                        assert state['jobs']==portable_state(m) and state['proposals']==proposals
                        assert result==expected==decision
                    disks=tuple(f.read_bytes() for f in g.vol)
        log(dict(kind='final',case=index,proposals=proposals,disks=[sha256(b).hexdigest() for b in disks]))


def challenge(name,log):
    # Record product deltas, not test harness exceptions or parity assertions.
    first=('a',1,1)
    items=[first]
    if name=='superseded': items.append(('a',2,2))
    if name=='capacity': items=[first]*24
    target=('b',1,1) if name=='capacity' else ('a',1,0)
    m=q.Model()
    with TemporaryDirectory() as tmp:
        path=Path(tmp)/'trial.db'
        with closing(t.open_db(path,create=True)) as db:
            with q.boot(q.pair(m)) as g:
                q.choose(g,m)
                for i,item in enumerate(items,1):
                    action,_,_=host(db,i,item)
                    q.send(g,m,item)
                    assert action==t.ACTIONS[m.state[6]]
                if name=='restart':
                    saved=tuple(f.read_bytes() for f in g.vol)
                else:
                    compare(name,db,g,m,target,log)
                    return
        with closing(t.open_db(path)) as db:
            with q.boot(saved) as g:
                q.choose(g,m)
                compare(name,db,g,m,target,log)


def compare(name,db,g,m,target,log):
    before=g.writes
    decision,proposals,_=host(db,m.state[4]+1,target)
    if name=='capacity':
        for k in ('b','1','f'):
            g.key(k)
            assert 'full' in q.h.verify(g,m)[15]
        q.check(g,g.bodies,before)
        result='full'
    else:
        # The challenge is allowed to produce a divergence, recorded verbatim.
        q.h.enter(g,target)
        _,rows=q.p.wait(g,6,'ORIGINAL')
        result=rows[12].split()[1].lower()
        count=q.p.observe(g)[6]
        if count==m.state[4]:
            result='refuse'
            q.check(g,g.bodies,before)
        else:
            m.add(target)
            q.h.verify(g,m)
            q.check(g,q.pair(m),tuple(x+2 for x in before))
    log(dict(kind='challenge',case=name,event=target,host=decision,guest=result,
             host_notices=proposals,guest_writes=sum(g.writes)-sum(before),
             mismatch=result!=decision or (name!='capacity' and result!='refuse')))


if __name__=='__main__':
    seed=int(sys.argv[1])
    cases=random.Random(seed)
    with Path(sys.argv[2]).open('x') as f:
        def emit(row):
            print(json.dumps(row,sort_keys=True),file=f,flush=True)
        emit(dict(kind='setup',seed=seed,guest=sha256(q.IMAGE).hexdigest()))
        for i in range(12):
            run_one(i,trace(cases),emit)
            print('history',i,'checked')
        for name in ['current','superseded','restart','capacity']:
            challenge(name,emit)
            print('recorded',name)
        emit(dict(kind='end',boots=q.N))
