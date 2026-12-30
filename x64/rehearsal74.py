"""Two explicitly separate offline comparisons. No operational inputs or sends."""
from contextlib import closing
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
from time import monotonic_ns as now
import json,random,sys
import cycle74_test as c
from cycle74_test import old,q,t

assert __debug__
assert c.DIGEST=='10d7f61b922eb72d3ff4ce89f6ad029d385f1cb3e333031f12314f2f97fd2840'


def fixed():
    src=Path('evidence/rehearsal/seed73-2605436215.jsonl')
    assert sha256(src.read_bytes()).hexdigest()=='eb3ff58bcfdb87313219c09b3ae20fafe488d533833ddae8923e5fb997b01113'
    rows=[json.loads(line) for line in src.read_text().splitlines()]
    for case in range(12):
        events=[
            tuple(r['event']) for r in rows if r['kind']=='sample' and r['case']==case]
        assert len(events)==20
        yield events


def mixed(seed):
    rng=random.Random(seed)
    for _ in range(12):
        lanes=[[],[]]
        for j in 'ab':
            def fresh(n):
                return (j,n,rng.randrange(4))
            def delayed(e):
                return [e,(j,e[1],(e[2]+rng.randint(1,3))%4)]
            first=fresh(0)
            second=fresh(10)
            late=delayed(first)+[fresh(rng.randint(1,8))]
            rng.shuffle(late)
            lanes[0].append([first,fresh(9),second,*late])
            rest=delayed(second)+[fresh(rng.randint(21,29))]
            rng.shuffle(rest)
            lanes[1].append([fresh(rng.randint(11,18)),fresh(19),fresh(20),*rest])
        events=[]
        for half in lanes:
            while any(half):
                events.append(rng.choice([xs for xs in half if xs]).pop(0))
        assert len(events)==24
        yield events


def compare(case,events,emit):
    m=q.Model()
    saved=c.pair(m)
    notices=[]
    with TemporaryDirectory() as tmp:
        path=Path(tmp)/'lab.db'
        half=len(events)//2
        for start in (0,half):
            checked=start==0
            tick=now()
            with closing(t.open_db(path,create=checked)) as db:
                prior=t.status(db)
                host_ns=now()-tick
                assert prior==dict(jobs=old.portable_state(m),proposals=notices,paused=False)
                tick=now()
                with c.boot(saved) as g:
                    c.choose(g,m,checked)
                    guest_ns=now()-tick
                    emit(dict(kind='ready',case=case,start=start,checked=checked,
                              prior=prior,guest_state=list(q.p.observe(g)[2:8]),
                              host_ns=host_ns,guest_ns=guest_ns))
                    for pos in range(start,start+half):
                        event=events[pos]
                        host,new,dt=old.host(db,pos+1,event)
                        before=sum(g.writes)
                        action,elapsed,reviewed=c.submit(g,m,event,checked)
                        state=t.status(db)
                        writes=sum(g.writes)-before
                        emit(dict(kind='sample',case=case,i=pos+1,event=event,host=host,guest=action,
                                  writes=writes,reviewed=reviewed,host_ns=dt,guest_ns=elapsed,
                                  state=state['jobs'],guest_state=list(q.p.observe(g)[2:6]),proposed=new))
                        assert host==action and writes==(0 if action in ('replay','refuse') else 4)
                        expected=[[event[0].upper(),event[1],action]] if action in t.NOTICE else []
                        assert new==expected
                        notices+=expected
                        assert state==dict(jobs=old.portable_state(m),proposals=notices,paused=False)
                    saved=tuple(v.read_bytes() for v in g.vol)
        emit(dict(kind='final',case=case,proposals=notices,disks=[sha256(b).hexdigest() for b in saved]))
    m.q.db.close()


if __name__=='__main__':
    seed=None if sys.argv[1]=='fixed' else int(sys.argv[1])
    with Path(sys.argv[2]).open('x') as out:
        def emit(row):
            print(json.dumps(row,sort_keys=True),file=out,flush=True)
        emit(dict(kind='setup',seed=seed,guest=c.DIGEST))
        for i,items in enumerate(fixed() if seed is None else mixed(seed)):
            compare(i,items,emit)
            print('matched history',i)
        assert q.N==24
        emit(dict(kind='end',boots=q.N))
