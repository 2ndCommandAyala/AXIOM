"""Can the ordinary image actually reach this tie with two different late counts?"""
from pathlib import Path
import sys
sys.path.insert(0,str(Path('x64').resolve()))
from device98 import tag,r,m,q,select,one,machine,change,join,PIN,quiet,sleep
from history98_test import comparison,stale,TITLE
import two97_test as prior_driver
prior_driver.select=select
from two97_test import mapping,FULL
assert __debug__
t=tag()
name='tie98'
m.CASES[name]=('1142','A00D B01F B02V A03D','w')
prior=None
r.emit('tie',tag=t,pin=PIN)
with machine(t,m.sets(t,k=0)[0]) as g:
    for lane in (0,1):
        g.lane=lane
        with mapping(prior):
            q.start(g,t,name,True)
            q.propose(g,0)
            q.grant(g,1,0,1)
            q.pause(g)
            active=q.resume(g,'renew' if lane else 'manual',1)
            manual=0 if lane else 2
            for i in range(2,5):q.grant(g,i,manual,active)
            state=g.expected
            assert state[24:26]==bytes([0,1])
            assert list(state[37:62:8])==([3,3,3,4] if lane else [2,2,4,4])
            assert state[23]==2
            assert list(state[131:136:4])==([3,3] if lane else [2,4])
            change(g,'work')
        select(g,1,r.old.OFFER,state)
        r.key(g,'r',m.ASK)
        quiet(g,state)
        r.key(g,'y',r.old.LOCAL)
        target=join(prior,one(t,name,True,4,manual,True)[0])
        r.check(g,state)
        r.saved(g,target,FULL)
        change(g,'accepted')
        if not lane:prior=g.bodies
    select(g,1,TITLE,state)
    z=comparison(g,state)
    stale(g,z)
    r.emit('result',screen=z,media=m.digest(g.bodies),total=g.total)
    change(g,'compared')
    g.lane=0
    select(g,1,r.old.KNOWN,one(t,name,True,4,2,True)[1])
    assert not any('late steps' in x for x in g.screen())
    g.key('c')
    sleep(.07)
    assert not q.data(g)[0x391] and not any('late steps' in x for x in g.screen())
    r.media(g,target,g.total)
    g.key('f10')
    r.wait(g,'STOPPED. Cold boot required.')
    sleep(.06)
    assert 'HLT=1' in g.call('human-monitor-command',**{'command-line':'info registers'})
    r.safe(g)
    assert not any(g.read(0x114000,12288))
    assert g.total==[16,16,4,4,2] and g.returns==5
    g.terminal=True
    r.emit('end',total=g.total,media=m.digest(g.bodies),returns=g.returns)
