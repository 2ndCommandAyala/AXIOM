"""Exhaust the small noncritical single-notice domain with the prefix gate.
Each stream has one chosen F and all other inputs D, unique per-job
sequence numbers, so there is just one notice. These are offline
possibilities, not a claim about a traffic distribution.
"""
from itertools import product
from collections import Counter
import sys
from pathlib import Path
sys.path.insert(0,str(Path('workflows/window').resolve()))
from equiv89 import direct,features,infer,W
assert __debug__

def visible(stream,first):
    order=sorted(range(len(stream)),key=lambda i:stream[i]!=first)
    return [max(order.index(i)+1 for i in range(j+1)) for j in range(len(stream))]


def inspect():
    counts=Counter()
    total=Counter()
    for row in product(range(1,5),range(1,5),range(1,9),range(1,9)):
        a,b,x,y=row
        swap=direct(*row)
        assert swap==int(x>=a+b+2>y)==infer(W,features(*row))
        if not swap:continue
        counts['rows']+=1
        for n in range(a+b,a+b+3):
            for stream in product('AB',repeat=n):
                if not (a<=stream.count('A')<=a+1 and b<=stream.count('B')<=b+1):continue
                ab=visible(stream,'A')
                ba=visible(stream,'B')
                due=[x if job=='A' else y for job in stream]
                left=[max(0,r-d) for r,d in zip(ab,due,strict=True)]
                proposed=[max(0,r-d) for r,d in zip(ba,due,strict=True)]
                # Veto the entire request if ANY position becomes later
                # past its own deadline. Not just the position that notifies.
                veto=any(q>p for p,q in zip(left,proposed,strict=True))
                result=left if veto else proposed
                for p,q,r in zip(left,proposed,result,strict=True):
                    counts['cases']+=1
                    counts['veto']+=int(veto)
                    for k,value in [('proposed',q),('checked',r)]:
                        counts[k+('_worse' if value>p else '_better' if value<p else '_tie')]+=1
                    total['original']+=p
                    total['checked']+=r
                    assert r<=p
    assert counts['rows']==161 and counts['cases']==53430 and counts['proposed_worse']==4435
    return counts,total

if __name__=='__main__':
    counts,total=inspect()
    print(dict(counts),'checked_worse',counts['checked_worse'],dict(total))
