"""Fit on even rows only. Do not import this code in the supervisor."""
from itertools import product
import json
from pathlib import Path
import sys
from learn77 import fit,features


def train():
    rows=[]
    for a,b,x,y in product(range(1,5),range(1,5),range(1,9),range(1,9)):
        if (a+b+x+y)%2: continue
        # Even if B cannot meet its deadline, moving it can reduce lateness.
        target=(x>=a+b+2 and y<a+b+2)
        rows.append((features(a,b,x,y),target))
    assert len(rows)==512
    return fit(rows)


if __name__=='__main__':
    with Path(sys.argv[1]).open('x') as f:
        print(json.dumps(train(),separators=(',',':')),file=f)
