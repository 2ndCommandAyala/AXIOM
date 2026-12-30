from brake93_test import *
from time import sleep
for trial in range(2):
    for key in ('p','esc','f4'):
        t=tag()
        name='timing'
        initial=m.sets(t,name,k=0)[0]
        with pc(t,initial) as g:
            select(g,0,r.READY,r.ZERO)
            r.key(g,'w',r.POLICY)
            r.key(g,'y','Learned policy active.')
            intake(g,name)
            r.grant(g,name,'w',1)
            before=g.read(0x100000,4096)
            assert g.frames==[0] and before[0x2b8:0x2ba]==bytes([0,1])
            g.key(key)
            sleep(.12)
            check=g.read(0x100000,4096)
            assert check==before
            r.saved(g,g.result,g.delta)
            title=g.screen()[3]
            r.grant(g,name,'w',2)
            assert g.frames==[0,1]
            g.key('f10')
            receipt=halt(g,g.result,g.delta,3)
            r.emit('probe',key=key,tag=t,frames=g.frames,mode=check[0x211],active=check[0x218],
                   before=check[0x23d],receipt=receipt,status=title)
