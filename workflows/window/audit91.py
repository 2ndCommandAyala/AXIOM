"""Replay saved evidence against SQLite, a separate wire encoder and the slot product."""
from pathlib import Path
from itertools import product
import sys,re,json
sys.path.insert(0,str(Path(__file__).resolve().parent))
from audit88 import monitor,observe,ACTIONS,PINS
from record88 import CASES,files,digest
from bundle91 import SOURCE,PIN,describe,canonical,sha

assert __debug__
TRACE='B00C A09F B09D A10C A10C A10V B10D A11V'
C='compat'
READY='Baseline ready.'
COMPLETE='Complete journal.'
OFFER='Verified shift.'
KNOWN='Already accepted.'
SEALED='Sealed copies.'
REFUSE='MEDIA REFUSED.'
NONE=[0]*4
ZERO=bytes(168)


def decisions(name,order):
    events=CASES[name][1].split()
    actions,proposals,jobs,n=observe(monitor.load_policy(),events)
    if name==C:
        assert ' '.join(events)==TRACE and n==6 and [p for p,_ in proposals]==[0,1,3,7]
        assert jobs=={'B':[10,'critical'],'A':[11,'verified']}
    assert sorted(order)==list(range(len(events)))
    return actions,proposals,events


def audit(path):
    for p,pin in PINS.items():assert sha(Path(p).read_bytes())==pin
    image=Path('build/preview90.img').read_bytes()
    assert sha(image)==PIN
    records=iter(map(json.loads,Path(path).read_text().splitlines()))
    first=next(records)
    tags=first['tags']
    assert len(tags)==len(set(tags))==3 and all(re.fullmatch('[0-9A-F]{8}',t) for t in tags)
    assert first==dict(kind='start',tags=tags,pin=PIN,source=SOURCE)
    tag=tags[0]
    ab=[1,3,4,5,7,0,2,6]
    truth={C:decisions(C,ab)}
    shots={}
    states={}
    for i in range(9):
        shots['work'+str(i)],states[i]=files(tag,C,'',i)
    for i in range(1,5):shots['seal'+str(i)]=files(tag,C,'',progress=i)[0]
    Z,A,B=shots['seal4'],shots['work0'],shots['work8']
    s=states[8]
    def package(label):
        body=shots[label]
        manifest=describe(label,tag,(image,)+body)
        assert next(records)==dict(kind='package',label=label,disks=digest(body),
                                   receipt=sha(canonical(manifest)))
    grants=0
    def check_workers(name,order,start=0,end=8):
        nonlocal grants
        model=int(name!=C)
        actions,proposals,events=truth[name]
        for k in range(start+1,end+1):
            row=next(records)
            grants+=1
            pos=order[k-1]
            event=events[pos]
            job='AB'.index(event[0])
            arg=1+int(event[1:3])+256*'VFCD'.index(event[-1])
            tick=row['frame'][-1]
            assert 0<tick<=59659
            frame=[pos,job,arg,32,ACTIONS.index(actions[pos]),1,0,k-start+model,tick]
            st=bytes.fromhex(row['state'])
            assert st==files(tag,name,'w' if model else '',k)[1]
            front=next((i for i in range(len(order)) if i not in order[:k]),len(order))
            assert st[3:5]==bytes([front,k])
            lines=['']*10
            for j in range(front):
                t=max(order.index(q)+1 for q in range(j+1))
                assert st[37+8*j]==t and st[35+8*j]==1+ACTIONS.index(actions[j])
                lines[j]=events[j]+' '+actions[j]+' @%X'%t
            display=[(lines[i].ljust(40)+lines[i+5]).strip() for i in range(5)]
            notices=[(p,item) for p,item in proposals if p<front]
            assert st[23]==len(notices)
            for q,(p,expected) in enumerate(notices):
                who,run,action,t=st[128+4*q:132+4*q]
                assert ('AB'[who],run,ACTIONS[action])==expected and t==st[37+8*p]
            assert row==dict(kind='grant',k=k,resume=start,name=name,display=display,
                             writes=4*(k-start),state=st.hex(),frame=frame),row
    ident=returns=machines=0
    total=NONE
    def visit(case,role,status,before,state,after=None,delta=NONE,order=(),stop=False,
              model=0,demand=0,mode=6,final=None):
        nonlocal ident,returns,total,machines
        row=next(records)
        ident+=1
        returns+=int(not stop)
        total=[i+j for i,j in zip(total,delta)]
        us=row['transition']['us']
        assert (us==0 if stop else us>0)
        assert row['final'].startswith(final or status),(case,row['final'])
        tr=dict(us=us,firmware='halt' if stop else 'resume/hard/floppy',
                events=[] if stop else [dict(guest=True,reason='guest-reset')]*2)
        assert row==dict(kind='visit',id=ident,tag=tag,role=role,case=case,initial=status,
            final=row['final'],before=digest(before),after=digest(after or before),total=total,
            writes=delta,models=model,arms=model+len(order)+demand,mode=mode,state=state.hex(),
            action='stop' if stop else 'f8',transition=tr,returns=returns,same_process=True,
            same_files=True,frames=list(order)),(case,row)
        if stop:returns,total,machines=0,NONE,machines+1
    def local(case):
        visit(case,1,OFFER,B,s,Z,[0,0,2,2],stop=True,final='Accepted locally.')
    check_workers(C,ab)
    visit('unbroken',0,READY,A,s,B,[16,16,0,0],ab,final=COMPLETE)
    local('local')
    package('seal4')
    for k in range(9):
        check_workers(C,ab,end=k)
        visit('produce'+str(k),0,READY,A,states[k],shots['work'+str(k)],[2*k]*2+[0,0],
              ab[:k],stop=True,mode=6 if k==8 else 5 if k else 0,
              final=COMPLETE if k==8 else 'Step verified.' if k else READY)
        package('work'+str(k))
    for k in range(1,4):
        label='produce-cut'+str(k)
        row=next(records)
        assert row['final'].startswith('Accept this complete set')
        assert row==dict(kind='boot',id=k,case=label,tag=tag,role='review',initial=OFFER,
            final=row['final'],before=digest(B),after=digest(shots['seal'+str(k)]),
            writes=[0,0,(k+1)//2,k//2],frames=[],models=0,arms=0,mode=9,state=s.hex(),park=k),row
        package('seal'+str(k))
    # Cartesian order BASE, DESK, KEEP, COPY. No journal adapter here.
    def verdict(i,j,k,l):
        if i!=k:return '000'
        if not j and not l:return '177' if not i else '277' if i<8 else '357'
        if i!=8:return '000'
        return {(1,0):'775',(1,1):'775',(2,1):'775',(2,2):'666'}.get((j,l),'000')
    outcomes=''.join(verdict(*x) for x in product(range(9),range(3),range(9),range(3)))
    assert next(records)==dict(kind='host',dispositions=outcomes,refused=[
        'short','label','boot','swap','oldWork','oldReview','marker','wrongReceipt'])
    for i in range(9):
        if i<8:
            check_workers(C,ab,i)
            visit('resume'+str(i),0,'LOCKED.' if i else READY,shots['work'+str(i)],s,
                  B,[2*(8-i)]*2+[0,0],ab[i:],final=COMPLETE)
        else:
            for j in (0,1):
                row=next(records)
                tick=row['frame'][0][-1]
                assert 0<tick<=59659
                events=[e for e in TRACE.split() if e[0]=='AB'[j]]
                b=bytes([len(events),sum(item[0]=='AB'[j] for _,item in truth[C][1]),
                         sum(e[-1]=='C' for e in events),int(events[-1][1:3])])
                answer='Detail (hex) job reports notices critical last: '+'AB'[j]+' '+b.hex(' ').upper()+' demand'
                assert row==dict(kind='demand',job=j,answer=answer,
                    frame=[[5,j+1,len(events),32,58,int.from_bytes(b,'little'),0,tick]])
            visit('inspect',0,COMPLETE,B,s,demand=2,final='Checked detail.')
            visit('abandon',1,OFFER,B,s,mode=9,final='Accept this complete set')
        local('accept'+str(i))
    for i in range(1,4):
        m=shots['seal'+str(i)]
        visit('hold'+str(i),1,'HOLD.',m,s)
        visit('repair'+str(i),2,'Partial review.',m,s,Z,[0,0,(4-i)//2,(5-i)//2],
              final='Copies reconciled. No new event.')
        visit('closed'+str(i),1,KNOWN,Z,s,stop=True)
    for j in range(3):visit('sealed'+str(j),j,SEALED if j==2 else KNOWN,Z,s,stop=j==2)
    early=shots['work7']
    mix={f'stale{i}':Z[:i]+((early if i<2 else A)[i],)+Z[i+1:] for i in range(4)}
    mix.update(oldpair=early[:2]+Z[2:],gap=Z[:2]+(A[2],shots['seal2'][3]),
               swap=(Z[1],Z[0],Z[2],Z[3]),other=Z[:3]+(files(
               '00000000' if tag!='00000000' else 'FFFFFFFF',C,'',progress=4)[0][3],))
    for label,body in mix.items():
        for j in range(3):visit(label+'/'+str(j),j,REFUSE,body,ZERO,stop=j==2)
    assert Z[:2]+A[2:]==B!=Z
    local('lost-review')
    for tag,name,raw,order in ((tags[1],'allow','A09F B00C',[1,0]),
                               (tags[2],'veto','A09C B00C',[0,1])):
        CASES[name]='1141',raw,'w'
        truth[name]=decisions(name,order)
        check_workers(name,order,end=2)
        blank=files(tag,name,'w',0)[0]
        completed,st=files(tag,name,'w')
        assert list(st[24:26])==[int(name=='veto'),1]
        visit(name,0,READY,blank,st,completed,[4,4,0,0],order,model=1,final=COMPLETE)
        visit(name+'-reopen',0,COMPLETE,completed,st)
        visit(name+'-review',1,OFFER,completed,st,mode=4,stop=True)
    assert list(records)==[dict(kind='intact',count=13),dict(kind='passed',visits=ident)]
    assert not returns and grants==84 and machines==34 and ident==73
    print(f'{machines} ordinary sessions / {ident} role visits / {grants} worker returns; 3 separate cut producers')
    print('9 work restores, 3 repairs, 1 sealed set, 24 refusals, 1 repeated local acceptance after rollback')
    print('host only: 729 combinations x 3 journal roles; 8 invalid package controls')


if __name__=='__main__':audit(sys.argv[1])
