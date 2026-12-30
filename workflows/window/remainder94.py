"""Host preflight: consider both orders, irrespective of model selection."""
from collections import Counter
from itertools import product
from exposure87 import released
import json

assert __debug__


def check():
    totals=Counter()
    example=None
    for length in range(2,11):
        for jobs in product((0,1),repeat=length):
            a,b=jobs.count(0),jobs.count(1)
            if not (1<=a<=5 and 1<=b<=5):continue
            totals['shapes']+=1
            ab,ba=[released(jobs,j) for j in range(2)]
            order=sorted(range(length),key=lambda n:-jobs[n])
            for k in range(1,length):
                totals['cuts']+=1
                # Preserve the completed prefix. Original AB applies only
                # to the remaining queue, with FIFO order within each job.
                result=order[:k]+sorted(order[k:],key=jobs.__getitem__)
                assert sorted(result)==list(range(length))
                totals['reordered']+=int(result!=order)
                prefix=0
                done=set()
                seen=[]
                for unit,pos in enumerate(result,1):
                    done.add(pos)
                    while prefix in done:
                        seen.append(unit)
                        prefix+=1
                assert len(seen)==length
                if any(x>y for x,y in zip(seen,ba)):
                    totals['later_than_BA']+=1
                    if example is None:
                        example=dict(jobs=''.join('AB'[i] for i in jobs),after=k,
                                     ab=ab,ba=ba,manual=seen)
                for x,y,z in zip(ab,ba,seen,strict=True):
                    totals['positions']+=1
                    assert z<=max(x,y)
                    # If BA passes the critical-position check, the
                    # manual continuation must also pass against AB.
                    assert y>x or z<=x
                    for deadline in range(1,9):
                        assert y>max(x,deadline) or z<=max(x,deadline)
    return dict(totals=totals,example=example)


if __name__=='__main__':print(json.dumps(check(),sort_keys=True))
