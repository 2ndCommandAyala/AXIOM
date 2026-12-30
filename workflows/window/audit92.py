"""Separate, offline audit. Re-derive the checkpoint from the ordinary review disks."""
from pathlib import Path
from itertools import product
from hashlib import sha256
import sys,re,json
sys.path.insert(0,str(Path(__file__).resolve().parent))
from audit91 import decisions,CASES,files,digest,ACTIONS,PINS,READY,COMPLETE,OFFER,KNOWN,SEALED,REFUSE,ZERO
from record92 import PIN,PARK,C,image,invalid,changes

assert __debug__
NONE=[0]*5
REVIEW=[0,0,2,2,1]


def expected(tag,name=C,k=None,step=0):
    four,s=files(tag,name,CASES[name][2],k,progress=max(step-1,0))
    empty=b'AXIOM92-MARK-0000001 DISPOSABLE QEMU ONLY 92'+tag.encode()
    raw=empty.ljust(512,b'\0')
    if step:
        # Only the record type and its complement differ from the
        # checked intent sector. No dependency on the fifth disk encoder.
        first=files(tag,name,CASES[name][2],progress=1)[0][2][512:1024]
        assert first[:8]==b'AX83ASK1'
        payload=b'AX92USE1'+first[8:256]
        raw+=payload+bytes(v^255 for v in payload)
    return four+(raw.ljust(1<<20,b'\0'),),s


def forecast(mode,i,j,k,l):
    if mode in ('missing','other') or i!=k:return '000'
    if mode=='unused':
        if j or l:return '000'
        return '177' if i==0 else '277' if i<8 else '357'
    if i!=8:return '000'
    return {(1,0):'775',(1,1):'775',(2,1):'775',(2,2):'666'}.get((j,l),'000')


def audit(path):
    for p,pin in PINS.items():assert sha256(Path(p).read_bytes()).hexdigest()==pin
    boot=image()
    for n in range(1,6):
        program=Path('build/review92.bin').read_bytes()
        assert image(n).count(program)==boot.count(program)==1
    records=iter(map(json.loads,Path(path).read_text().splitlines()))
    first=next(records)
    tags=first['tags']
    assert len(tags)==len(set(tags))==3 and all(re.fullmatch('[0-9A-F]{8}',t) for t in tags)
    assert first==dict(kind='start',tags=tags,pin=PIN)
    outcomes={mode:''.join(forecast(mode,*x) for x in product(range(9),range(3),range(9),range(3)))
              for mode in ('missing','unused','matching','other')}
    assert next(records)==dict(kind='matrix',results=outcomes)
    tag=tags[0]
    ab=[1,3,4,5,7,0,2,6]
    truth={C:decisions(C,ab)}
    assert truth[C][1]==decisions('other',ab)[1]
    A=expected(tag,k=0)[0]
    B,s=expected(tag)
    Z=expected(tag,step=5)[0]
    assert Z[4]!=expected(tag,'other',step=5)[0][4]
    H,h=expected(tag,k=5)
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
            assert row==dict(kind='grant',k=k,start=start,name=name,display=display,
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
    check_workers(C,ab,end=5)
    visit('begin',0,READY,A,h,H,[10,10,0,0,0],ab[:5],mode=5,final='Step verified.')
    check_workers(C,ab,5)
    visit('locked',0,'LOCKED.',H,s,B,[6,6,0,0,0],ab[5:],final=COMPLETE)
    for j in (0,1):
        row=next(records)
        ticks=row['ticks']
        assert 0<ticks<=59659
        job='AB'[j]
        events=[e for e in truth[C][2] if e[0]==job]
        b=bytes([len(events),sum(item[0]==job for _,item in truth[C][1]),
                 sum(e[-1]=='C' for e in events),int(events[-1][1:3])])
        assert row==dict(kind='demand',job=j,arm=j+1,value=int.from_bytes(b,'little'),
            ticks=ticks,count=len(events),answer='Detail (hex) job reports notices critical last: '+
            job+' '+b.hex(' ').upper()+' demand')
    visit('demand',0,COMPLETE,B,s,demand=2,final='Checked detail.')
    visit('abandon',1,OFFER,B,s,mode=9,final='Reserve then accept locally?')
    visit('confirm',1,OFFER,B,s,Z,REVIEW,final='Accepted locally.')
    for role in range(3):
        visit('known'+str(role),role,SEALED if role==2 else KNOWN,Z,s,stop=role==2)
    check_workers(C,ab)
    visit('unbroken',0,READY,A,s,B,[16,16,0,0,0],ab,final=COMPLETE)
    visit('once',1,OFFER,B,s,Z,REVIEW,stop=True,final='Accepted locally.')

    def reject(label,volumes):
        for role in range(3):
            if label=='read-failure':
                row=next(records)
                assert row==dict(kind='read-error',role=role,failed=role+1)
            visit(label+'/'+str(role),role,REFUSE,volumes,ZERO,stop=role==2)

    for n in range(1,6):
        cut=expected(tag,step=n)[0]
        assert next(records)==dict(kind='cut',index=n,pin=PARK[n-1],writes=[0,0,n//2,(n-1)//2,1],
                                  before=digest(B),after=digest(cut),arms=0,halted=True)
        if n==1:
            assert cut==B[:4]+Z[4:]
            reject('orphan',cut)
            continue
        if n<5:
            visit('hold'+str(n),1,'HOLD.',cut,s)
            visit('repair'+str(n),2,'Partial review.',cut,s,Z,[0,0,2-n//2,2-(n-1)//2,0],
                  final='Copies reconciled. No new event.')
        visit('closed'+str(n),1,KNOWN,Z,s,stop=True)
    labels=[]
    for label,volumes,serial in invalid(tag):
        if label=='lost-review':assert volumes==Z[:2]+A[2:4]+Z[4:]
        if label=='other-history':assert volumes==Z[:4]+expected(tag,'other',step=5)[0][4:]
        if label=='read-failure':assert serial==label
        reject(label,volumes)
        labels.append(label)
    assert labels==['lost-review','stale-work','stale-mark','other-history','missing','wrong-label',
                    'bad-marker','torn','extra','blank','wrong-serial','read-failure']
    for case,role,before,state,point in changes(tag):
        assert point!=before[4]
        visit(case,role,(READY,OFFER,'Partial review.')[role],before,ZERO,before[:4]+(point,),
              stop=True,final=REFUSE)
    assert Z[:2]+A[2:]==B
    visit('rewind-all',1,OFFER,B,s,Z,REVIEW,stop=True,final='Accepted locally.')
    for tag,name,order in ((tags[1],'allow',[1,0]),(tags[2],'veto',[0,1])):
        truth[name]=decisions(name,order)
        check_workers(name,order,end=2)
        blank=expected(tag,name,0)[0]
        end,st=expected(tag,name)
        assert list(st[24:26])==[int(name=='veto'),1]
        visit(name,0,READY,blank,st,end,[4,4,0,0,0],order,model=1,final=COMPLETE)
        visit(name+'-reopen',0,COMPLETE,end,st)
        visit(name+'-review',1,OFFER,end,st,mode=4,stop=True)
    assert list(records)==[dict(kind='passed',visits=ident)]
    assert not returns and grants==20 and machines==25 and ident==69
    print(f'{machines} ordinary sessions / {ident} role visits / {grants} worker returns; 5 separate cut producers')
    print('3 repairs; 39 cold refusals, 3 confirmation changes; 1 repeat after all five disks rewound')
    print('host only: 4 x 729 combinations x 3 roles')


if __name__=='__main__':audit(sys.argv[1])
