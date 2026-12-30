"""Measure the existing guest's intake only. No simulated acceptances yet."""
from hashlib import sha256
from pathlib import Path
from time import monotonic_ns
import json,sys
import cycle74_test as c
sys.path.insert(0,str(Path('workflows/triage').resolve()))
from shift76_reference import TRACE,ACTIONS,NOTICES
from audit75 import BASE,hashes

assert __debug__
assert c.DIGEST=='10d7f61b922eb72d3ff4ce89f6ad029d385f1cb3e333031f12314f2f97fd2840'


def run(split):
    model=c.Model()
    disks=c.pair(model)
    observed=[]
    proposed=[]
    timing=[]
    intervals=[(0,len(TRACE))] if not split else [(0,split),(split,len(TRACE))]
    for start,end in intervals:
        checked=not start and split is not None
        before=monotonic_ns()
        with c.boot(disks) as g:
            c.choose(g,model,checked)
            timing.append(monotonic_ns()-before)
            for pos in range(start,end):
                e=TRACE[pos]
                job,k,s=e[0],int(e[1:3]),'VFCD'.index(e[3])
                writes=sum(g.writes)
                action,ns,reviewed=c.submit(g,model,(job.lower(),k,s),checked)
                assert action==ACTIONS[pos] and reviewed==(pos in (3,6))
                if action in c.t.NOTICE:
                    proposed.append((job,k,action))
                observed.append([action,sum(g.writes)-writes,ns])
            disks=tuple(v.read_bytes() for v in g.vol)
    model.q.db.close()
    assert model.state[:6]==(12,0,11,2,6,4) and tuple(proposed)==NOTICES
    digest=[sha256(v).hexdigest() for v in disks]
    assert digest==hashes([*BASE,(1,10,3,18),(0,11,0,5)])
    print(json.dumps(dict(guest=c.DIGEST,split=split,ready_ns=timing,decisions=observed,
                          notices=proposed,disks=digest,receipts=None),sort_keys=True))


if __name__=='__main__':
    for n in [None,0,*range(1,len(TRACE))]:
        run(n)
    assert c.q.N==16
