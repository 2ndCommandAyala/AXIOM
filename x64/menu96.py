"""What does the menu key do during a grouped run? Unchanged Seed 95."""
from time import monotonic_ns,sleep
from device95 import r,m,tag,trial as q,bind,tick,PIN
from run95_test import begin,ask

assert __debug__


def probe(n):
    with begin('menu','compat') as g:
        ask(g)
        start=monotonic_ns()
        g.key('y')
        while True:
            a=tick(g)
            if a>=n:break
            assert monotonic_ns()-start<8000000000
        before=g.screen()[10]
        g.key('f9')
        b=tick(g)
        z=g.wait(lambda rows:rows[3].startswith(r.QUESTION) or
                 (rows[3].startswith(r.STEP) and rows[15].split(': ')[-1].split()[:1]==['5']))
        sleep(.12)
        c=tick(g)
        assert n<=a<=b<=c<=20
        assert c%4==0
        k=c//4
        body,state=m.sets(g.config[0],k=k)
        r.saved(g,body,[c//2,c//2,0,0,0])
        pending=z[3].startswith(r.QUESTION)
        if pending:
            r.clear(g)
        else:
            d=r.check(g,state)
            assert d[0x361]==k-1 and not any(d[0x35d:0x361]) and r.u32(d,0x234)==k
        r.emit('menu96',tag=g.config[0],pin=PIN,threshold=n,counts=[a,b,c],
               legend=before,status=z[3],menu=pending,media=m.digest(body),writes=g.delta)
        if not pending:
            g.arms=k
            q.close(g)
        else:
            g.key('f10')
            r.wait(g,'STOPPED. Cold boot required.')
            g.total,g.bodies,g.terminal=g.delta,g.result,True


if __name__=='__main__':
    bind()
    for _ in range(2):
        for threshold in (5,10,15):probe(threshold)
