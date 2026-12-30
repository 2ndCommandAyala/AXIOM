"""Can the ordinary image actually reach this tie with two different late counts?"""
from pathlib import Path
import sys
sys.path.insert(0,str(Path('x64').resolve()))
from two97_test import mapping,tag,r,m,q,select,one,machine,change,join,FULL,PIN,quiet,sleep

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
    select(g,1,r.old.KNOWN,state)
    g.key('f10')
    r.wait(g,'STOPPED. Cold boot required.')
    sleep(.06)
    assert 'HLT=1' in g.call('human-monitor-command',**{'command-line':'info registers'})
    r.safe(g)
    assert not any(g.read(0x114000,12288))
    assert g.total==[16,16,4,4,2] and g.returns==4
    g.terminal=True
    r.emit('end',total=g.total,media=m.digest(g.bodies),returns=g.returns)
