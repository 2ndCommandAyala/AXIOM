"""Host oracle: direct simulation of all 16 overrun vectors, including nominal."""
from itertools import permutations, product
from random import Random
from pathlib import Path

ROOT=Path(__file__).resolve().parent
ORDERS=tuple(permutations(range(4)))
OVERRUN=tuple(product(range(2),repeat=4))
RULES=('arrival','protected')
HEURISTICS=('shortest','earliest','slack')
if not __debug__:
    raise RuntimeError('assertions required')


def samples(seed,case,n=512):
    rng=Random(seed)
    bounds={'A':(4,20),'B':(1,16)}[case]
    for _ in range(n):
        jobs=tuple((rng.randint(1,8),rng.randint(*bounds)) for _ in range(4))
        yield jobs,tuple(rng.randrange(2) for _ in jobs)


def penalty(jobs,order,extra):
    elapsed=0
    costs=[0]*4
    for j in order:
        duration,due=jobs[j]
        elapsed+=duration+extra[j]
        costs[j]=max(0,elapsed-due)
    return costs


def totals(costs):
    return sum(c>0 for c in costs),sum(costs)


def worse(costs,reference):
    return any(a>b for a,b in zip(costs,reference,strict=True))


def evaluate(jobs):
    assert len(jobs)==4 and all(1<=p<=8 and 1<=d<=20 for p,d in jobs)
    table=[[penalty(jobs,p,e) for e in OVERRUN] for p in ORDERS]
    allowed=[i for i,sim in enumerate(table)
             if not any(worse(v,base) for v,base in zip(sim,table[0],strict=True))]
    assert 0 in allowed
    best=min(allowed,key=lambda i:(totals(table[i][0]),i))
    return best,allowed


def compare(jobs):
    for name,fn in zip(HEURISTICS,(lambda p,d:p,lambda p,d:d,lambda p,d:d-p),strict=True):
        yield name,ORDERS.index(tuple(sorted(range(4),key=lambda j:fn(*jobs[j]))))


def summarize(records):
    keys=(*RULES,*HEURISTICS,*('raw_'+k for k in HEURISTICS))
    stats={k:[0,0,0,0,0,0,0] for k in keys}
    for jobs,bits,arrival,proposal in records:
        best,allowed=evaluate(jobs)
        assert (arrival,proposal)==(0,best)
        plans=dict(arrival=arrival,protected=proposal)
        for name,index in compare(jobs):
            plans['raw_'+name]=index
            plans[name]=index if index in allowed else 0
        stress=tuple(2*b for b in bits)
        for name,idx in plans.items():
            order=ORDERS[idx]
            nominal=penalty(jobs,order,OVERRUN[0])
            actual=penalty(jobs,order,bits)
            beyond=penalty(jobs,order,stress)
            result=(*totals(nominal),*totals(actual),idx not in allowed,
                    worse(beyond,penalty(jobs,ORDERS[0],stress)),idx!=0)
            stats[name]=[a+b for a,b in zip(stats[name],result,strict=True)]
    return stats


def qualifies(stats):
    candidate=stats['protected']
    return (candidate[4]==0 and candidate[3]<stats['arrival'][3] and
            candidate[2]+32<=min(stats[k][2] for k in ('arrival',*HEURISTICS)))
