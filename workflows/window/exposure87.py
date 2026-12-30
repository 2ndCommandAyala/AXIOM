"""Host preflight: count finite schedule shapes, not measured guest returns."""
from itertools import product
from collections import Counter
from pathlib import Path
import json,sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from learn77 import infer,features

assert __debug__


def released(jobs,first):
    # Work within each job is FIFO. A report is visible only when all
    # preceding reports can also be shown, regardless of whose job ran.
    order=[i for job in (first,1-first) for i,j in enumerate(jobs) if j==job]
    return tuple(max(order.index(i)+1 for i in range(k+1)) for k in range(len(jobs)))


def exposure():
    model=json.loads(Path('workflows/window/tree79.json').read_bytes())
    learned={p:infer(model,features(*p)) for p in product(range(1,5),range(1,5),range(1,9),range(1,9))}
    stats=Counter()
    for n in range(2,11):
        for jobs in product(range(2),repeat=n):
            a,b=jobs.count(0),jobs.count(1)
            if not 1<=a<=5 or not 1<=b<=5:continue
            ab,ba=(released(jobs,k) for k in (0,1))
            later=sum(v>u for u,v in zip(ab,ba))
            for da,db in product(range(1,9),repeat=2):
                costs=[(i,j,da,db) for i,j in product((a,a-1),(b,b-1)) if 1<=i<=4 and 1<=j<=4]
                stats['all']+=len(costs)
                count=sum(learned[p] for p in costs)
                if not count:continue
                stats['asked']+=count
                diffs=[max(0,v-(da,db)[j])-max(0,u-(da,db)[j]) for u,v,j in zip(ab,ba,jobs)]
                if max(diffs)>0:
                    stats['veto']+=count
                    continue
                label='gain' if min(diffs)<0 else 'tie'
                stats[label]+=count
                if later:
                    stats[label+'_with_delay']+=count
                    stats['later_reports']+=count*later
    assert [stats[k] for k in ('all','asked','veto','gain','tie')]==[127360,8602,2486,4357,1759]
    print(json.dumps(stats,sort_keys=True))


if __name__=='__main__': exposure()
