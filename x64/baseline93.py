"""Seed 92 only: record when F10 was submitted, not when guest code saw it."""
from time import monotonic_ns,sleep
from secrets import token_hex
import device92 as r
import record92 as m

assert __debug__


def observe(tag,role,threshold):
    step=0 if role==1 else 2
    body,state=m.sets(tag,step=step)
    final,_=m.sets(tag,step=5)
    writes=[0,0,2,2,1] if role==1 else [0,0,1,2,0]
    with r.machine(tag,body) as g:
        g.key(str(role+1))
        g.wait(lambda screen:screen[16].startswith(r.ASK[role]))
        r.key(g,'y',r.old.OFFER if role==1 else r.PART)
        r.key(g,'r',m.ASK if role==1 else 'Fill missing sectors only?')
        r.check(g,state)
        r.media(g,body,r.NONE)
        start=monotonic_ns()
        g.key('y')
        while True:
            before=g.read(0x10023d,1)[0]
            if before>=threshold:break
            assert monotonic_ns()-start<6000000000
        t0=monotonic_ns()
        g.key('f10')
        after=g.read(0x10023d,1)[0]
        t1=monotonic_ns()
        r.wait(g,'STOPPED.')
        t2=monotonic_ns()
        sleep(.04)
        assert 'HLT=1' in g.call('human-monitor-command',**{'command-line':'info registers'})
        stop=g.read(0x10023d,1)[0]
        assert threshold<=before<=after<=stop==sum(writes)
        r.media(g,final,writes)
        g.total,g.bodies,g.terminal=writes,final,True
        r.emit('baseline',tag=tag,role=role,threshold=threshold,counts=[before,after,stop],
               overlap=after<stop,observed_us=[(t-start)//1000 for t in (t0,t1,t2)],
               before=m.digest(body),after=m.digest(final),writes=writes)


if __name__=='__main__':
    r.emit('start',pin=m.PIN)
    for i in range(2):
        for role,limit in ((1,5),(2,3)):
            for n in range(1,limit):observe(token_hex(4).upper(),role,n)
    r.emit('passed',boots=12)
