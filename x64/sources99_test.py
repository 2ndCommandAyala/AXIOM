"""One ordinary guest per pair. No host edits to its five attached volumes."""
from device99 import (r,m,q,select,volume,fixture,machine,change,mapping,join,PIN,
                      tag,quiet,grant_source,sleep)
from history98_test import comparison,stale,TITLE
from hashlib import sha256
assert __debug__
m.CASES['still99']=('1111','A00V B00V','')
CASES=[
    ('timing','Www','timing','Ggg'),
    ('timing','WWw','timing','GWw'),
    ('timing','WMM','timing','OOO'),
    ('veto','Ww','veto','Gg'),
    ('still99','Ww','still99','Gg'),
    ('ten99','OOOOOOOOOO','ten99','Gggggggggg'),
    ('timing','WWw','timing','WGg'),
    ('timing','OOO','still99','OO')]

def pending(g):
    r.key(g,'g',r.POLICY)
    g.models+=1
    g.arms+=1
    d=q.verify(g,1,0,0)
    assert d[0x219]==8 and not d[0x21a]
    r.key(g,'esc','Cancelled.')
    q.log(g,'cancel',0,0,0)


def rejected(g):
    # An independently refused replacement must not take credit for W.
    r.key(g,'f1','Policy refused.')
    g.arms+=1
    g.models+=1
    d=q.verify(g,0,1,0)
    assert d[0x219]==8 and d[0x21a]==16 and r.u32(d,0x220)==1023
    q.log(g,'refused',0,1,0)


def end(g):
    g.key('f10')
    r.wait(g,'STOPPED. Cold boot required.')
    sleep(.06)
    assert 'HLT=1' in g.call('human-monitor-command',**{'command-line':'info registers'})
    r.safe(g)
    assert not any(g.read(0x114000,12288))
    d=q.data(g)
    assert not any(d[:0x211]) and d[0x211]==2 and not any(d[0x212:])
    assert not any('Source by grant:' in s for s in g.screen())
    r.media(g,g.bodies,g.total)
    g.terminal=True


def pair(i,plan):
    t=tag()
    r.emit('pair',id=i,tag=t)
    first=None
    with machine(t,fixture(t,k=0)[0]) as g:
        for lane,(name,path) in enumerate((plan[:2],plan[2:])):
            g.lane=lane
            # Fixture predicts the immutable request, independent of
            # whether the input row actually used the active table.
            request=name in ('timing','veto') and path[0]!='O'
            active=int(path[0]!='O')
            manual=0
            with mapping(first,path):
                q.start(g,t,name,request)
                if not i and not lane:pending(g)
                if active:grant_source(g,path[0])
                if not i and not lane:rejected(g)
                q.grant(g,1,0,active)
                if i in (1,6) or (i==2 and not lane):
                    cold=i==6
                    if cold:
                        change(g,'prefix')
                        q.start(g,t,name,request,1)
                    else:q.pause(g)
                    manual=2 if path[1]=='M' else 0
                    if not manual:
                        r.key(g,'r','Revalidate the requested order')
                        q.verify(g,0,0,int(not cold))
                        grant_source(g,path[1],int(not cold))
                    active=int(not manual)
                    r.key(g,'f4' if manual else 'r',q.ASK if manual else q.REVIEW)
                    q.log(g,'ask',8 if manual else 7,active,int(not cold))
                    r.key(g,'y',r.CONFIRM)
                    q.log(g,'resume',5,active,0)
                for k in range(2,len(path)+1):q.grant(g,k,manual,active)
                state=g.expected
                change(g,'work')
            select(g,1,r.old.OFFER,state)
            r.key(g,'r',m.ASK)
            quiet(g,state)
            r.key(g,'y',r.old.LOCAL)
            body=join(first,volume(path,t,name,request,len(path),manual,True)[0])
            r.check(g,state)
            r.saved(g,body,[0,0,2,2,1])
            change(g,'accepted')
            if not lane:first=g.bodies
        select(g,1,TITLE,state)
        z=comparison(g,state)
        stale(g,z)
        g.key('c')
        sleep(.14)
        assert g.screen()==z and q.data(g)[0x391]==46
        r.key(g,'esc',TITLE)
        assert not q.data(g)[0x391] and not any('Source by grant' in s for s in g.screen())
        assert comparison(g,state)==z
        r.emit('view',screen=z,media=m.digest(g.bodies),total=g.total)
        change(g,'compared')
        select(g,1,TITLE,state)
        assert not q.data(g)[0x391] and not any('Source by grant' in s for s in g.screen())
        assert comparison(g,state)==z
        end(g)
        r.emit('halted',returns=g.returns,total=g.total,media=m.digest(g.bodies))


if __name__=='__main__':
    r.emit('begin',pin=PIN)
    for i,plan in enumerate(CASES):pair(i,plan)
    r.emit('end')
