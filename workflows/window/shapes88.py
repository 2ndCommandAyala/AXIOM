"""Host prediction only. Count binary critical masks, not signal frequencies."""
from collections import Counter
from itertools import product
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from draw87 import populations
from exposure87 import released

assert __debug__


def shapes():
    stats=Counter()
    # All 127360 shapes, weighted neither by traffic nor by signal rates.
    # Only W-requested shapes can be changed by another guard.
    _,asked=populations()
    for row,jobs in asked:
        jobs=tuple('AB'.index(j) for j in jobs)
        times1=released(jobs,0)
        times2=released(jobs,1)
        deadlines=[int(row[2+j]) for j in jobs]
        ab=[max(0,t-d) for t,d in zip(times1,deadlines)]
        ba=[max(0,t-d) for t,d in zip(times2,deadlines)]
        later=sum(y>x for x,y in zip(times1,times2))
        total=1<<len(jobs)
        stats['masks']+=total
        if any(y>x for x,y in zip(ab,ba)):
            stats['blocked_before']+=total
            continue
        # All later slots must be noncritical, all other slots may vary.
        kept=1<<(len(jobs)-later)
        stats['additional_blocks']+=total-kept
        stats['protected_permitted']+=kept
        stats['previously_permitted']+=total
        stats['sensitive_shapes']+=int(later>0)
        if sum(ba)<sum(ab):
            stats['strict_gains_retained']+=kept
            stats['strict_gains_declined']+=total-kept
    assert stats['sensitive_shapes']==4251
    assert stats['previously_permitted']==stats['additional_blocks']+stats['protected_permitted']
    assert stats['masks']==stats['blocked_before']+stats['previously_permitted']
    print(dict(sorted(stats.items())))


if __name__=='__main__':shapes()
