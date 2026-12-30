"""Positive, negative and continuity controls; never included in the score."""
import secrets
import device88 as r
from record83 import files as legacy
from unseen88_test import run

assert __debug__
# Name, header, reports, expected first new violation, expected old position.
CASES=[
    ('critical','1141','A09C B00C',1,0),
    ('conflict','2151','A03V A03C B00F',2,0),
    ('stale','2151','A03V A02C B00F',2,0),
    ('repeat','2151','A03C A03C B00F',1,0),
    ('both','1141','A09C B00C B01V',1,2),
    ('preserved','1141','A09F B00C',0,0),
    ('protected','3386','B62F A55F A56V B62F A57C B63F B66D A58F',5,0),
]


def refusal(tag,name,label,bodies):
    with r.machine(tag,bodies) as g:
        for role in (0,1,2):
            with r.visit(g,name+'/'+label+'/'+str(role),role,r.REFUSE,action='stop' if role==2 else 'f8'):
                for key in ('w','y','d','r','y','spc'):g.key(key)
                r.check(g,r.ZERO)
                r.saved(g,bodies,r.NONE)


def recovery(tag):
    name='preserved'
    blank=r.files(tag,name,'w',0)[0]
    part,h=r.files(tag,name,'w',1)
    end,s=r.files(tag,name,'w',progress=4)
    assert part==legacy(tag,name,'w',1)[0] and end==legacy(tag,name,'w',progress=4)[0]
    with r.machine(tag,blank) as g:
        with r.visit(g,'hidden',0,r.READY):
            r.start(g,name,'w')
            r.grant(g,name,'w',1)
            assert g.frames==[1] and not any(g.screen()[16:21])
        assert g.deck.bodies==part
        with r.visit(g,'locked',0,r.LOCK,h):
            assert not any(g.screen()[16:21])
            g.key('y')
            g.key('spc')
            r.key(g,'r','Revalidate')
            r.saved(g,part,r.NONE)
            r.activate(g,'w')
            r.key(g,'r','Resume this checked')
            r.key(g,'y',r.CONFIRM)
            r.saved(g,part,r.NONE)
            r.grant(g,name,'w',2,1)
            assert g.frames==[0]
        with r.visit(g,'resumed-review',1,r.old.OFFER,s):r.accept(g,name,'w')
        assert g.deck.bodies==end
        with r.visit(g,'resumed-sealed',2,r.SEALED,s,'stop'):g.key('r')
    # Supported predecessor: accepted, interrupted and sealed media.
    for n in range(1,4):
        old=legacy(tag,name,'w',progress=n)[0]
        with r.machine(tag,old) as g:
            with r.visit(g,'repair/'+str(n),2,r.PART,s):
                r.key(g,'r','Fill missing sectors only?')
                r.saved(g,old,r.NONE)
                r.key(g,'y',r.DONE)
                r.saved(g,end,[0,0,2-(n+1)//2,2-n//2])
            with r.visit(g,'sealed/'+str(n),1,r.old.KNOWN,s,'stop'):g.key('y')


def main():
    tags=[]
    while len(tags)<len(CASES)+1:
        v=secrets.token_hex(4).upper()
        if v not in tags:tags.append(v)
    r.emit('start',pin=r.PIN,tags=tags)
    for tag,(name,row,raw,new,old) in zip(tags,CASES):
        r.CASES[name]=row,raw,'w'
        assert r.files(tag,name,'w')[1][24]==new
        assert legacy(tag,name,'w')[1][24]==old
        run(tag,name,row,raw,'w')
    # These are deterministic predecessor fixtures, never user disks.
    for i in (0,4,6):
        tag=tags[i]
        name=CASES[i][0]
        refusal(tag,name,'incomplete',legacy(tag,name,'w',1)[0])
        for n in range(5):
            refusal(tag,name,'prior'+str(n),legacy(tag,name,'w',progress=n)[0])
    recovery(tags[-1])
    r.emit('passed',visits=r.N)


if __name__=='__main__':main()
