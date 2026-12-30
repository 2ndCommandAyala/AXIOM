"""Reconstruct the expected five media and compare the complete role transcript."""
from pathlib import Path
from collections import Counter
from hashlib import sha256
import sys,json,re
sys.path.insert(0,str(Path(__file__).resolve().parent))
from audit95 import (Shift,shifts,budgets,PROMPTS,PLAN,digest,ACTIONS,PINS,READY,COMPLETE,
    OFFER,KNOWN,REFUSE,NONE,FULL,IDLE,FAIL,WORK,INTENT,LOCK,PART,SEAL,expected)
from audit94 import mirror

assert __debug__
PIN='4674bfbfd1cacf8fc2edf73df8d5b6ae9416154da81b3501563f11d883e6fb09'
# This schedule is independent of the input generator.
CASES=[('compat',n,'f9',cancel,'plain') for cancel in (False,True) for n in (5,10,15)]
CASES.extend([('repeat94',5,'f9+f8',False,'renew'),('repeat94',5,'p+f9',False,'manual'),
              ('repeat94',5,'f9+p',True,'manual'),('veto',5,'f9',True,'complete')])
PARK='MENU REQUESTED. Work saved. No active policy or grant.'


def controls(take,visit,score):
    for keys in ('f9','f9+f10','f10+f9','p+f9+f10'):
        x=take('priority',True)
        t=x['tag']
        a,b,c=x['counts']
        assert 5<=a<=b<=c<=6
        s=Shift(t,*PLAN['compat'])
        s.grant()
        s.grant()
        writes=[3,c-3,0,0,0]
        parts=[]
        for j,f in enumerate(s.body[:2]):
            end=512*(1+writes[j])
            p=bytearray(f[:end]+bytes(len(f)-end))
            for i in range(512,end,512):
                assert p[i+46]==0 and p[i+302]==255
                p[i+46]=5
                p[i+302]=250
            parts.append(bytes(p))
        body=tuple(parts)+s.body[2:]
        vec,arms,persist,note,active,why=x['receipt']
        if keys=='f9':
            assert (vec,arms,why,c)==(40,2,4,6)
        else:
            assert c-b<=1
            if b<6:
                assert (vec,arms,why)==(32,1,0)
                score['priority-overlap']+=1
            else:
                assert (vec,arms,why) in ((32,1,0),(40,2,0),(40,2,4))
                score['late-priority']+=1
        assert x==dict(kind='priority',tag=t,keys=keys,counts=[a,b,c],writes=writes,
            receipt=[vec,arms,c,INTENT,0,why],media=digest(body))
        visit(t,'cold-priority',0,REFUSE if c==5 else 'UNCERTAIN grant.',body,
              note=FAIL if c==5 else IDLE)
    assert score['priority-overlap']
    for keys in ('f9+f8','f9+y'):
        row=take('chord',True)
        t=row['tag']
        assert row==dict(kind='chord',tag=t,keys=keys,media=digest(expected(t,k=0)[0]),writes=NONE)


