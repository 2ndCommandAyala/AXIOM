"""Operating controls, not part of the scored draw."""
from device100 import PIN,r,m,q,tag,fixture,machine,select,blank,propose,end,RESTORE,quiet,change
from record99 import volume
assert __debug__

def challenge(p):
    t=tag()
    other='g' if p=='w' else 'w'
    r.emit('challenge',tag=t,inc=p)
    with machine(t,fixture(t,k=0)[0]) as g:
        blank(g)
        propose(g,p,cancel=True)
        propose(g,p)
        propose(g,other,p)
        for i in range(1,5):propose(g,other,p,i)
        r.key(g,'f4',RESTORE)
        q.log(g,'withdraw',0,0,0)
        change(g,'withdrawn')
        blank(g)
        q.log(g,'cold',0,0,0)
        end(g)

def old():
    t=tag()
    body=volume('Ggg',t,'timing',True,3,0,True)[0]
    for role in range(3):
        with machine(t,body) as g:
            select(g,role,r.REFUSE,bytes(168))
            for key in ('r','y','w','y','d','spc'):g.key(key)
            quiet(g,bytes(168))
            r.emit('legacy',role=role,tag=t,status=g.screen()[3],writes=g.delta,media=m.digest(body))
            end(g)

if __name__=='__main__':
    r.emit('begin',pin=PIN)
    for p in 'wg':challenge(p)
    old()
    r.emit('end')
