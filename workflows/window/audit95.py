"""Offline scorer. Reconstruct the transcript independently of the guest driver."""
from pathlib import Path
from collections import Counter
from hashlib import sha256
import sys,json,re
sys.path.insert(0,str(Path(__file__).resolve().parent))
from audit94 import (Shift,shifts,SOURCES,PROMPTS,digest,ACTIONS,PINS,READY,COMPLETE,
    OFFER,KNOWN,REFUSE,NONE,FULL,IDLE,FAIL,WORK,INTENT,LOCK,PART,SEAL,expected)

assert __debug__
PIN='6c69570784180a3cf73a167ceec8437a3a1fa1378e497e973e7c46d4e2e098ed'
SOURCES['plain95']=('4387','B00C A09F B09D A10C A10C A10V B10D A11V')
R='repeat94'
PLAN={'compat':('plain95','24568137'),R:('conflict','12345'),
      'timing':('timing','123'),'veto':('veto','12')}


def budgets(take,visit,score):
    def frame(f):
        pos=s.grant()
        e=s.events[pos]
        assert 0<f[4]<=59659
        return [pos,s.job[pos],int(e[1:3])+1+256*'VFCD'.index(e[-1]),
                ACTIONS.index(s.actions[pos]),f[4],s.arms]

    def event(action,mode=0):
        x=take('event')
        f=frame(x['frame']) if action=='grant' else None
        prefix=PROMPTS['resume' if action.startswith('resume-') else action]
        if action=='boot' and s.k:prefix='LOCKED.'
        assert x['status'].startswith(prefix)
        truth=dict(kind='event',action=action,k=s.k,mode=mode,active=s.active,
                   paused=s.paused,manual=s.manual,models=s.models,arms=s.arms,
                   checks=s.checks,writes=s.writes(),status=x['status'],frame=f,
                   display=s.rows,state=s.text.hex(),media=digest(s.body))
        assert x==truth,(s.case,action,[k for k in truth if truth[k]!=x.get(k)])

    def model():
        s.arms+=1
        s.models+=1
        s.checks+=1
        event('proposal',1)
        s.active=1
        s.checks+=1
        event('activate')

    def start(case,name=R):
        nonlocal s
        x=take('case',True)
        assert x==dict(kind='case',case=case,name=name,tag=x['tag'])
        s=Shift(x['tag'],*PLAN[name])
        s.spent=0
        event('boot')
        if name!='compat':model()
        event('grant',5)

    def offer():
        n=min(4,s.n-s.k)
        assert 3<=n<=4
        assert take('offer')==dict(kind='offer',k=s.k,count=n,spent=s.spent,
            status=f'Run {n} more reports? Y starts. Esc cancels. P pauses. F10 stops.',
            arms=s.arms,writes=s.writes(),media=digest(s.body))
        return n

    def run(group,cut=None):
        n=offer() if group else 1
        x=take('run')
        old=s.k
        sample=[]
        if cut:
            a,b,c=sample=x['counts']
            assert cut<=a<=b<=c and c==4*x['k']
            assert 1<=x['k']-old<=n
            if b<8:
                assert x['k']==2
                score['overlap-group' if group else 'overlap-step']+=1
            else:
                score['late-pause']+=1
                assert c<=4*(1+b//4)
            n=x['k']-old
            s.active=0
            s.paused=1
        assert len(x['frames'])==n
        fs=[frame(f) for f in x['frames']]
        if group:s.spent+=n
        text='PAUSED.' if cut else COMPLETE if s.k==s.n else 'Step verified.'
        assert x['status'].startswith(text)
        truth=dict(kind='run',key='y' if group else 'spc',k=s.k,threshold=cut,counts=sample,
                   frames=fs,spent=s.spent,arms=s.arms,checks=s.checks,active=s.active,
                   paused=s.paused,manual=s.manual,status=x['status'],display=s.rows,
                   state=s.text.hex(),writes=s.writes(),media=digest(s.body))
        assert x==truth,(s.case,s.k,[k for k in truth if truth[k]!=x.get(k)])
        score['grouped' if group else 'stepped']+=n

    def close(key='f10',note=WORK):
        assert take('halt')==dict(kind='halt',key=key,
            receipt=[32,s.arms,sum(s.writes()),note,s.active,0])

    s=None
    start('cancel')
    for key,n in zip(('y+b','b+y','esc','y','b','esc','y','b','spc'),(0,4,0,0,4,0,0,4,0)):
        assert take('input')==dict(kind='input',key=key,offer=n,
            state=bytes([0,0,n,0,0]).hex(),arms=2,writes=s.writes(),media=digest(s.body))
    offer()
    s.active=0
    s.paused=1
    event('pause')
    close()
    for name in ('timing','veto'):
        start('short',name)
        close()
    for key in ('y+f10','f10+y','y+p+f10'):
        start('queued-'+key)
        offer()
        close(key)
    start('cold','compat')
    run(True)
    close()
    s.reset()
    s.spent=0
    event('boot')
    event('ask-plain',7)
    event('resume-plain',5)
    run(True)
    close()
    for u in (0,2,4):
        start('change-'+str(u))
        offer()
        body=list(s.body)
        raw=bytearray(body[u])
        raw[512]^=1
        body[u]=bytes(raw)
        assert take('refuse')==dict(kind='refuse',key='y',unit=u,
                                   media=digest(body),writes=s.writes())
        s.active=0
        close(note=FAIL)

    x=take('timeout',True)
    s=Shift(x['tag'],*PLAN['compat'])
    s.grant()
    s.grant()
    end=[]
    for f in s.body[:2]:
        p=bytearray(f[:2048]+bytes(len(f)-2048))
        for i in (512,1024,1536):
            assert p[i+46]==0 and p[i+302]==255
            p[i+46]=5
            p[i+302]=250
        end.append(bytes(p))
    body=tuple(end)+s.body[2:]
    assert x==dict(kind='timeout',tag=s.t,credit=0,debits=1,
                   receipt=[40,2,6,INTENT,0,4],media=digest(body))
    visit(s.t,'cold-timeout',0,'UNCERTAIN grant.',body)

    for _ in range(2):
        for threshold in (5,6,7):
            start('brake')
            offer()
            x=take('brake')
            a,b,c=x['counts']
            assert threshold<=a<=b<=c<=20
            if b<20:
                assert c-b<=1
                score['brake-overlap']+=1
                score['brake-additional']+=c-b
            else:score['late-brake']+=1
            armed=x['receipt'][1]
            assert 2+(c-4+1)//4<=armed<=2+(c-4+2)//4
            assert x['credit']+x['debits']==4 and (a-1)//4<=x['debits']<=a//4
            while s.k<s.n:s.grant()
            writes=[(c+1)//2,c//2,0,0,0]
            body=tuple(full[:512*(w+1)]+old[512*(w+1):]
                       for old,full,w in zip(s.empty,s.body,writes,strict=True))
            assert x==dict(kind='brake',threshold=threshold,counts=[a,b,c],credit=x['credit'],
                           debits=x['debits'],receipt=[32,armed,c,INTENT if c%4 else WORK,1,0],
                           writes=writes,media=digest(body))
            status=REFUSE if c%2 else 'UNCERTAIN grant.' if c%4 else COMPLETE if c==20 else 'LOCKED.'
            visit(s.t,'cold-stop',0,status,body,note=FAIL if c%2 else IDLE)

    for _ in range(2):
        for group in (False,True):
            for cut in (5,6,7):
                start('latch' if group else 'step-p')
                run(group,cut)
                if cut==5:
                    event('ask-manual',8)
                    s.manual=1
                    s.paused=0
                    s.order[s.k:]=sorted(s.order[s.k:],key=lambda j:s.job[j])
                    event('resume-manual',5)
                else:
                    model()
                    event('ask-renew',7)
                    s.paused=0
                    event('resume-renew',5)
                while s.k<s.n:run(s.n-s.k>=3)
                close()
    assert score['overlap-step'] and score['overlap-group'] and score['brake-overlap']
    for _ in range(2):
        for name,script in zip(('compat',R,'timing','veto'),('BYBY','BY','SS','S')):
            for case in ('single','limited'):
                start(case,name)
                keys='S'*(s.n-1) if case=='single' else script
                for key in keys:
                    if key!='B':run(key=='Y')
                assert s.k==s.n
                score[case+'-keys']+=len(keys)
                score[case+'-positions']+=s.n
                close()
    assert (score['single-keys'],score['limited-keys'])==(28,18)
    assert score['single-positions']==score['limited-positions']==36

def audit(path,development=False):
    for name,pin in {**PINS,'build/run95.img':PIN}.items():
        assert sha256(Path(name).read_bytes()).hexdigest()==pin
    rows=list(map(json.loads,Path(path).read_text().splitlines()))
    stream=iter(rows)
    tags=set()
    score=Counter()
    def take(kind,new=False):
        x=next(stream)
        assert x['kind']==kind,x
        if new:
            t=x['tag']
            assert re.fullmatch('[0-9A-F]{8}',t) and t not in tags
            tags.add(t)
        score[kind]+=1
        return x
    def visit(t,case,role,screen,body,after=None,writes=NONE,arms=0,note=IDLE,active=0):
        row=take('visit')
        assert row['screen'].startswith(screen),row
        assert row==dict(kind='visit',case=case,tag=t,role=role,screen=row['screen'],
            before=digest(body),after=digest(after or body),writes=writes,
            receipt=[32 if arms else 0,arms,sum(writes),note,active,0]),row
    def interval(x):
        a,b,c=x['observed_us']
        assert 0<a<=b<=c
    assert take('start')==dict(kind='start',pin=PIN)

    budgets(take,visit,score)
    assert take('regression')==dict(kind='regression')
    if not development:shifts(take,visit,score)
    if development:
        assert next(stream,None) is None
        print(dict(score))
        return
    assert take('controls')==dict(kind='controls')
    for _ in range(2):
        for role,key in enumerate(['ret','y','y','y','a']):
            for keys in ('f10+'+key,key+'+f10'):
                row=take('queued',True)
                t=row['tag']
                body=expected(t,k=0 if role in (0,3) else None,step=2 if role==2 else 0)[0]
                active=int(role==3)
                assert row==dict(kind='queued',tag=t,role=role,keys=keys,media=digest(body),
                    receipt=[32*active,active,0,IDLE,0,0])
                visit(t,'cold',role if role<3 else 0,(READY,OFFER,'Partial review.',READY,COMPLETE)[role],body)
    for _ in range(2):
        for role,limit in ((1,5),(2,3)):
            for threshold in range(1,limit):
                x=take('timed',True)
                interval(x)
                t=x['tag']
                a,b,c=x['counts']
                assert threshold<=a<=b<=c<=limit
                if b<limit:
                    assert c-b<=1
                    score['review' if role==1 else 'repair']+=1
                    score['additional']+=c-b
                else:score['late']+=1
                level=5-limit+c
                start=expected(t,step=5-limit)[0]
                result=expected(t,step=level)[0]
                # Recount changed sectors independently of the counter.
                writes=[sum(v[i:i+512]!=w[i:i+512] for i in range(0,len(v),512))
                        for v,w in zip(start,result,strict=True)]
                note=LOCK if level==1 else PART if level<5 else SEAL
                assert sum(writes)==c
                assert x==dict(kind='timed',tag=t,role=role,threshold=threshold,
                    observed_us=x['observed_us'],counts=[a,b,c],writes=writes,
                    before=digest(start),after=digest(result),receipt=[0,0,c,note,0,0]),x
                if level==1:
                    score['orphans']+=1
                    for i in range(3):visit(t,'orphan',i,REFUSE,result,note=FAIL)
                    continue
                closed=expected(t,step=5)[0]
                if level<5:
                    visit(t,'hold',1,'HOLD.',result)
                    todo=[a-b for a,b in zip(FULL,[0,0,level//2,(level-1)//2,1])]
                    visit(t,'mend',2,'Copies reconciled.',result,closed,todo,note=SEAL)
                    score['mended']+=1
                    score['filled']+=sum(todo)
                visit(t,'closed',1,KNOWN,closed)
    for interrupt in (True,True,False):
        x=take('worker',True)
        interval(x)
        t=x['tag']
        assert len(x['in_user'])==2 and all(type(k) is bool for k in x['in_user'])
        overlap=interrupt and all(x['in_user'])
        score['worker_overlap']+=int(overlap)
        disposition=x['receipt'][-1]
        assert disposition in ((0,) if overlap else (4,) if not interrupt else (0,4))
        # Independent derivation: only lab byte and complement change
        # in the two intent sectors of an ordinary first grant.
        start=expected(t,k=0)[0]
        one=expected(t,k=1)[0]
        result=[]
        for old,new in zip(start[:2],one[:2],strict=True):
            p=bytearray(new[:1024]+old[1024:])
            assert p[558]==0 and p[814]==255
            p[558]=2
            p[814]=253
            result.append(bytes(p))
        result=tuple(result)+start[2:]
        assert x==dict(kind='worker',tag=t,interrupt=interrupt,counts=[[1,2],[1,2]],
            in_user=x['in_user'],observed_us=x['observed_us'],receipt=[40,1,2,INTENT,0,disposition],
            writes=[1,1,0,0,0],before=digest(start),after=digest(result)),x
        visit(t,'uncertain',0,'UNCERTAIN grant.',result)
    assert take('end')==dict(kind='end') and next(stream,None) is None
    score['boots']=sum(score[k] for k in ('queued','timed','worker','visit','halt','brake','timeout'))
    print(json.dumps(dict(sorted(score.items()))))
    assert score['review'] and score['repair'],'inconclusive write timing'
    if not score['worker_overlap']:print('No verified live-worker overlap. Unqualified.')


if __name__=='__main__':
    assert len(sys.argv)==2
    audit(sys.argv[1])
