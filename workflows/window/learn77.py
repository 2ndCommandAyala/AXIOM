"""Small supervised policy proposer. The result gets no dispatch authority."""
from fractions import Fraction
from itertools import product
from pathlib import Path
import sys,json
assert __debug__

def features(a,b,da,db):
    return da-a-b,db-a-b,db-b


def fit(rows,depth=0):
    def impurity(group):
        n=sum(y for x,y in group)
        return Fraction(n*(len(group)-n),len(group))
    if depth==3 or not impurity(rows):
        return int(2*sum(y for x,y in rows)>len(rows))
    options=[]
    for j in range(3):
        for k in sorted(set(x[j] for x,y in rows))[:-1]:
            lo=[r for r in rows if r[0][j]<=k]
            hi=[r for r in rows if r[0][j]>k]
            options.append((impurity(lo)+impurity(hi),j,k,lo,hi))
    _,j,k,left,right=min(options)
    return [j,k,fit(left,depth+1),fit(right,depth+1)]


def infer(model,x):
    while isinstance(model,list):
        j,k,left,right=model
        model=left if x[j]<=k else right
    return model


if __name__=='__main__':
    costs=range(1,5)
    due=range(1,9)
    rows=[]
    for a,b,da,db in product(costs,costs,due,due):
        if (a+b+da+db)%2: continue
        # B can only finish earlier. A may move only with worst-case slack.
        target=b<=db<a+b and da>=a+b+2
        rows.append((features(a,b,da,db),target))
    assert len(rows)==512
    with Path(sys.argv[1]).open('x') as f:
        print(json.dumps(fit(rows),separators=(',',':')),file=f)
