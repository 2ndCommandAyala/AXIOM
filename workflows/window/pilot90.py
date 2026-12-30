"""Development-only opportunity and cost accounting. No held-out draw."""
from collections import Counter
from random import Random


def streams(seed,number,start,change):
    r=Random(seed)
    for _ in range(number):
        mode=r.randrange(2)
        history=r.randrange(2)
        for position in range(5):
            if r.randrange(100)<change:mode^=1
            flip=mode if r.randrange(100)<start else 1-mode
            next_request=(history&1)^flip
            if position==4:
                yield history,next_request
            history=(history<<1)|next_request


def majority(h):
    # Last request plus a strict majority of four prior changes.
    return (h&1)^int(((h^(h>>1))&15).bit_count()>2)


def train():
    seen=Counter(streams(90001,4096,85,10))
    assert all(seen[x,y]>0 for x in range(32) for y in range(2))
    return tuple(int(seen[x,1]>seen[x,0]) if seen[x,1]!=seen[x,0] else x&1 for x in range(32))


def summary():
    table=train()
    print('training only: model differs from majority on',sum(t!=majority(i) for i,t in enumerate(table)),'of 32 prefixes')
    for label,start,change in [('persistent',85,10),('drift',75,30),('independent',50,10)]:
        rows=list(streams(90002,512,start,change))
        hits=[sum(f(x)==y for x,y in rows) for f in
              (lambda h:h&1,lambda h:1-(h&1),majority,table.__getitem__)]
        print(label,'illustrative hits per 512: last, other, majority, learned',hits,
              'summary worker grants including misses:',[1024-h for h in hits],
              'on demand only:',len(rows))
        assert all(len(rows)<=1024-n<=1024 for n in hits)


if __name__=='__main__':summary()
