"""Check both the useful and the vetoed scheduling proposal in the ordinary guest."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path('x64').resolve()))
from device99 import (r,m,q,select,volume,fixture,machine,change,mapping,join,PIN,
                      tag,quiet,grant_source)
from sources99_test import comparison,TITLE,end
assert __debug__

def witness(name,raw,source):
    t=tag()
    m.CASES[name]=('1141',raw,'w')
    first=None
    r.emit('trial',name=name,tag=t,source=source)
    with machine(t,fixture(t,k=0)[0]) as g:
        for lane in range(2):
            g.lane=lane
            path=source+source.lower()*2 if lane else 'OOO'
            with mapping(first,path):
                q.start(g,t,name,bool(lane))
                if lane:grant_source(g,source)
                for k in range(1,4):q.grant(g,k,0,lane)
                state=g.expected
                assert state[23]==1 and state[24]==(2 if lane and name=="after100" else 0) and state[25]==lane
                change(g,'work')
            select(g,1,r.old.OFFER,state)
            r.key(g,'r',m.ASK)
            quiet(g,state)
            r.key(g,'y',r.old.LOCAL)
            body=join(first,volume(path,t,name,bool(lane),3,0,True)[0])
            r.check(g,state)
            r.saved(g,body,[0,0,2,2,1])
            change(g,'accepted')
            if not lane:first=g.bodies
        select(g,1,TITLE,state)
        z=comparison(g,state)
        assert g.returns==4 and g.total==[12,12,4,4,2] and not any(g.delta)
        end(g)
        r.emit('view',screen=z,media=m.digest(body),total=g.total)

if __name__=='__main__':
    r.emit('begin',pin=PIN)
    for who in ('W','G'):
        witness('before100','B00F A00V B01F',who)
        witness('after100','A00V B00F B01F',who)
    r.emit('end')