def fixed_shift(take,score,fixture):
    name,threshold,key,cancel,choice=fixture
    x=take('fixed',True)
    t=x['tag']
    assert x==dict(kind='fixed',tag=t,name=name,choice=choice,cancel=cancel)
    s=Shift(t,*PLAN[name])
    total=NONE
    resets=0
    debits=0

    def frame(f):
        pos=s.grant()
        e=s.events[pos]
        assert 0<f[4]<=59659
        score['fixed-returns']+=1
        return [pos,s.job[pos],int(e[1:3])+1+256*'VFCD'.index(e[-1]),
                ACTIONS.index(s.actions[pos]),f[4],s.arms]

    def event(action,mode=0):
        x=take('event')
        f=None
        prefix=PROMPTS['resume' if action.startswith('resume-') else action]
        if action=='grant':
            f=frame(x['frame'])
            mode=6 if s.k==s.n else 5
            if mode==6:prefix=COMPLETE
        if action=='boot' and s.k:prefix='LOCKED.'
        assert x['status'].startswith(prefix)
        truth=dict(kind='event',action=action,k=s.k,mode=mode,active=s.active,
            paused=s.paused,manual=s.manual,models=s.models,arms=s.arms,checks=s.checks,
            writes=s.writes(),status=x['status'],frame=f,display=s.rows,
            state=s.text.hex(),media=digest(s.body))
        assert x==truth,(name,action,[k for k in truth if truth[k]!=x.get(k)])

    def model():
        s.arms+=1
        s.models+=1
        s.checks+=1
        event('proposal',1)
        s.active=1
        s.checks+=1
        event('activate')

    def change(case,role,prefix,arms=0,writes=NONE):
        nonlocal total,resets,debits
        x=take('switch')
        total=[a+b for a,b in zip(total,writes,strict=True)]
        resets+=1
        assert x['status'].startswith(prefix),(case,x['status'])
        truth=dict(kind='switch',tag=t,case=case,role=role,status=x['status'],offer=0,
                   debits=debits,arms=arms,writes=writes,total=total,returns=resets,
                   media=digest(s.body))
        assert x==truth,(name,case,[k for k in truth if truth[k]!=x.get(k)])
        debits=0
        s.reset()

    event('boot')
    if name!='compat':model()
    event('grant')
    group=name!='veto'
    if group:
        assert take('offer')==dict(kind='offer',k=1,count=4,spent=0,arms=s.arms,
            writes=s.writes(),media=digest(s.body),
            status='Run 4 more reports? Y starts. Esc cancels. P pauses. F10 stops.')
    x=take('park')
    a,b,c=x['counts']
    assert threshold<=a<=b<=c<=min(s.n,5)*4 and c%4==0
    requested_end=(threshold+3)//4*4
    if b<requested_end:
        assert c==requested_end
        score['fixed-overlap']+=1
        if name=='compat':score['plain-overlap']+=1
    else:
        assert c<=4*(1+b//4)
        score['late-menu']+=1
    fs=[frame(f) for f in x['frames']]
    assert len(fs)>=1 and s.k*4==c
    debits=len(fs)*group
    flags=bytes([0,1,0,0,0,debits,1]).hex()
    truth=dict(kind='park',key=key,counts=[a,b,c],threshold=threshold,frames=fs,
               arms=s.arms,checks=s.checks,flags=flags,status=PARK,state=s.text.hex(),
               display=s.rows,writes=s.writes(),media=digest(s.body))
    assert x==truth,(name,[k for k in truth if truth[k]!=x.get(k)])
    change('work',0,(COMPLETE if s.n==s.k else 'PAUSED.') if cancel else PARK,s.arms,s.writes())
    if s.k<s.n:
        assert choice!='complete'
        event('boot')
        if choice=='renew':model()
        event('ask-'+choice,8 if choice=='manual' else 7)
        if choice=='manual':
            s.manual=1
            s.order[s.k:]=sorted(s.order[s.k:],key=lambda j:s.job[j])
        event('resume-'+choice,5)
        while s.k<s.n:event('grant')
        change('complete',0,COMPLETE,s.arms,s.writes())
    assert s.k==s.n and total==[2*s.n,2*s.n,0,0,0]
    for j,job in enumerate('AB'):
        rec=take('demand')
        e=[v for v in s.events if v[0]==job]
        raw=bytes([len(e),sum(item[0]==job for _,item in s.proposals),
                   sum(v[-1]=='C' for v in e),int(e[-1][1:3])])
        assert 0<rec['ticks']<=59659
        assert rec==dict(kind='demand',job=j,arm=j+1,count=len(e),ticks=rec['ticks'],
            value=int.from_bytes(raw,'little'),answer='Detail (hex) job reports notices critical last: '+
            job+' '+raw.hex(' ').upper()+' demand')
    change('inspection',0,'Checked detail.',2)
    change('no-repair',2,'HOLD.')
    change('pending',1,'Reserve then accept')
    suffix=t.encode()+s.text+bytes([s.switch])+bytes(i+1 for i in s.order)
    logs=mirror(b'AX83ASK1'+suffix)+mirror(b'AX83ACK1'+suffix)
    s.body=s.body[:2]+tuple(p[:512]+logs+p[1536:] for p in s.body[2:4])+(
            s.body[4][:512]+mirror(b'AX92USE1'+suffix)+s.body[4][1024:],)
    change('accepted',1,'Accepted locally.',writes=FULL)
    change('closed',0,KNOWN)
    change('closed',2,'Sealed copies.')
    assert take('closed')==dict(kind='closed',tag=t,returns=resets,total=total,media=digest(s.body))
    assert total==[s.n*2,s.n*2,2,2,1]
    score['fixed-writes']+=sum(total)
    score['fixed-roles']+=resets+1


def audit(path,indices=None):
    for name,pin in {**PINS,'build/history98.img':PIN}.items():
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

    controls(take,visit,score)
    for i in (indices if indices is not None else range(len(CASES))):
        fixed_shift(take,score,CASES[i])
    if indices is not None:
        assert next(stream,None) is None
        print(dict(score))
        return
    assert score['plain-overlap'] and score['fixed-overlap']>score['plain-overlap']
    assert score['fixed-returns']==65 and score['fixed-writes']==310
    assert take('earlier')==dict(kind='earlier')
    budgets(take,visit,score)
    assert take('regression')==dict(kind='regression')
    shifts(take,visit,score)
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
    score['boots']=sum(score[k] for k in ('queued','timed','worker','visit','halt','brake','timeout','fixed','priority','chord'))
    print(json.dumps(dict(sorted(score.items()))))
    assert score['review'] and score['repair'],'inconclusive write timing'
    if not score['worker_overlap']:print('No verified live-worker overlap. Unqualified.')


if __name__=='__main__':
    assert len(sys.argv)==2
    audit(sys.argv[1])
