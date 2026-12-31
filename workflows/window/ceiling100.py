"""What can a different binary table improve under this exact contract?"""
from pathlib import Path
from itertools import product
from collections import Counter
import sys
sys.path.insert(0,str(Path('workflows/window').resolve()))
from equiv89 import direct,features,infer,W
assert __debug__
def late(x,d):return max(0,x-d)

counts=Counter()
for row in product(range(1,5),range(1,5),range(1,9),range(1,9)):
    a,b,x,y=row
    outcomes=[]
    for da,db in product((0,1),repeat=2):
        u,v=a+da,b+db
        ab=late(u,x),late(u+v,y)
        ba=late(u+v,x),late(v,y)
        outcomes.append((ab,ba))
    legal=all(p<=q and r<=s for (q,s),(p,r) in outcomes)
    gain=legal and any(a!=b for a,b in outcomes)
    assert legal==(x>=a+b+2)
    assert gain==bool(direct(*row))==bool(infer(W,features(*row)))
    if not legal:counts['unsafe']+=1
    elif gain:counts['swapped']+=1
    else:
        counts['safe_tie']+=1
        assert min(x,y)>=a+b+2
        # With counts in the declared envelope every visible release
        # position belongs to 1..a+b+2. Even a resequencing delay or
        # an all-or-nothing veto cannot create a late notice here.
        assert all(not late(step,d) for step in range(1,a+b+3) for d in (x,y))
print(dict(counts))
