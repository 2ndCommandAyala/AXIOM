"""Time the same operating path for O, W, compact G. Synthetic media only."""
from device100 import (r,m,q,tag,fixture,machine,select,propose,end,RESTORE,quiet,
                       change,now,PIN,sha256,Path)
from contextlib import contextmanager
from record99 import version
from record83 import both
import sys
from draw100 import read
assert __debug__
FIXED=[
 dict(name='benefit',header='1141',events='B00F A00V B01F',arms='OWG'),
 dict(name='refused',header='1141',events='A00V B00F B01F',arms='GWO'),
 dict(name='critical',header='1141',events='A09C B00C',arms='WGO'),
 dict(name='withdraw',header='1141',events='B00F A00V B01F',arms='WG'),
]

def expected(t,name,k,path,sealed=False):
    # Formatting a synthetic expected sector never changes a guest disk.
    volumes,state=m.sets(t,name,k=k,step=5 if sealed else 0)
    result=[]
    for v in version(volumes,path):
        b=bytearray(v)
        for i in range(512,10752,512):
            if any(v[i:i+512]):
                assert v[i:i+4]==b'AX99'
                b[i:i+512]=both(b'AXA0'+v[i+4:i+256])
        result.append(bytes(b))
    return tuple(result),state

@contextmanager
def reference(t,name,path):
    # Precompute expected bytes before the timer. Grant decisions are
    # made entirely by the guest; equality checks and I/O are timed.
    n=len(path)
    refs=[expected(t,name,k,path) for k in range(n+1)]
    sealed=expected(t,name,n,path,True)
    assert refs[-1][1]==sealed[1]
    def physical(label,case,active,k,manual=0):
        assert (label,case,active,manual)==(t,name,path[0]!='O',0)
        return refs[k]
    old=q.volumes,q.select
    q.volumes,q.select=physical,select
    try:yield refs[0][0],sealed[0]
    finally:q.volumes,q.select=old

def trial(row,arm):
    t=tag()
    name=row['name']
    restore=name=='withdraw'
    active=arm!='O' and not restore
    path=(arm+arm.lower()*(len(row['events'].split())-1) if active else 'O'*len(row['events'].split()))
    m.CASES[name]=row['header'],row['events'],'w' if active else ''
    r.emit('trial',name=name,arm=arm,tag=t)
    with reference(t,name,path) as (empty,sealed),machine(t,empty) as g:
        q.start(g,t,name,active)
        begin=now()
        if arm!='O':propose(g,arm.lower())
        if restore:
            r.key(g,'f4',RESTORE)
            q.log(g,'withdraw',0,0,0)
        for k in range(1,len(path)+1):q.grant(g,k,0,int(active))
        state=g.expected
        change(g,'work')
        select(g,1,r.old.OFFER,state)
        r.key(g,'r',m.ASK)
        quiet(g,state)
        r.key(g,'y',r.old.LOCAL)
        us=(now()-begin)//1000
        r.check(g,state)
        r.saved(g,sealed,[0,0,2,2,1])
        r.emit('accepted',status=g.screen()[3],media=m.digest(sealed),writes=g.delta,
               arms=r.u32(q.data(g),0x234),us=us)
        change(g,'accepted')
        select(g,1,r.old.KNOWN,state)
        r.key(g,'r',r.old.KNOWN)
        g.key('y')
        quiet(g,state)
        r.emit('closed',status=g.screen()[3],media=m.digest(g.bodies),writes=g.delta,
               arms=r.u32(q.data(g),0x234))
        end(g)

if __name__=='__main__':
    arg,=sys.argv[1:]
    if arg=='fixed':
        plans=FIXED
        commitment='fixed'
    else:
        plans=read(arg)['rows']
        commitment=sha256(Path(arg).read_bytes()).hexdigest()
    r.emit('begin',pin=PIN,commitment=commitment)
    for row in plans:
        for arm in row['arms']:trial(row,arm)
    r.emit('end')
