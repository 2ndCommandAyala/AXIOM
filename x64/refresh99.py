"""Distinguish a stable snapshot from a completed disk verification."""
from time import monotonic_ns
from device99 import r,m,q,pc,select,volume,join,tag,PIN,sleep
from history98_test import comparison,TITLE,finish
assert __debug__
devices=('vol0','vol1','vol2','vol3','check')
def samples(g):
    data={x['device']:x['stats'] for x in g.call('query-blockstats') if x.get('device')}
    return [data[k]['rd_operations'] for k in devices]


def run():
    t=tag()
    first=volume('WMM',t,'timing',True,3,2,True)[0]
    second,state=volume('OOO',t,'timing',False,3,0,True)
    body=join(first,second)
    with pc(t,body) as g:
        g.lane=1
        select(g,1,TITLE,state)
        z=comparison(g,state)
        r.emit('visible',pin=PIN,tag=t,media=m.digest(body),screen=z)
        assert q.data(g)[0x391:0x393]==bytes([46,0])
        for j in range(6):
            before=samples(g)
            t0=monotonic_ns()
            g.key('c')
            seen=0
            while True:
                assert g.screen()==z
                seen+=1
                reads=[a-b for a,b in zip(samples(g),before,strict=True)]
                flag=q.data(g)[0x391:0x393]
                assert flag[0]==46
                now=monotonic_ns()-t0
                assert now<6000000000 and sum(reads)<=442
                if sum(reads)==442 and flag[1]==0:break
                sleep(.007)
            assert seen and all(reads) and not any(q.data(g)[0x392:])
            assert g.screen()==z
            r.media(g,body,r.NONE)
            r.emit('refresh',index=j,reads=reads,samples=seen,us=now//1000,writes=g.total)
        receipt=finish(g)
        r.emit('end',receipt=receipt,media=m.digest(body))

if __name__=='__main__':run()
