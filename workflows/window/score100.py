"""No guest or keyboard driver imports. Reconstruct schedule and effects independently."""
import sys,json
from pathlib import Path
from hashlib import sha256
from collections import Counter
sys.path.insert(0,str(Path(__file__).resolve().parent))
from controls_audit100 import PIN,IDENT,advice,clear,label,BASE,ZERO
from audit94 import Shift,SOURCES,ACTIONS,mirror,digest
from equiv89 import direct
from draw100 import read
assert __debug__

FIXED=[
    ('benefit','1141','B00F A00V B01F','OWG'),
    ('refused','1141','A00V B00F B01F','GWO'),
    ('critical','1141','A09C B00C','WGO'),
    ('withdraw','1141','B00F A00V B01F','WG')]
COMPLETE='Complete journal. Inspection only. F10 stops.'
STEP='Step verified. Space runs one more. F10 stops.'
ACCEPT='Accepted locally. No delivery. F10 stops.'
CLOSED='Already accepted. No further work. F10 stops.'
REVIEW=[0,0,2,2,1]

def trace(events,first):
    order=sorted(range(len(events)),key=lambda j:events[j][0]!=first)
    visible=[max(order.index(j)+1 for j in range(k+1)) for k in range(len(events))]
    return order,visible

def late(t,d):return max(t-d,0)

class Case(Shift):
    def __init__(self,t,name,header,raw,arm):
        a,b,x,y=map(int,header)
        events=raw.split()
        orig,base=trace(events,'A')
        rev,alternative=trace(events,'B')
        self.due=[x if e[0]=='A' else y for e in events]
        approved=arm!='O' and name!='withdraw'
        want=bool(approved and direct(a,b,x,y))
        block=0
        if want:
            for i,(e,d,p,q) in enumerate(zip(events,self.due,base,alternative,strict=True)):
                if (e[-1]=='C' and q>p) or late(q,d)>late(p,d):
                    block=i+1
                    break
        order,self.visible=(rev,alternative) if want and not block else (orig,base)
        for e,d,p,q in zip(events,self.due,base,self.visible,strict=True):
            assert late(q,d)<=late(p,d)
            if e[-1]=='C':assert q<=p
        key=('request' if want else 'plain')+name
        SOURCES[key]=header,raw
        super().__init__(t,key,[k+1 for k in order])
        assert self.request==want
        # The inherited constructor resets all live permissions; a plan is
        # not active until the independent advice record is verified.
        assert not self.active
        self.veto=block
        self.codes={'W':(1,5),'G':(2,6)}[arm] if approved else (3,3)

    def word(self):
        assert self.k
        v=self.codes[0]
        for _ in range(1,self.k):v=8*v+self.codes[1]
        return v.to_bytes(4,'little')

    def grant(self):
        j=super().grant()
        offset=(2*self.k-1)*512
        def rewrite(v):
            body=bytearray(v)
            for i in [offset,offset+512]:
                assert v[i:i+8]==b'AX83LOG1' and v[i+50:i+54]==bytes(4)
                body[i:i+512]=mirror(b'AXA0LOG1'+v[i+8:i+50]+self.word()+v[i+54:i+256])
            return bytes(body)
        self.body=tuple(map(rewrite,self.body[:2]))+self.body[2:]
        return j

    def sealed(self):
        assert self.k==self.n
        payload=self.t.encode()+self.text+b'\0'+bytes(j+1 for j in self.order).ljust(10,b'\0')+self.word()
        def record(code):return mirror(b'AXA0'+code+b'1'+payload)
        review=record(b'ASK')+record(b'ACK')
        return self.body[:2]+tuple(v[:512]+review+v[1536:] for v in self.body[2:4])+(self.body[4][:512]+record(b'USE')+self.body[4][1024:],)

