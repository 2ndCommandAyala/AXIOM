"""Host-only: can the frozen W choices distinguish learned from direct advice?"""
from itertools import product
from pathlib import Path
from hashlib import sha256
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from draw87 import W,infer,features

assert __debug__


def direct(a,b,x,y):
    benefit=False
    for da,db in product((0,1),repeat=2):
        u,v=a+da,b+db
        # Simulate the two orders without using the model or training label.
        ab=max(0,u-x),max(0,u+v-y)
        ba=max(0,u+v-x),max(0,v-y)
        if any(p>q for p,q in zip(ba,ab)):return 0
        benefit |= any(p<q for p,q in zip(ba,ab))
    return int(benefit)


def compare():
    rows=list(product(range(1,5),range(1,5),range(1,9),range(1,9)))
    table=bytes(infer(W,features(*r)) for r in rows)
    formula=bytes(direct(*r) for r in rows)
    assert sha256(table).hexdigest()=='531e96ae29cdb8562d571ee1bd06c1cb89dc14dfb9b891eee3ffe2dbf8b62d5f'
    different=[r for r,a,b in zip(rows,table,formula) if a!=b]
    print('W and direct: rows, W swaps, direct swaps, differences',
          len(rows),sum(table),sum(formula),len(different))
    print('different on even / odd rows:',sum(sum(r)%2==0 for r in different),
          sum(sum(r)%2==1 for r in different))


if __name__=='__main__':compare()
