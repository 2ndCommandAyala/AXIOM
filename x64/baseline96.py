"""Seed 95: one unchanged boot medium and cables across a pending offer and review."""
from device95 import (r,m,IMAGE,PIN,tag,trial as q,select,bind,quiet,halt)
from run95_test import ask,run
from contextlib import contextmanager
from time import sleep

assert __debug__


def fresh(g):
    z=g.wait(lambda z:'SEED 95' in z[2] and z[16].startswith(r.NEUTRAL))
    assert not any(z[17:]) and not any(g.deck.tag in row for row in z)
    assert g.read(0x41a,2)==g.read(0x41c,2)
    r.clear(g)
    r.media(g,g.bodies,g.total)


@contextmanager
def machine(t):
    body=m.sets(t,k=0)[0]
    with r.rig(t,body[:4],image=IMAGE) as deck:
        link=r.Ledger(deck,body)
        with r.desk.boot(IMAGE,scratch_disk=link) as g:
            g.pid,g.connection,g.deck,g.fw=g.proc.pid,g.sock,deck,link.fw
            g.total,g.returns,g.terminal,g.bodies=r.NONE,0,False,body
            r.observe(g)
            fresh(g)
            assert not g.events and g.fw.read_bytes().count(r.BOOT)==1
            yield g
            assert g.terminal and len(g.events)==2*g.returns
            r.media(g,g.bodies,g.total)
            deck.bodies=g.bodies[:4]


def change(g,case):
    before=g.fw.read_bytes()
    assert before.count(r.BOOT)==1+g.returns and len(g.events)==g.returns*2
    d=q.data(g)
    assert sum(g.delta)==d[0x23d]
    status=g.screen()[3]
    r.safe(g)
    g.bodies=g.result
    g.total=[a+b for a,b in zip(g.total,g.delta,strict=True)]
    r.key(g,'f9',r.QUESTION)
    r.clear(g)
    r.media(g,g.bodies,g.total)
    g.key('f8')
    fresh(g)
    g.returns+=1
    after=g.fw.read_bytes()
    assert after.startswith(before)
    extra=after[len(before):]
    assert all(extra.count(s)==1 for s in (r.RESUME,r.HARD,r.BOOT))
    assert extra.index(r.RESUME)<extra.index(r.HARD)<extra.index(r.BOOT)
    assert g.events==[r.RESET,r.RESET]*g.returns
    g.key('y')
    g.wait(lambda z:'SEED 95' in z[2] and z[16].startswith(r.CANCEL))
    r.clear(g)
    r.media(g,g.bodies,g.total)
    r.emit('reset96',tag=g.deck.tag,case=case,role=g.role,status=status,offer=d[0x35f],
           debits=d[0x361],arms=r.u32(d,0x234),writes=g.delta,total=g.total,
           returns=g.returns,media=m.digest(g.bodies))


def idle(g):
    d=q.data(g)
    assert not any(d[0x35d:0x362]) and not d[0x23d]
    assert not r.u32(d,0x234) and d[0x2a4]==5 and g.delta==r.NONE
    r.media(g,g.result,g.total)


def probe(t):
    r.emit('begin96',tag=t,pin=PIN)
    with machine(t) as g:
        q.start(g,t,'compat',False)
        g.n=8
        g.spent=0
        q.grant(g,1,0,0)
        run(g,True,active=0)
        ask(g)
        change(g,'pending-run')
        q.start(g,t,'compat',False,5)
        g.spent=0
        for key in ('y','b','y','spc'):
            g.key(key)
            sleep(.09)
            idle(g)
        q.resume(g,'plain',0)
        idle(g)
        # Single-step call pattern after reset uses cumulative media accounting.
        for k in (6,7,8):
            q.grant(g,k,0,0)
        change(g,'complete')
        full,state=m.sets(t)
        assert g.bodies==full
        select(g,0,r.COMPLETE,state)
        q.demand(g,state)
        change(g,'inspection')
        select(g,1,r.old.OFFER,state)
        r.key(g,'r',m.ASK)
        quiet(g,state)
        change(g,'pending-review')
        select(g,1,r.old.OFFER,state)
        g.key('y')
        quiet(g,state)
        r.key(g,'r',m.ASK)
        r.key(g,'y',r.old.LOCAL)
        r.check(g,state)
        sealed=m.sets(t,step=5)[0]
        r.saved(g,sealed,[0,0,2,2,1])
        change(g,'accepted')
        select(g,1,r.old.KNOWN,state)
        for k in ('r','y','b','y'):
            g.key(k)
            quiet(g,state)
        assert g.total==[16,16,2,2,1]
        g.key('f10')
        # Only the last role is represented in the terminal receipt.
        g.wait(lambda z:z[3]=='STOPPED. Cold boot required.')
        sleep(.05)
        r.safe(g)
        r.media(g,sealed,g.total)
        assert not any(g.read(0x114000,12288))
        d=q.data(g)
        assert not any(d[:0x211]) and d[0x211]==2 and not any(d[0x212:])
        assert 'HLT=1' in g.call('human-monitor-command',**{'command-line':'info registers'})
        g.terminal=True
        r.emit('closed96',tag=t,returns=g.returns,writes=g.total,media=m.digest(sealed))


if __name__=='__main__':
    bind()
    for _ in range(2):probe(tag())