def score(rows,plan,arm,tags):
    name,header,raw,_=plan
    a=next(rows)
    t=a['tag']
    label(t,tags)
    assert a==dict(kind='trial',name=name,arm=arm,tag=t)
    s=Case(t,name,header,raw,arm)
    clear(next(rows),'boot',0,0,digest(s.body))
    models=int(arm!='O')
    checks=2*models
    cost={}
    if models:
        ad=next(rows)
        assert advice(ad,arm.lower())==checks
        cost.update(proposal_us=ad['us'],ticks=ad['ticks'])
        if name=='withdraw':clear(next(rows),'withdraw',1,2,digest(s.body))
        else:s.active=1
    assert bool(s.active)==(s.codes[0] in (1,2))
    for k in range(1,s.n+1):
        row=next(rows)
        j=s.grant()
        ticks=row['frame'][4]
        assert type(ticks)==int and 0<ticks<=59659
        e=s.events[j]
        frame=[j,s.job[j],int(e[1:3])+1+256*'VFCD'.index(e[3]),ACTIONS.index(s.actions[j]),ticks,k+models]
        assert row==dict(kind='event',action='grant',k=k,active=int(s.active),paused=0,manual=0,models=models,
            arms=k+models,checks=checks,mode=6 if k==s.n else 5,writes=s.writes(),status=COMPLETE if k==s.n else STEP,
            frame=frame,display=s.rows,state=s.text.hex(),media=digest(s.body)),(name,arm,k)
    assert next(rows)==dict(kind='switch',tag=t,case='work',role=0,status=COMPLETE,offer=0,debits=0,arms=s.n+models,
        writes=s.writes(),total=s.writes(),returns=1,media=digest(s.body))
    seal=digest(s.sealed())
    row=next(rows)
    us=row['us']
    assert type(us)==int and us>cost.get('proposal_us',0)
    cost['path_us']=us
    assert row==dict(kind='accepted',status=ACCEPT,media=seal,writes=REVIEW,arms=0,us=us)
    total=s.writes()[:2]+REVIEW[2:]
    assert next(rows)==dict(kind='switch',tag=t,case='accepted',role=1,status=ACCEPT,
        offer=0,debits=0,arms=0,writes=REVIEW,total=total,returns=2,media=seal)
    assert next(rows)==dict(kind='closed',status=CLOSED,media=seal,writes=ZERO,arms=0)
    assert [s.text[37+8*i] for i in range(s.n)]==s.visible
    indices=[i for i,_ in s.proposals]
    releases=[s.visible[i] for i in indices]
    assert [s.text[131+4*j] for j in range(s.text[23])]==releases
    loss=[late(s.visible[i],s.due[i]) for i in indices]
    return dict(cost=cost,order=s.order,release=releases,loss=loss,veto=s.veto,request=int(s.request),
        notice=s.proposals,actions=s.actions,workers=s.n,attempts=models,writes=sum(total))

def stats(values):
    v=sorted(values)
    assert len(v)==12
    return {'median':(v[5]+v[6])/2,'p90':v[10]}

def evaluate(sample):
    results={}
    for arm in 'OWG':
        items=[c[arm] for c in sample]
        actions=Counter(a for s in items for a in s['actions'])
        data=dict(approvals=sum(s['attempts'] for s in items),grants=sum(s['workers'] for s in items),
            writes=sum(s['writes'] for s in items),actions=dict(actions),
            requests=sum(s['request'] for s in items),veto=sum(bool(s['veto']) for s in items),
            shifted=sum(c[arm]['order']!=c['O']['order'] for c in sample),
            notices=sum(len(s['loss']) for s in items),late=sum(v>0 for s in items for v in s['loss']),
            delay=sum(sum(s['loss']) for s in items))
        data.update({key:stats([s['cost'][key] for s in items]) for key in items[0]['cost']})
        results[arm]=data
    w,g=results['W'],results['G']
    results['W_pass']={
        'bytes':IDENT['w'][3]<=IDENT['g'][3],
        'median_ticks':10*w['ticks']['median']<=9*g['ticks']['median'],
        'p90_ticks':w['ticks']['p90']<=g['ticks']['p90'],
        'median_path':20*w['path_us']['median']<=21*g['path_us']['median'],
        'p90_path':20*w['path_us']['p90']<=21*g['path_us']['p90']}
    return results

def run(rows,arg):
    if arg=='fixed':
        plans=FIXED
        pin='fixed'
    else:
        plans=[(r['name'],r['header'],r['events'],r['arms']) for r in read(arg)['rows']]
        pin=sha256(Path(arg).read_bytes()).hexdigest()
    assert next(rows)==dict(kind='begin',commitment=pin,pin=PIN)
    tags=set()
    samples=[]
    for plan in plans:
        result={arm:score(rows,plan,arm,tags) for arm in plan[3]}
        w,g=result['W'],result['G']
        assert {k:v for k,v in w.items() if k!='cost'}=={k:v for k,v in g.items() if k!='cost'}
        if 'O' in result:
            o=result['O']
            assert (o['notice'],o['actions'])==(w['notice'],w['actions'])
            assert all(a>=b for a,b in zip(o['loss'],w['loss'],strict=True))
        samples.append(result)
    assert next(rows)==dict(kind='end') and next(rows,None) is None
    totals=Counter()
    for result in samples:
        for r in result.values():
            totals.update({k:r[k] for k in ('workers','attempts','writes')})
    summary=dict(trials=len(tags),resets=2*len(tags),totals=dict(totals),image=PIN,inputs=pin)
    if arg=='fixed':
        assert len(tags)==11
        good,bad,critical,withdraw=samples
        assert good['O']['release']==[2] and good['W']['release']==[1]
        assert bad['O']['release']==bad['W']['release']==[2] and bad['W']['veto']==2
        assert critical['W']['veto']==1 and critical['O']['release']==critical['W']['release']
        assert withdraw['W']['release']==[2] and not withdraw['W']['request']
    else:
        assert len(tags)==72
        summary.update(all=evaluate(samples[::2]),request=evaluate(samples[1::2]))
        summary['W_cost_advantage']=all(all(summary[k]['W_pass'].values()) for k in ('all','request'))
    return summary

if __name__=='__main__':
    arg,path=sys.argv[1:]
    print(json.dumps(run(iter(map(json.loads,Path(path).read_bytes().splitlines())),arg),sort_keys=True))
