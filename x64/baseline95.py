"""On the Seed 94 image B, Y does not authorize even one additional worker."""
from time import sleep
from pause94_test import (r,m,pc,start,tag,volumes,propose,grant,data,verify,close)

assert __debug__


def probe(t,name,learned):
    raw=m.CASES[name][1].split()
    n=len(raw)
    body=volumes(t,name,learned,0)[0]
    with pc(t,body) as g:
        r.emit('probe',tag=t,name=name,learned=learned,n=n)
        start(g,t,name,learned)
        if learned:propose(g,0)
        grant(g,1,0,int(learned))
        old=data(g)
        for key in ('b','y'):
            g.key(key)
            sleep(.12)
            d=verify(g,5,int(learned),0)
            assert d==old
        for i in range(2,n+1):grant(g,i,0,int(learned))
        assert g.arms==n+int(learned)
        close(g)


if __name__=='__main__':
    for _ in range(2):
        for name,model in [('compat',False),('repeat94',True),('timing',True),('veto',True)]:
            probe(tag(),name,model)
