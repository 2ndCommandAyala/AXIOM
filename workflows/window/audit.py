"""Reconstruct inputs, permutation indices, protected optimum and totals independently."""
import json
from hashlib import sha256
from itertools import product
from pathlib import Path
from random import Random

if not __debug__:
    raise RuntimeError("assertions required")
# Cartesian expansion instead of the scorer's permutation list.
P=[t for t in product(range(4),repeat=4) if len(set(t))==4]
prefixes=[tuple(order[:order.index(i)+1] for i in range(4)) for order in P]


def review(seed,case,records):
    assert len(records)==512
    rng=Random(seed)
    stats={}
    for jobs,bits,old,new in records:
        for duration,deadline in jobs:
            assert duration==rng.randrange(1,9)
            assert deadline==(rng.randrange(4,21) if case=='A' else rng.randrange(1,17))
        assert len(jobs)==4 and bits==[rng.randrange(2) for _ in range(4)] and old==0
        def costs(k,over):
            return [max(0,sum(jobs[j][0]+over[j] for j in group)-jobs[i][1])
                    for i,group in enumerate(prefixes[k])]
        def pair(t):
            return (4-t.count(0),sum(t))
        nominal=[costs(k,[0]*4) for k in range(24)]
        unsafe=set()
        for mask in range(16):
            delta=[mask>>j&1 for j in range(4)]
            first=costs(0,delta)
            for k in range(1,24):
                test=costs(k,delta)
                if any(b>a for a,b in zip(first,test)):
                    unsafe.add(k)
        winner=min((pair(t),k) for k,t in enumerate(nominal) if k not in unsafe)[1]
        assert new==winner
        strategies={'arrival':0,'protected':new}
        for name,values in [('shortest',[p for p,d in jobs]),('earliest',[d for p,d in jobs]),
                            ('slack',[d-p for p,d in jobs])]:
            best=min(range(24),key=lambda k:tuple((values[j],j) for j in P[k]))
            strategies['raw_'+name]=best
            strategies[name]=0 if best in unsafe else best
        stress=[v*2 for v in bits]
        for name,k in strategies.items():
            bad=any(a<b for a,b in zip(costs(0,stress),costs(k,stress)))
            values=pair(nominal[k])+pair(costs(k,bits))+(k in unsafe,bad,k!=0)
            out=stats.setdefault(name,[0]*7)
            for j,v in enumerate(values):
                out[j]+=v
    passing=all(stats[n][2]-stats['protected'][2]>=32
                for n in ('arrival','shortest','earliest','slack'))
    assert not stats['protected'][4]
    return stats,passing and stats['arrival'][3]>stats['protected'][3]


if __name__=='__main__':
    results=json.loads(Path('build/window-result.json').read_text())
    seeds=json.loads(Path(__file__).with_name('seeds.json').read_text())
    for case in 'AB':
        blob=Path('build/window-'+case+'.jsonl').read_bytes()
        rows=[json.loads(line) for line in blob.splitlines()]
        stats,passed=review(seeds[case],case,rows)
        assert results[case]==dict(stats=stats,passed=passed,digest=sha256(blob).hexdigest())
        print(case,'all 512 queues and all strategies matched; qualifies:',passed)
