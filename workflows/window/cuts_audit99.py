"""Reconstruct the nine cut states, repairs and the rollback counterexample."""
from pathlib import Path
import json,re,sys
from hashlib import sha256
from collections import Counter
sys.path.insert(0,str(Path(__file__).resolve().parent))
from sources_audit99 import PIN,History,word,view,mirror,combine,digest,expected as old
from audit95 import (READY,KNOWN,REFUSE,NONE,FULL,IDLE,FAIL,SEAL,LOCK,PART,OFFER,INTENT,WORK)
assert __debug__

def expected(t,name='compat',k=None,step=0):
    body,state=old(t,name,k,step)
    # These controls use only the original policy. The tag is unchanged.
    def patch(v):
        pieces=[v[:512]]
        for n in range(1,21):
            p=v[512*n:512*n+256]
            if not any(p):
                pieces.append(bytes(512))
                continue
            if p[:8]==b'AX83LOG1':
                p=b'AX99LOG1'+p[8:50]+word('O'*((n+1)//2))+p[54:]
            else:
                p=b'AX99'+p[4:195]+word('O'*p[18])+p[199:]
            pieces.append(mirror(p))
        return b''.join(pieces)+v[10752:]
    return tuple(map(patch,body)),state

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
            pin=sha256(Path('build',case+'99.img').read_bytes()).hexdigest()
            seal=expected(t,step=5)[0]
            prior=History(t,'plain95','24568137','OOOOOOOO')
            while prior.k<prior.n:prior.grant()
            assert prior.sealed()==seal
            stamp=prior.stamp()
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
    old=History(t,'plain95','24568137','OOOOOOOO')
    while old.k<old.n:old.grant()
    assert old.sealed()==first
    before=combine(first,old.stamp(),old.body)
    both=combine(first,old.stamp(),first)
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


    t=take('damage',True)['tag']
    a=History(t,'timing','123','Www')
    b=History(t,'timing','123','Ggg')
    for s in (a,b):
        for i in range(3):s.grant()
    original=combine(a.sealed(),a.stamp(),a.sealed())
    swapped=tuple(v[:10752]+x[10752:] for v,x in zip(b.sealed(),original,strict=True))
    for role in range(3):opening('source-only',role,REFUSE,swapped)
    from audit97 import Shift,closed,field
    previous=Shift(t,'timing','123')
    for i in range(3):previous.grant()
    legacy=closed(previous)
    old_pair=combine(legacy,field(previous),legacy)
    opening('legacy',1,REFUSE,legacy,lane=0)
    opening('legacy-pair',1,REFUSE,old_pair)
    opening('mixed',1,REFUSE,original[:2]+old_pair[2:])
    # Absolute file offsets rather than the test driver's logical addresses.
    for case,units,offset,change in [
            ('unknown','01',10802,6),('empty','01',10802,1),('continued-first','01',10802,4),
            ('future','01',10803,128),('crossed','01',11826,3),('intent-differs','01',11314,3),
            ('review','23',10947,1),('ack','23',11459,1),('reservation','4',10947,1),
            ('mirror','1',13618,1),('prefix','01',10956,1)]:
        out=list(original)
        for j in map(int,units):
            v=bytearray(out[j])
            v[offset]^=change
            if case!='mirror':v[offset+256]^=change
            out[j]=bytes(v)
        opening(case,1,REFUSE,tuple(out))
    for case,key,target in [('prior','esc',combine(b.sealed(),b.stamp(),a.sealed())),
                            ('current','c',combine(a.sealed(),a.stamp(),b.sealed()))]:
        x=take('changed')
        assert x['status'].startswith(REFUSE)
        assert x==dict(kind='changed',case=case,tag=t,key=key,screen=view(a,a)[0],
                       status=x['status'],receipt=[0,0,0,FAIL,0,0],writes=NONE,
                       before=digest(original),after=digest(target))
    assert score['rejections']==40


def audit(path):
    assert sha256(Path('build/source99.img').read_bytes()).hexdigest()==PIN
    rows=iter(map(json.loads,Path(path).read_text().splitlines()))
    score=Counter()
    tags=set()
    def take(k,new=False):
        x=next(rows)
        assert x['kind']==k
        if new:
            assert re.fullmatch('[0-9A-F]{8}',x['tag']) and x['tag'] not in tags
            tags.add(x['tag'])
        score[k]+=1
        return x
    assert take('begin')==dict(kind='begin',pin=PIN)
    faults(take,score)
    assert take('end')==dict(kind='end') and next(rows,None) is None
    print(json.dumps(dict(score),sort_keys=True))

if __name__=='__main__':audit(sys.argv[1])
