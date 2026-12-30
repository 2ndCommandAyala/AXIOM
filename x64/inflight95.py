"""Check P in the interior of a single Space grant, never an automated run."""
from time import monotonic_ns,sleep
from pause94_test import r,pc,start,tag,volumes,propose,grant,data
from device94 import tick,halt

assert __debug__


def probe(t,n):
    name='repeat94'
    body=volumes(t,name,True,0)[0]
    expected,state=volumes(t,name,True,2)
    with pc(t,body) as g:
        start(g,t,name,True)
        propose(g,0)
        grant(g,1,0,1)
        start_ns=monotonic_ns()
        g.key('spc')
        while True:
            a=tick(g)
            if a>=n:break
            assert monotonic_ns()-start_ns<6000000000
        t0=monotonic_ns()
        g.key('p')
        b=tick(g)
        t1=monotonic_ns()
        g.wait(lambda rows:rows[3].startswith((r.STEP,'PAUSED.')) and rows[15].split(': ')[-1].split()[:1]==['2'])
        sleep(.14)
        d=r.check(g,state)
        assert n<=a<=b<=d[0x23d]==8
        assert r.u32(d,0x234)==3 and r.u32(d,0x228)==1
        assert (d[0x35d],d[0x218],d[0x211]) in ((1,0,0),(0,1,5))
        r.saved(g,expected,[4,4,0,0,0])
        status=g.screen()[3]
        g.key('f10')
        receipt=halt(g,expected,[4,4,0,0,0],3)
        r.emit('inflight',tag=t,threshold=n,counts=[a,b,d[0x23d]],status=status,
            paused=d[0x35d],active=d[0x218],receipt=receipt,media=r.m.digest(expected),
            observed_us=[(u-start_ns)//1000 for u in (t0,t1)])


if __name__=='__main__':
    for _ in range(2):
        for n in (5,6,7):probe(tag(),n)
