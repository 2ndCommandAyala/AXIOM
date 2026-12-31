"""Read the same saved prefix twice and try each explicit new source separately."""
from pathlib import Path
from hashlib import sha256
from struct import unpack_from
from history99 import q,r,m,select,change,one,pc,tag,quiet,PIN,IMAGE,PROGRAMS,mapping,close

assert __debug__
t=tag()
body,state=one(t,'timing',True,1)
final=[]
for key in ('w','g'):
    code,name,file,pin=PROGRAMS[key]
    prog=(Path('build')/file).read_bytes()
    assert prog in IMAGE and sha256(prog).hexdigest()==pin
    r.emit('prefix',tag=t,key=key,pin=PIN,media=m.digest(body))
    with pc(t,body) as g:
        with mapping(None):
            q.start(g,t,'timing',True,1)
            r.key(g,'r','Revalidate the requested order')
            q.verify(g,0,0,0)
            r.key(g,key,r.POLICY)
            g.models=g.arms=1
            d=q.verify(g,1,0,0)
            assert d[0x219]==code==r.u32(d,0x204)
            vec,err,ip,cs,flags,sp,ss,value=unpack_from('<8Q',d,0x100)
            off=ip-0x110000
            assert (vec,err,cs,ss,value)==(32,0,51,59,1024)
            assert 2<=off<=len(prog) and prog[off-2:off]==bytes([205,32])
            r.key(g,'y',name+' policy active.')
            a=q.verify(g,0,1,0)
            assert a[0x21a]==code and r.u32(a,0x238)==2
            assert g.screen()[5].startswith('Policy: '+name.lower())
            r.emit('active',program=pin,code=code,offset=off,table=sha256(a[0x400:0x800]).hexdigest(),
                   status=g.screen()[5],checks=r.u32(a,0x238))
            r.key(g,'r',q.REVIEW)
            q.log(g,'ask-renew',7,1,0)
            r.key(g,'y',r.CONFIRM)
            q.log(g,'resume-renew',5,1,0)
            for k in (2,3):q.grant(g,k,0,1)
            end=one(t,'timing',True,3)[0]
            assert g.result==end
            final.append(r.actual(g))
            close(g,end,[4,4,0,0,0],3)
assert final[0]==final[1]
r.emit('equal',tag=t,disks=5,bytes_per_point=sum(map(len,final[0])))
