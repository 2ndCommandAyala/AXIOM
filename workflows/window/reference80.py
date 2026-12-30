"""Host oracle only: SQLite monitor, no guest or delivery interface."""
from collections import Counter
from contextlib import closing
from itertools import combinations
from pathlib import Path
from tempfile import TemporaryDirectory
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'triage'))
from shift76_reference import TRACE,ACTIONS,NOTICES,check_host,monitor

assert __debug__


def observe(step,events,order=None):
    if order is None: order=range(len(events))
    assert sorted(order)==list(range(len(events)))
    decisions=[None]*len(events)
    proposed=[]
    with TemporaryDirectory() as tmp:
        with closing(monitor.open_db(Path(tmp)/'synthetic.db',create=True)) as db:
            for pos in order:
                e=events[pos]
                job,seq,signal=e[0],int(e[1:3]),'VFCD'.index(e[3])
                try:
                    res=monitor.ingest(db,[(pos+1,job,seq,signal)],step)
                except ValueError as exc:
                    assert str(exc)=='conflicting event for a recorded sequence'
                    decisions[pos]='refuse'
                    continue
                (arrival,action),=res['decisions']
                assert arrival==pos+1
                decisions[pos]=action
                proposed.extend((pos,tuple(n)) for n in res['new_proposals'])
            status=monitor.status(db)
            assert status['proposals']==[list(n) for _,n in proposed]
            count=db.execute('SELECT count(*) FROM history').fetchone()[0]
    return tuple(decisions),proposed,status['jobs'],count


def all_orders():
    check_host()
    step=monitor.load_policy()
    stats=Counter()
    for places in combinations(range(8),5):
        a,b=(iter([i for i,v in enumerate(TRACE) if v[0]==j]) for j in 'AB')
        order=[next(a if i in places else b) for i in range(8)]
        actions,raw,jobs,count=observe(step,TRACE,order)
        assert actions==ACTIONS and count==6
        assert jobs=={'B':[10,'critical'],'A':[11,'verified']}
        assert tuple(v for _,v in sorted(raw))==NOTICES
        stats[tuple(i for i,_ in raw)]+=1
    assert stats=={(0,1,3,7):21,(1,3,0,7):19,(1,0,3,7):15,(1,3,7,0):1}
    print('56 schedules: 35 completion-order mismatches, 0 after resequencing')


if __name__=='__main__': all_orders()
