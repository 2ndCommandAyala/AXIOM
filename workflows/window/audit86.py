"""Rebuild each expected file from the inputs and compare with cold roles."""
from pathlib import Path
from statistics import median
import json,re,sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from record83 import CASES,files,digest
from audit83 import READY,LOCK,REFUSE,OFFER,KNOWN,HOLD,ASK,EMPTY,NONE
from audit85 import PART,SEALED

assert __debug__
PIN='6c9ea7de3134cbcf9ca55438dd997ae6e29ea54c002fa0b31af72fc82a617340'
COLD='eebe492cfed5d76f61c39c03e07a85f9ab878d1f67cf31f9045a7d37ff983528'


def audit(path):
    from hashlib import sha256
    ref=Path('evidence/rehearsal/roles85.jsonl').read_bytes()
    assert sha256(ref).hexdigest()==COLD
    cold={r['case']:r for r in map(json.loads,ref.splitlines())
          if r['kind']=='role' and not r['overlay']}
    rows=iter(map(json.loads,path.read_text().splitlines()))
    first=next(rows)
    tags=first['tags']
    assert first==dict(kind='start',tags=tags,pin=PIN)
    assert len(tags)==len(set(tags))==18 and all(re.fullmatch('[A-F0-9]{8}',s) for s in tags)
    elapsed=[]
    seq=count=halts=changes=0
    last=None
    seen=set()

    def visit(label,role,status,before,state=EMPTY,after=None,writes=NONE,frames=(),
              models=0,action='f8',mode=None,screen=None):
        nonlocal last,seq,count,halts,changes
        r=next(rows)
        count+=1
        if last:
            assert last['after']==digest(before) and tag==last['tag']
            if label in cold:changes+=int(last['role']!=role)
        total=[x+y for x,y in zip(last['total'] if last else NONE,writes)]
        resume=action=='f8'
        if resume:
            elapsed.append(r['transition']['us'])
            assert type(elapsed[-1])==int and elapsed[-1]>0
            seq+=1
        else:halts+=1
        ev=dict(guest=True,reason='guest-reset')
        boundary=dict(events=[ev,ev] if resume else [],firmware='resume/hard/floppy' if resume else 'halt',
                      us=elapsed[-1] if resume else 0)
        assert r==dict(kind='visit',case=label,id=count,tag=tag,role=role,initial=status,
                       final=r['final'],mode=r['mode'],before=digest(before),after=digest(after or before),
                       writes=writes,total=total,frames=list(frames),arms=models+len(frames),models=models,
                       state=state.hex(),action=action,transition=boundary,returns=seq,
                       same_process=True,same_files=True),label
        if role:assert not r['arms'] and writes[:2]==[0,0]
        else:assert writes[2:]==[0,0]
        if label in cold:
            assert label not in seen
            seen.add(label)
            for field in ('initial','role','state','writes','frames','models','arms'):
                assert cold[label][field]==r[field],(label,field)
        if mode is not None:assert r['mode']==mode,label
        if screen:assert r['final'].startswith(screen),label
        last=r if resume else None
        if not resume:seq=0

    i=0
    for name,(_,raw,choice) in CASES.items():
        for model in ('',choice or 'w'):
            tag=tags[i]
            i+=1
            p=name+'/'+(model or 'ab')+'/'
            n=len(raw.split())
            a=files(tag,name,model,0)[0]
            b,s=files(tag,name,model)
            c=files(tag,name,model,progress=4)[0]
            order=sorted(range(n),key=lambda k:s[36+8*k])
            visit(p+'dispatch',0,READY,a,s,b,[2*n]*2+[0,0],order,int(bool(model)),
                  mode=6,screen='Complete journal.')
            visit(p+'review',1,OFFER,b,s,c,[0,0,2,2],mode=6,screen='Accepted locally.')
            visit(p+'repeat',1,KNOWN,c,s,mode=6)
            visit(p+'sealed',2,SEALED,c,s,action='stop',mode=6)
            earlier=files(tag,name,model,n-1)[0][:2]+c[2:]
            visit(p+'older',0,REFUSE,earlier,action='stop',mode=6)
    tag=tags[16]
    def sets():
        return [files(tag,'gap','v',i,progress=n) for i,n in ((0,0),(1,0),(2,0),(2,4))]
    (a,_),(b,h),(c,s),(z,_)=sets()
    visit('common/blank',2,HOLD,a,mode=6)
    visit('common/hidden',0,READY,a,h,b,[2,2,0,0],[1],1,mode=5)
    visit('common/incomplete',1,HOLD,b,h,mode=6)
    visit('common/locked',0,LOCK,b,s,c,[2,2,0,0],[0],1,mode=6)
    visit('common/pending',1,OFFER,c,s,mode=9,screen=ASK)
    visit('common/withdrawn',1,OFFER,c,s,mode=4,screen=OFFER)
    visit('common/review',1,OFFER,c,s,z,[0,0,2,2],mode=6)
    visit('common/known',0,KNOWN,z,s,action='stop',mode=6)
    for n in range(1,4):
        part=files(tag,'gap','v',progress=n)[0]
        cut=next(rows)
        assert cut==dict(kind='boot',id=n,case='cut/'+str(n),tag=tag,role='review',
                         initial=OFFER,final=cut['final'],state=s.hex(),mode=9,park=n,
                         before=digest(c),after=digest(part),writes=[0,0,(n+1)//2,n//2],
                         models=0,arms=0,frames=[]) and cut['final'].startswith(ASK)
        visit('common/paused'+str(n),0,HOLD,part,s,mode=6)
        visit('common/repair'+str(n),2,PART,part,s,z,[0,0,2-(n+1)//2,2-n//2],
              mode=6,screen='Copies reconciled.')
        visit('common/verified'+str(n),1,KNOWN,z,s,action='stop',mode=6)
    assert seen==cold.keys() and len(seen)==97 and changes==43 and len(elapsed)==61
    tag=tags[17]
    (a,_),(b,h),(c,s),(z,_)=sets()
    part=files(tag,'gap','v',progress=1)[0]
    for label,role,body,start,state,m,screen in (
       ('model',0,a,READY,EMPTY,1,'All 4096 checks'),
       ('input',0,a,READY,EMPTY,3,'Enter header'),
       ('resume',0,b,LOCK,h,7,'Resume this checked'),
       ('accept',1,c,OFFER,s,9,ASK),('repair',2,part,PART,s,9,'Fill missing')):
        visit('drop/'+label,role,start,body,state,models=int(not role),mode=m,screen=screen)
        visit('fresh/'+label,role,start,body,state,action='stop',mode=4 if role else 0,screen=start)
    for role,body,status,state in ((0,a,READY,EMPTY),(1,c,OFFER,s),(2,part,PART,s)):
        for k in ('esc','f10','chord','f8+y'):
            visit('halt/'+str(role)+'/'+k,role,status,body,state,models=int(role==0),
                  action=k,mode=9 if role else 0)
    assert (count,len(elapsed),halts,last)==(119,66,53,None)
    assert list(rows)==[dict(kind='passed',visits=119,cuts=3)]
    print('119 role visits, 53 emulator sessions, 3 separate interrupted-write fixtures')
    print('61 common returns, 43 role changes, 97 cold comparisons; 5 abandoned choices, 12 halt controls')
    print('66 guest returns, 132 guest-reset events, 66 firmware hard reboots; no host relaunch within a sequence')
    print('F8 to neutral menu (microseconds):',min(elapsed),median(elapsed),max(elapsed))


if __name__=='__main__':audit(Path(sys.argv[1]))
