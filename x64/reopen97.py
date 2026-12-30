"""Cold reopen a sealed synthetic batch. Test the boundaries of the old format."""
from pathlib import Path
import sys
from time import sleep
sys.path.insert(0,str(Path('x64').resolve()))
import paired96_test as candidate
from device96 import pc,select,r,m,quiet,halt,tag
candidate.mount()
def check(t,body,state,case,role):
    with pc(t,body) as g:
        label=r.SEALED if role==2 else r.old.KNOWN
        select(g,role,label,state)
        for key in ('d','1','1','4','1','ret','r','y','b','y','spc'):
            g.key(key)
            sleep(.065)
        quiet(g,state)
        r.media(g,body,r.NONE)
        assert g.screen()[3].startswith(label),g.screen()[3]
        g.key('f10')
        receipt=halt(g,body,r.NONE,0)
        r.emit('sealed',case=case,role=role,tag=t,receipt=receipt,media=m.digest(body),label=label)
for place in (None,21):
    t=tag()
    body,state=m.sets(t,step=5)
    assert all(len(b)==2048*512 and not any(b[21*512:]) for b in body)
    if place:
        # A complete different batch simply copied after the journal. Check that
        # this does not constitute authorization to move past the sealed first one.
        other=m.sets(t,'other',step=5)[0]
        assert other!=body
        body=tuple(v[:21*512]+w[:21*512]+v[42*512:] for v,w in zip(body,other,strict=True))
    for role in range(3):check(t,body,state,'tail' if place else 'ordinary',role)
