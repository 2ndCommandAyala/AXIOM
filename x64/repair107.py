"""Boot the ordinary supervisor without a rule disk for a freshly approved repair.
A missing book is not a rescue-kernel identity. Check this setup separately.
"""
from time import monotonic_ns as now
from save107_test import e,p,d,c,v,a,F10,WARNING,MEDIA,PINS,writes,sample

def repair(b):
    dev=e.Media()
    dev.lab,dev.recovery,dev.skip=b,True,None  # omit the first device
    i=len(b.boots)
    b.wire=b.root/f'original{i}.sock'
    dev.trace=b.root/f'original{i}.txt'
    first=b.n
    log=dict(side='ordinary',book=False,skip=None,image=PINS['save'],keys=[],before=b.snapshot())
    b.boots.append(log)
    start=now()
    with p.desk.boot(MEDIA['save'],scratch_disk=dev) as g:
        g.probes=0
        def key(k):
            log['keys'].append(k)
            g.key(k)
        def record(op,data):
            devices={z['device'] for z in g.call('query-blockstats') if z.get('device')}
            assert {'vol0','vol1','mail'}<=devices and not {'book','seen'}&devices
            actual=writes(g)
            assert actual==[sum(j%2==drive for j in range(first,b.n)) for drive in (0,1)]
            assert i==len(b.boots)-1 and b.boots[i] is log
            b.events.append([i,op,actual+[0],b.snapshot(),data])
        _,rows=p.wait(g,16,'INSPECT')
        log['ready']=now()-start
        assert 'SEED 107' in rows[0] and 'F8 original. F3 compiler.' in rows[20]
        assert not any(p.observe(g)) and sample(g)==[0,16]+[0]*8
        e.quiet(g)
        record('inspect',rows[4:18])
        key('f8')
        _,check=p.wait(g,17,'START ORIGINAL')
        assert rows[4:18]==check[4:18] and 'Y selects original only.' in check[20]
        assert 'Esc withdraws. F10 stops.' in check[20]
        e.quiet(g)
        record('f8',check[4:18])
        t=now()
        key('y')
        c.verify(g,v.Model(v.ADMITTED[:b.n//4]))
        log['choice']=now()-t
        e.quiet(g)
        record('original',list(p.observe(g)[:10]))
        if first<4:
            for action in ('esc','y'):
                key('f7')
                _,r=p.wait(g,11,'PENDING')
                assert r[6].split()==c.label('b',0) and r[8]=='CRITICAL'
                assert r[10].split()==f'Verified writes out of 4: {first}'.split()
                record('pending',[r[6],r[8],r[10]])
                key(action)
                if action=='y':b.n=4
                c.verify(g,v.Model(v.ADMITTED[:b.n//4]))
                record(action,list(p.observe(g)[:10]))
        assert b.n==4
        key('f10')
        d.halt(g,F10)
        assert g.screen()[2]==WARNING and sample(g)[:8]==[0]*7+[1]
        e.quiet(g)
        record('halt',[g.screen()[5]])
        log.update(writes=writes(g)+[0],probes=g.probes,after=b.snapshot())
    log.update(elapsed=now()-start,tx=a.traffic(dev.trace))
    assert not log['tx']
