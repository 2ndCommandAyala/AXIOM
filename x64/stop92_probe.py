"""Exploratory baseline only. A single QMP key group, not an interrupt clock."""
from secrets import token_hex
from time import sleep
from outside92_test import r,m,C,PROMPT,intake

assert __debug__


def probe(role,reverse):
    tag=token_hex(4).upper()
    step=2 if role==2 else 0
    before,state=m.sets(tag,k=0 if role==0 else None,step=step)
    confirm='y' if role else 'ret'
    keys=('f10+'+confirm) if reverse else (confirm+'+f10')
    with r.machine(tag,before) as g:
        g.role,g.review=role,role!=0
        g.key(str(role+1))
        g.wait(lambda rows:rows[16].startswith(r.ASK[role]))
        r.key(g,'y',(r.READY,r.old.OFFER,r.PART)[role])
        r.check(g,state)
        if role:r.key(g,'r',m.ASK if role==1 else PROMPT)
        else:intake(g,C)
        r.media(g,before,r.NONE)
        g.key(keys)
        r.wait(g,'STOPPED.')
        sleep(.05)
        regs=g.call('human-monitor-command',**{'command-line':'info registers'})
        assert 'HLT=1' in regs
        after=r.actual(g)
        delta=[sum(1 for j in range(0,len(x),512) if x[j:j+512]!=y[j:j+512])
               for x,y in zip(before,after,strict=True)]
        r.media(g,after,delta)
        expected=before if reverse or role==0 else m.sets(tag,step=5)[0]
        assert after==expected
        assert delta==(r.NONE if reverse or role==0 else [0,0,2,2,1] if role==1 else [0,0,1,2,0])
        print(('dispatch','review','repair')[role],keys,delta,'halted',flush=True)
        g.total,g.bodies,g.terminal=delta,after,True


if __name__=='__main__':
    for i in range(2):
        for role in range(3):
            for reverse in (True,False):probe(role,reverse)
