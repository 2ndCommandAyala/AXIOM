"""Independent offline trace, SQL decisions, exact wire bytes and role deltas."""
from pathlib import Path
from hashlib import sha256
from collections import Counter
import json,sys,re
sys.path.insert(0,str(Path(__file__).resolve().parent))
from audit95 import PLAN as REFERENCES
from audit94 import (Shift,mirror,expected,digest,ACTIONS,PROMPTS,NONE,FULL,IDLE,FAIL,SEAL,
                     COMPLETE,READY,KNOWN,REFUSE)
assert __debug__
PIN='4674bfbfd1cacf8fc2edf73df8d5b6ae9416154da81b3501563f11d883e6fb09'
PLANS=[['plain','renew'],['manual','plain'],['veto','manual'],['veto','veto']]
ORDER={'plain':'312','renew':'123','manual':'132','veto':'12'}


def closed(s):
    assert s.k==s.n
    data=s.t.encode()+s.text+bytes([s.switch])+bytes(j+1 for j in s.order)
    log=mirror(b'AX83ASK1'+data)+mirror(b'AX83ACK1'+data)
    return s.body[:2]+tuple(x[:512]+log+x[1536:] for x in s.body[2:4])+(
        s.body[4][:512]+mirror(b'AX92USE1'+data)+s.body[4][1024:],)


def field(s):
    triple=bytes(x for e in s.events for x in ('AB'.index(e[0]),int(e[1:3]),'VFCD'.index(e[-1])))
    return b'AX97NEXT'+bytes([s.n])+s.row+bytes([0,s.request,s.switch])+triple.ljust(30,b'\0')+bytes(i+1 for i in s.order).ljust(10,b'\0')


def combine(old,stamp,vols):
    if old is None:return vols
    assert len(stamp)==56
    merged=[]
    for a,b in zip(old,vols,strict=True):
        assert a[:512]==b[:512]
        parts=[]
        for i in range(512,10752,512):
            sector=b[i:i+512]
            parts.append(mirror(sector[:200]+stamp) if any(sector) else bytes(512))
        merged.append(a[:10752]+b''.join(parts)+bytes(1048576-20992))
    return tuple(merged)


def sequence(take,score,plan):
    t=take('pair',True)
    tag=t['tag']
    assert t==dict(kind='pair',cases=plan,tag=tag)
    total=NONE
    turns=0
    prior=stamp=None
    def transition(case,role,text,arms=0,writes=NONE):
        nonlocal total,turns
        assert take('area')==dict(kind='area',index=lane)
        rec=take('switch')
        turns+=1
        total=[u+v for u,v in zip(total,writes,strict=True)]
        assert rec['status'].startswith(text)
        assert rec==dict(kind='switch',tag=tag,case=case,role=role,status=rec['status'],arms=arms,
                         writes=writes,total=total,returns=turns,offer=0,debits=0,media=digest(body)),case
    def event(action,mode=0):
        x=take('event')
        frame=None
        if action=='grant':
            pos=s.grant()
            e=s.events[pos]
            ticks=x['frame'][4]
            assert 0<ticks<=59659
            frame=[pos,s.job[pos],int(e[1:3])+1+256*'VFCD'.index(e[-1]),
                   ACTIONS.index(s.actions[pos]),ticks,s.arms]
            mode=6 if s.k==s.n else 5
        prefix=COMPLETE if mode==6 else PROMPTS['resume' if action.startswith('resume-') else action]
        assert x['status'].startswith(prefix),action
        truth=dict(kind='event',action=action,k=s.k,mode=mode,active=s.active,paused=s.paused,
                   manual=s.manual,models=s.models,arms=s.arms,checks=s.checks,writes=s.writes(),
                   status=x['status'],frame=frame,display=s.rows,state=s.text.hex(),
                   media=digest(combine(prior,stamp,s.body)))
        assert x==truth,(action,[k for k in truth if x.get(k)!=truth[k]])
        score[action]+=1
    def propose():
        s.models+=1
        s.arms+=1
        s.checks+=1
        event('proposal',1)
        s.active=1
        s.checks+=1
        event('activate')
    for lane,recipe in enumerate(plan):
        if lane:transition('partial-input',0,'Enter header')
        s=Shift(tag,recipe,ORDER[recipe])
        event('boot')
        if s.request:propose()
        event('grant')
        s.active=0
        s.paused=1
        event('pause')
        how='renew' if recipe=='veto' else recipe
        if how=='renew':propose()
        event('ask-'+how,8 if how=='manual' else 7)
        s.manual=int(how=='manual')
        s.paused=0
        event('resume-'+how,5)
        while s.k<s.n:event('grant')
        body=combine(prior,stamp,s.body)
        transition('work',0,COMPLETE,s.arms,s.writes())
        for j,letter in enumerate('AB'):
            x=take('demand')
            items=[e for e in s.events if e[0]==letter]
            vec=bytes([len(items),sum(notice[0]==letter for _,notice in s.proposals),
                       sum(e[-1]=='C' for e in items),int(items[-1][1:3])])
            assert 0<x['ticks']<=59659
            assert x==dict(kind='demand',job=j,arm=j+1,count=len(items),ticks=x['ticks'],
                value=int.from_bytes(vec,'little'),answer='Detail (hex) job reports notices critical last: '+
                letter+' '+vec.hex(' ').upper()+' demand')
        transition('details',0,'Checked detail.',2)
        transition('pending',1,'Reserve then accept')
        body=combine(prior,stamp,closed(s))
        transition('accepted',1,'Accepted locally.',writes=FULL)
        score['decisions']+=1
        if not lane:prior,stamp=body,field(s)
    for lane in range(2):
        for role in (0,2,1):
            if not lane or role!=1:transition('closed',role,'Sealed copies.' if role==2 else KNOWN)
    assert take('sealed')==dict(kind='sealed',tag=tag,returns=turns,total=total,media=digest(body))
    assert turns==14 and total[2:]==[4,4,2]
    score['pair-writes']+=sum(total)


