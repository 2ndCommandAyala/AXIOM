"""Score a recording, not a running guest. No import of the QEMU harness."""
from hashlib import sha256
from pathlib import Path
from collections import Counter
import json,re,sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from audit92 import expected,decisions,digest,CASES,ACTIONS,PINS,C,READY,OFFER,KNOWN,COMPLETE,REFUSE

assert __debug__
PIN='45c49a2d790caf13cfe7397129ab19eeeb87f534e6a87fe4b76bf0d443f954dd'
NONE=[0]*5
FULL=[0,0,2,2,1]
IDLE='No new writes. Prior state retained. Reinspect on restart.'
FAIL='Media refused. Do not retry.'
INTENT='Unresolved write or intent. Do not retry.'
LOCK='Reservation only. Review locked. Do not retry.'
PART='Partial review. Inspect in recovery. No automatic retry.'
SEAL='Local record complete. No delivery. Do not repeat.'
WORK='Work saved. Inspect the journal on restart.'


def audit(path):
    for name,pin in {**PINS,'build/brake93.img':PIN}.items():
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
    def grants(name,order,lo,hi):
        actions,proposals,events=decisions(name,order)
        for k in range(lo+1,hi+1):
            x=take('grant')
            pos=order[k-1]
            event=events[pos]
            arg=1+int(event[1:3])+256*'VFCD'.index(event[-1])
            tick=x['frame'][-1]
            assert 0<tick<=59659
            frame=[pos,'AB'.index(event[0]),arg,32,ACTIONS.index(actions[pos]),1,0,k-lo+int(name!=C),tick]
            st=bytes.fromhex(x['state'])
            assert st==expected('00000000',name,k)[1]
            front=next((i for i in range(len(order)) if i not in order[:k]),len(order))
            assert st[3:5]==bytes([front,k])
            lines=['']*10
            for j in range(front):
                at=max(order.index(q)+1 for q in range(j+1))
                assert st[37+8*j]==at and st[35+8*j]==1+ACTIONS.index(actions[j])
                lines[j]=events[j]+' '+actions[j]+' @%X'%at
            display=[(lines[i].ljust(40)+lines[i+5]).strip() for i in range(5)]
            assert st[23]==sum(p<front for p,_ in proposals)
            assert x==dict(kind='grant',name=name,k=k,start=lo,state=st.hex(),writes=4*(k-lo),
                           display=display,frame=frame)
        return events,proposals
    def coming():
        t=rows[sum(score[k] for k in ('start','queued','timed','worker','visit','grant','demand'))]['tag']
        assert t not in tags and re.fullmatch('[A-F0-9]{8}',t)
        tags.add(t)
        return t
    order=[1,3,4,5,7,0,2,6]
    grants(C,order,0,5)
    t=coming()
    a,h,b,z=[expected(t,k=k,step=step)[0] for k,step in ((0,0),(5,0),(8,0),(8,5))]
    visit(t,'start',0,'Step verified.',a,h,[10,10,0,0,0],5,WORK)
    events,proposals=grants(C,order,5,8)
    visit(t,'resume',0,COMPLETE,h,b,[6,6,0,0,0],3,WORK)
    for j,job in enumerate('AB'):
        x=take('demand')
        e=[s for s in events if s[0]==job]
        raw=bytes([len(e),sum(item[0]==job for _,item in proposals),sum(s[-1]=='C' for s in e),int(e[-1][1:3])])
        assert 0<x['ticks']<=59659 and x==dict(kind='demand',job=j,value=int.from_bytes(raw,'little'),
            count=len(e),arm=j+1,ticks=x['ticks'],answer='Detail (hex) job reports notices critical last: '+
            job+' '+raw.hex(' ').upper()+' demand')
    visit(t,'demand',0,'Checked detail.',b,arms=2)
    visit(t,'accept',1,'Accepted locally.',b,z,FULL,note=SEAL)
    visit(t,'closed',1,KNOWN,z)
    for i in range(3):visit(t,'rewind-review',i,REFUSE,b[:4]+z[4:],note=FAIL)
    visit(t,'rewind-all',1,'Accepted locally.',b,z,FULL,note=SEAL)
    visit(t,'cancel',0,'Cancelled.',a,arms=1)
    for name,order in (('allow',[1,0]),('veto',[0,1])):
        grants(name,order,0,2)
        u=coming()
        start=expected(u,name,k=0)[0]
        end,st=expected(u,name)
        assert list(st[24:26])==[int(name=='veto'),1]
        visit(u,name,0,COMPLETE,start,end,[4,4,0,0,0],3,WORK,1)
        visit(u,name+'-reopen',0,COMPLETE,end)
    assert take('end')==dict(kind='end') and next(stream,None) is None
    score['boots']=sum(score[k] for k in ('queued','timed','worker','visit'))
    print(json.dumps(dict(sorted(score.items()))))
    assert score['review'] and score['repair'],'inconclusive write timing'
    if not score['worker_overlap']:print('No verified live-worker overlap. Unqualified.')


if __name__=='__main__':
    assert len(sys.argv)==2
    audit(sys.argv[1])
