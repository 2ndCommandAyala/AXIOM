"""Only key events enter a guest. The SQLite comparator runs separately."""
import json,secrets,sys
from pathlib import Path
from time import monotonic_ns
from struct import unpack_from
from hashlib import sha256
import device89 as r
from propose89_test import propose,snapshot
from replace79_test import NEW,EMPTY,RESTORE
from arrival80_test import encode
from draw87 import load

assert __debug__


def table(g,active,pending=EMPTY):
    d=g.read(0x100000,4096)
    assert d[0x400:0x800]==active and d[0x800:0xc00]==pending
    assert d[0x218]==int(active!=EMPTY)
    r.safe(g)


def run(tag,name,row,raw,phase):
    events=raw.split()
    n=len(events)
    r.CASES[name]=row,raw,'w'
    # The journal records only the request, not a source or permission.
    model='w' if phase in ('w','g') else ''
    source=phase[-1] if phase!='ab' else ''
    approval=int(phase!='ab')
    case=name+'/'+phase
    blank=r.files(tag,name,model,0)[0]
    final,state=r.files(tag,name,model,progress=4)
    with r.machine(tag,blank) as g:
        with r.visit(g,case+'/dispatch',0,r.READY):
            table(g,EMPTY)
            policy_us=0
            if approval:
                t=monotonic_ns()
                propose(g,case,source)
                policy_us=(monotonic_ns()-t)//1000
                if phase.startswith('restore'):
                    r.key(g,'f4',RESTORE)
                    table(g,EMPTY)
            r.saved(g,blank,r.NONE)
            active=NEW if model else EMPTY
            r.key(g,'d','Enter header')
            text=row+'0'+encode(events)
            g.type(text)
            g.wait(lambda v:v[14]=='Input: '+text)
            table(g,active)
            snapshot(g,source if model else '')
            r.saved(g,blank,r.NONE)
            r.emit('intake',case=case,tag=tag,text=text,policy_us=policy_us,
                   table=sha256(active).hexdigest(),activated=approval)
            for k in range(1,n+1):
                bodies,s=r.files(tag,name,model,k)
                t=monotonic_ns()
                r.key(g,'ret' if k==1 else 'spc',r.COMPLETE if k==n else r.STEP,k)
                us=(monotonic_ns()-t)//1000
                d=g.read(0x100000,4096)
                off=0xc00+96*(k-1)
                fields=unpack_from('<10QHBBIBB2xI',d,off)
                vec,err,rip,cs,flags,sp,ss,val,code,stack,ticks,job,pos,arg,ok,late,arm=fields
                r.emit('grant',case=case,k=k,frame=[pos,job,arg,vec,val,ok,late,arm,ticks],
                       state=d[0x2a0:0x348].hex(),writes=d[0x23d],us=us)
                assert (err,cs,ss,sp)==(0,51,59,0x113000)
                assert 0x110000<=rip<0x111000 and flags&0x3000==0
                assert code&~0x60==0x110005 and stack&~0x60==(1<<63)|0x112007
                assert (pos,job,arg)==(s[6],s[32+pos*8],s[33+pos*8]+1+256*s[34+pos*8])
                assert (vec,val,ok,late,arm)==(32,s[35+8*pos]-1,1,0,k+approval)
                assert 0<ticks<=59659 and not any(d[off+96:])
                assert r.u32(d,0x234)==arm and d[0x23d]==4*k
                assert d[0x2a0:0x348]==s,(case,k)
                r.check(g,s)
                if s[24]:assert g.screen()[8].endswith("protects report (hex) %X"%s[24])
                table(g,active)
                snapshot(g,source if model else '')
                g.frames.append(pos)
                r.saved(g,bodies,[2*k,2*k,0,0])
            assert sorted(g.frames)==list(range(n))
        with r.visit(g,case+'/review',1,r.old.OFFER,state):
            r.accept(g,name,model)
            assert g.result==final
        with r.visit(g,case+'/duplicate',1,r.old.KNOWN,state,'stop'):
            for key in ('r','y','spc'):g.key(key)
            g.wait(lambda a:a[3].startswith(r.old.KNOWN))
            r.check(g,state)
            r.saved(g,final,r.NONE)


def main(path):
    data=load(path) if path else dict(shifts=[])
    cases=[]
    for key,raw in [('gain','B00C A09F'),('critical','A09C B00C')]:
        cases.extend((key,'1141',raw,p) for p in ('ab','w','g'))
    cases.extend(('restore','1141','B00C A09F',p) for p in ('restore-w','restore-g'))
    orders=(('ab','w','g'),('g','w','ab'),('w','g','ab'),
            ('ab','g','w'),('g','ab','w'),('w','ab','g'))
    cases.extend((key,row,raw,p) for i,(key,row,raw) in enumerate(data['shifts'])
                 for p in orders[i%6])
    tags=[]
    while len(tags)<len(cases):
        t=secrets.token_hex(4).upper()
        if t not in tags:tags.append(t)
    r.emit('start',pin=r.PIN,tags=tags,inputs=data)
    for tag,args in zip(tags,cases):
        run(tag,*args)
    r.emit('passed',sessions=len(cases),visits=r.N)


if __name__=='__main__':
    if len(sys.argv)!=2:sys.exit('usage: advice89_test.py INPUTS.json | controls')
    main(None if sys.argv[1]=='controls' else Path(sys.argv[1]))