def audit(path):
    assert sha256(Path('build/history98.img').read_bytes()).hexdigest()==PIN
    stream=iter(map(json.loads,Path(path).read_text().splitlines()))
    score=Counter()
    labels=set()
    def take(k,new=False):
        x=next(stream)
        assert x['kind']==k,(k,x['kind'])
        if new:
            t=x['tag']
            assert re.fullmatch('[0-9A-F]{8}',t) and t not in labels
            labels.add(t)
        score[k]+=1
        return x
    assert take('begin')==dict(kind='begin',pin=PIN)
    for plan in PLANS:sequence(take,score,plan)
    assert (score['grant'],score['demand'],score['switch'],score['pair-writes'])==(21,16,56,124)
    faults(take,score)
    assert take('end')=={'kind':'end'} and next(stream,None) is None
    print(json.dumps(dict(score),sort_keys=True))


def faults(take,score):
    def opening(case,role,text,start,finish=None,writes=NONE,lane=1):
        x=take('open')
        assert x['screen'].startswith(text),(x['screen'],text)
        note=SEAL if any(writes) else FAIL if text==REFUSE else IDLE
        assert x==dict(kind='open',tag=t,case=case,role=role,lane=lane,screen=x['screen'],
                       before=digest(start),after=digest(finish or start),writes=writes,
                       receipt=[0,0,sum(writes),note,0,0]),case
        score['rejections']+=int(text==REFUSE)
        score['repairs']+=int(any(writes))
        score['filled']+=sum(writes)

    for prefix,count in [('work',4),('review',5)]:
        for k in range(1,count+1):
            row=take('cut',True)
            t=row['tag']
            case=prefix+'Cut'+str(k)
            pin=sha256(Path('build',case+'98.img').read_bytes()).hexdigest()
            seal=expected(t,step=5)[0]
            prior=Shift(t,'plain95','24568137')
            while prior.k<prior.n:prior.grant()
            assert closed(prior)==seal
            stamp=field(prior)
            if prefix=='work':
                start=seal
                writes=[(k+1)//2,k//2,0,0,0]
                done=expected(t,k=1)[0]
                lane=tuple(d[:512*(1+n)]+bytes(len(d)-512*(1+n)) for d,n in zip(done,writes,strict=True))
            else:
                start=combine(seal,stamp,expected(t)[0])
                writes=[0,0,k//2,(k-1)//2,1]
                lane=expected(t,step=k)[0]
            end=combine(seal,stamp,lane)
            assert row==dict(kind='cut',tag=t,case=case,pin=pin,before=digest(start),
                  after=digest(end),writes=writes,arms=int(prefix=='work' and k>=3))
            if prefix=='work':
                opening(case,0,[REFUSE,'UNCERTAIN grant.',REFUSE,'LOCKED.'][k-1],end)
            elif k==1:
                for role in range(3):opening(case,role,REFUSE,end)
            else:
                if k<5:
                    opening(case,1,'HOLD.',end)
                    repaired=combine(seal,stamp,seal)
                    opening(case,2,'Copies reconciled.',end,repaired,[a-b for a,b in zip(FULL,writes,strict=True)])
                    end=repaired
                opening(case,1,KNOWN,end)
            opening('first-retained',1,KNOWN,end,lane=0)
    x=take('transition',True)
    t=x['tag']
    first=expected(t,step=5)[0]
    assert x==dict(kind='transition',tag=t,media=digest(first),writes=NONE)
    opening('transition',0,READY,first)
    old=Shift(t,'plain95','24568137')
    while old.k<old.n:old.grant()
    assert closed(old)==first
    before=combine(first,field(old),old.body)
    both=combine(first,field(old),first)
    def replace(prev):return tuple(v[:10752]+b[10752:] for v,b in zip(prev,both,strict=True))
    partial=replace(expected(t,step=4)[0])
    p=bytearray(both[4])
    p[10952]^=1
    p[11208]^=1
    for name,value in [('predecessor',replace(expected(t,'other',step=5)[0])),
                       ('incomplete',partial),('complement',both[:4]+(bytes(p),)),
                       ('keep-reservation',before[:4]+both[4:]),
                       ('missing-first',expected(t,k=0)[0])]:
        for role in range(3):opening(name,role,REFUSE,value)
    for role in range(3):opening('surviving-second',role,REFUSE,partial,lane=0)
    opening('sealed',1,KNOWN,both)
    opening('rewind-empty',0,READY,first)
    assert take('repeat')==dict(kind='repeat',tag=t,before=digest(before),after=digest(both),
                              writes=FULL,receipt=[0,0,5,SEAL,0,0])
    assert score['repairs']==3 and score['filled']==6 and score['rejections']==23


if __name__=='__main__':
    arg,=sys.argv[1:]
    audit(arg)
