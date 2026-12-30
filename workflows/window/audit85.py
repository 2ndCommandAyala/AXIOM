"""Offline audit of fixed-attachment and overlay-backed QEMU observations."""
import json,re,sys
from pathlib import Path
from hashlib import sha256
from statistics import median
sys.path.insert(0,str(Path(__file__).resolve().parent))
from record83 import files,digest,CASES
from audit83 import score,READY,LOCK,STOP,REFUSE,ASK,OFFER,KNOWN,HOLD,EMPTY,NONE

assert __debug__
PIN='02d659b0581ffd5dfbb47ed4182b90e9656269b0bbe47843831ae79337259bdb'
GATES='07bbe0e15951df5db22187f5c5f5a38a4dcc74602c1cd4b538e637d12314732c'
SEALED='Sealed copies.'
PART='Partial review.'


def audit(path):
    data=[json.loads(line) for line in path.read_text().splitlines()]
    tags=data[0]['tags']
    assert data[0]==dict(kind='start',pin=PIN,tags=tags)
    assert len(tags)==len(set(tags))==19 and all(re.fullmatch('[A-F0-9]{8}',t) for t in tags)
    times=[]
    index=0

    def expect(label,tag,role,before,status,state=EMPTY,*,after=None,writes=NONE,
               frames=(),models=0,overlay=False,pending=False):
        nonlocal index
        index+=1
        row=data[index]
        legacy=isinstance(role,str)
        want=dict(kind='boot' if legacy else 'role',case=label,id=index,role=role,tag=tag,
                  before=digest(before),after=digest(after or before),initial=status,state=state.hex(),
                  final=row['final'],writes=writes,mode=9 if pending else 2,frames=list(frames),
                  arms=models+len(frames),models=models)
        if legacy: want.update(park=0)
        else:
            t=(row['check_us'],row['enter_us'])
            assert all(type(q)==int and q>0 for q in t)
            times.append(t)
            want.update(overlay=overlay,check_us=t[0],enter_us=t[1])
        assert row==want,(label,[k for k in want if row.get(k)!=want[k]])
        assert row['final'].startswith(ASK if pending else STOP)
        if role in (0,'work'): assert not any(writes[2:])
        else: assert not any(writes[:2]) and not row['arms']
        return row

    def same(x,y):
        for key in ('before','after','frames','state','arms','models','writes','initial','final','mode'):
            assert x[key]==y[key],key

    i=changed=denied=reports=notices=0
    late=[0,0]
    loss=[0,0]
    for name,(_,raw,proposal) in CASES.items():
        n=len(raw.split())
        for phase,model in enumerate(('',proposal or 'w')):
            t=tags[i]
            i+=1
            p=name+'/'+(model or 'ab')+'/'
            blank=files(t,name,model,0)[0]
            work,s=files(t,name,model)
            accepted=files(t,name,model,progress=4)[0]
            order=sorted(range(n),key=lambda k:s[36+8*k])
            assert [s[36+8*k] for k in order]==list(range(1,n+1))
            def run(label,role):
                return expect(p+label,t,role,blank,READY,s,after=work,writes=[2*n,2*n,0,0],
                              frames=order,models=phase)
            def record(label,role):
                return expect(p+label,t,role,work,OFFER,s,after=accepted,writes=[0,0,2,2])
            oldrun=run('old/work','work')
            oldreview=record('old/review','review')
            newer=run('dispatch',0)
            same(oldrun,newer)
            same(oldreview,record('review',1))
            expect(p+'repeat',t,1,accepted,KNOWN,s)
            expect(p+'sealed',t,2,accepted,SEALED,s)
            previous=files(t,name,model,n-1)[0][:2]+accepted[2:]
            expect(p+'older',t,0,previous,REFUSE)
            results=score(bytes.fromhex(newer['state']))
            if not phase:
                original,baseline=order,results
                reports+=n
                notices+=len(results[1])
            else:
                assert results[:2]==baseline[:2] and all(a<=b for a,b in zip(results[2],baseline[2]))
                changed+=int(order!=original)
                denied+=int(bool(s[25] and s[24] and order==original))
            loss[phase]+=sum(results[2])
            late[phase]+=results[3]
    assert (i,reports,notices,changed,denied)==(16,41,30,3,2)
    assert loss==[17,14] and late==[11,9]
    for idx,p in ((16,'common/'),(17,'overlay/')):
        t=tags[idx]
        def role(case,r,b,status,s=EMPTY,**kw):
            return expect(p+case,t,r,b,status,s,overlay=idx==17,**kw)
        a=files(t,'gap','v',0)[0]
        b,h=files(t,'gap','v',1)
        c,s=files(t,'gap','v')
        z=files(t,'gap','v',progress=4)[0]
        assert h[4]==1 and not h[3] and not h[23]
        role('blank',2,a,HOLD)
        role('hidden',0,a,READY,h,after=b,frames=[1],models=1,writes=[2,2,0,0])
        role('incomplete',1,b,HOLD,h)
        role('locked',0,b,LOCK,s,after=c,frames=[0],models=1,writes=[2,2,0,0])
        role('pending',1,c,OFFER,s,pending=True)
        role('withdrawn',1,c,OFFER,s)
        role('review',1,c,OFFER,s,after=z,writes=[0,0,2,2])
        role('known',0,z,KNOWN,s)
        for n in range(1,4):
            partial=files(t,'gap','v',progress=n)[0]
            role('paused'+str(n),0,partial,HOLD,s)
            role('repair'+str(n),2,partial,PART,s,after=z,writes=[0,0,2-(n+1)//2,2-n//2])
            role('verified'+str(n),1,z,KNOWN,s)
    t=tags[-1]
    disks=digest(files(t,'gap','v',0)[0])
    samples=[]
    def gate(case,keys,failed=False):
        nonlocal index
        index+=1
        row=data[index]
        pin=row['image'] if failed else PIN
        samples.append((case,pin))
        assert row==dict(kind='gate',id=index,case=case,tag=t,expected='refused' if failed else 'stop',
                         image=pin,keys=keys,writes=NONE,disks=disks,halt=True)
    gate('idle',[])
    gate('invalid',['y','9','esc'])
    for k in '123':
        gate('queued-'+k,[k+'+y'])
        gate('chord-'+k,[k,'y+v'])
        gate('escape-'+k,[k,'esc'])
        gate('stop-'+k,[k])
        for off in (2,18,36):gate(f'damaged-{k}-{off}',[k],True)
        gate('missing-'+k,[k],True)
        gate('swapped-'+k,[k],True)
    gate('menu-crc',[],True)
    assert sha256(json.dumps(samples).encode()).hexdigest()==GATES
    assert index==176 and len(times)==114 and data[index+1:]==[dict(kind='passed',boots=index)]
    print('verified 176 boots: 114 selected roles, 32 legacy comparisons, 30 selector controls')
    print('16 shifts matched; 3 changes, 2 vetoes; 41 reports and 30 proposals per phase; late 11 -> 9')
    print('6 recoveries; 16 earlier pairs refused; no writes outside the selected role')
    print('median observed choice-to-prompt, confirmation-to-role (microseconds):',
          *(median(values) for values in zip(*times)))


if __name__=='__main__':
    if len(sys.argv)!=2: sys.exit('usage: audit85.py LOG.jsonl')
    audit(Path(sys.argv[1]))
