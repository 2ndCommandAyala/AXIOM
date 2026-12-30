"""Rerun the frozen trial. The first guest and scorer remain unchanged."""
import json,random,sys
from pathlib import Path
from tempfile import TemporaryDirectory
from time import monotonic_ns as now
from contextlib import closing
import unique73_test as u
from unique73_test import old,t,q

assert __debug__
assert u.DIGEST=='2713f1b591e4375af80aa70011559486aa8c7f8b21fe73decb587392e0a46e0e'


def compare(i,events,split,emit,probe=False):
    model=q.Model()
    saved=u.pair(model)
    expected=q.p.Oracle()
    notices=[]
    with TemporaryDirectory() as tmp:
        path=Path(tmp)/'lab.db'
        for start,end in ([(0,split),(split,len(events))] if split else [(0,len(events))]):
            tick=now()
            with closing(t.open_db(path,create=start==0)) as db:
                prior=t.status(db)
                host_ns=now()-tick
                assert prior==dict(jobs=old.portable_state(model),proposals=notices,paused=False)
                active=not probe and start==0
                tick=now()
                with u.boot(saved) as g:
                    q.choose(g,model,active)
                    guest_ns=now()-tick
                    emit(dict(kind='ready',case=i,start=start,checked=active,
                              guest_ns=guest_ns,host_ns=host_ns,prior=prior))
                    for pos in range(start,end):
                        event=events[pos]
                        h,new,dt=old.host(db,pos+1,event)
                        before=sum(g.writes)
                        a,elapsed=u.submit(g,model,event,active)
                        writes=sum(g.writes)-before
                        conflict=probe and pos==len(events)-1 and i!='capacity'
                        ref='refuse' if conflict else t.ACTIONS[expected.add(*event)[6]]
                        if ref in t.NOTICE:
                            notices.append([event[0].upper(),event[1],ref])
                        state=t.status(db)
                        emit(dict(kind='sample',case=i,i=pos+1,event=event,host=h,guest=a,
                                  oracle=ref,writes=writes,host_ns=dt,guest_ns=elapsed,
                                  state=state['jobs'],guest_state=list(q.p.observe(g)[2:6]),proposed=new))
                        assert a==h==ref and writes==(0 if a in ('replay','refuse') else 4)
                        assert new==([[event[0].upper(),event[1],ref]] if ref in t.NOTICE else [])
                        assert state==dict(jobs=old.portable_state(model),proposals=notices,paused=False)
                    saved=tuple(v.read_bytes() for v in g.vol)
        emit(dict(kind='final',case=i,proposals=notices,disks=[u.sha256(b).hexdigest() for b in saved]))
        expected.db.close()


if __name__=='__main__':
    seed=int(sys.argv[1])
    rng=random.Random(seed)
    with Path(sys.argv[2]).open('x') as out:
        def emit(row):
            print(json.dumps(row,sort_keys=True),file=out,flush=True)
        emit(dict(kind='setup',seed=seed,guest=u.DIGEST))
        for i in range(12):
            compare(i,old.trace(rng),10,emit)
            print('matched history',i)
        first=('a',1,1)
        altered=('a',1,0)
        for name,items,split in [('current',[first,altered],0),
                                 ('superseded',[first,('a',2,2),altered],0),
                                 ('restart',[first,altered],1),
                                 ('capacity',[first]*24+[('b',1,1)],0)]:
            compare(name,items,split,emit,True)
            print('matched challenge',name)
        emit(dict(kind='end',boots=q.N))
