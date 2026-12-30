"""Reconstruct work, accepted states and permitted recovery writes offline."""
import sys,json,re
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from record83 import files,digest,CASES,invalid
from fixtures84 import reference_cuts,substitutions
from audit83 import score,PINS,READY,LOCK,STOP,REFUSE,ASK,OFFER,HOLD,NONE,EMPTY

assert __debug__
IMAGES={
    'mend84.img':'49374627d663de56d4e23f89f843d68f6cbbb4ca176e3058ee452f210fcee6fa',
    'pause84_1.img':'d174e6a25a459b33f2250142e8863f552891248b509df71449da9a7e2ab5dea3',
    'pause84_2.img':'bd514641fbb913e65c8ff7334784300732c4a6f78b28ac8bb146d033bf68ec33',
    'pause84_3.img':'9c493c29630f123edd9bca2c71bb33169956e2aa09bad2c5c69c1e486973c62d',
}
PART='Partial review.'
MEND='Fill missing sectors only?'
SEALED='Sealed copies.'
DONE='Copies reconciled. No new event.'


def audit(path):
    rows=[json.loads(line) for line in path.read_text().splitlines()]
    tags=rows[0]['tags']
    assert rows[0]==dict(kind='start',images=IMAGES,prior=PINS,tags=tags)
    assert len(tags)==len(set(tags))==18 and all(re.fullmatch('[A-F0-9]{8}',t) for t in tags)
    assert not set(tags)&({x[0] for x in reference_cuts()}|{'FFFFFFFF'})
    index=0

    def check(label,t,b,z,writes,s,status,final,mode,role=None,frames=(),models=0,park=0,n=0):
        nonlocal index
        index+=1
        d=rows[index]
        want=dict(id=index,case=label,tag=t,before=digest(b),after=digest(z),writes=writes,
                  state=s.hex(),arms=models+len(frames),models=models,initial=status,mode=mode,final=d['final'])
        if role:
            want.update(kind='boot',role=role,frames=list(frames),park=park)
        else: want.update(kind='repair',prefix=n,cut=park)
        assert d==want,(label,[k for k in want if d.get(k)!=want[k]])
        assert d['final'].startswith(final),label
        assert not any(writes[2:] if role=='work' else writes[:2])
        return bytes.fromhex(d['state'])

    def unchanged(label,t,b,s,status,n=0,final=STOP,mode=2):
        check(label,t,b,b,NONE,s,status,final,mode,n=n)

    def fill(label,t,b,z,s,n,delta=0):
        m=n+delta if delta else 4
        # Number of retained sectors on each copy is independent of the host driver.
        writes=[0,0,(m+1)//2-(n+1)//2,m//2-n//2]
        assert sum(writes)==m-n and b[:2]==z[:2]
        for j,start in enumerate(((n+1)//2,n//2)):
            length=(start+1)*512
            assert b[2+j][:length]==z[2+j][:length] and not b[2+j][length:].strip(bytes(1))
        check(label,t,b,z,writes,s,PART,MEND if delta else DONE,9 if delta else 6,park=delta,n=n)

    i=prefixes=repairs=changes=vetoes=reports=proposals=0
    lateness=[0,0]
    late=[0,0]
    for name,(_,raw,learned) in CASES.items():
        for phase,model in enumerate(('',learned or 'w')):
            t=tags[i]
            i+=1
            p=name+'/'+(model or 'ab')+'/'
            initial=files(t,name,model,0)[0]
            work,s=files(t,name,model)
            end=files(t,name,model,progress=4)[0]
            count=len(raw.split())
            order=sorted(range(count),key=lambda k:s[36+8*k])
            assert [s[36+8*k] for k in order]==list(range(1,count+1))
            live=check(p+'work',t,initial,work,[2*count,2*count,0,0],s,READY,STOP,2,'work',order,phase)
            saved=check(p+'reference',t,work,end,[0,0,2,2],s,OFFER,STOP,2,'review')
            assert live==saved
            results=score(live)
            if not phase:
                baseline,original=results,order
                reports+=count
                proposals+=len(results[1])
            else:
                assert results[:2]==baseline[:2] and all(a<=b for a,b in zip(results[2],baseline[2]))
                changes+=int(order!=original)
                vetoes+=int(bool(s[25] and s[24] and order==original))
            lateness[phase]+=sum(results[2])
            late[phase]+=results[3]
            for n in range(1,4):
                part=files(t,name,model,progress=n)[0]
                check(p+f'cut{n}',t,work,part,[0,0,(n+1)//2,n//2],s,OFFER,ASK,9,'review',park=n)
                fill(p+f'fill{n}',t,part,end,s,n)
                repairs+=1
            unchanged(p+'sealed',t,end,s,SEALED)
            for k in range(count):
                prior=files(t,name,model,k)[0][:2]+end[2:]
                check(p+f'old{k}',t,prior,prior,NONE,EMPTY,REFUSE,STOP,2,'work')
                prefixes+=1
    assert (i,prefixes,repairs,reports,proposals,changes,vetoes)==(16,82,48,41,30,3,2)
    assert lateness==[17,14] and late==[11,9]
    t=tags[16]
    end,s=files(t,'gap','v',progress=4)
    for n in range(1,4):
        partial=files(t,'gap','v',progress=n)[0]
        for delta in range(1,5-n):
            mark=f'{n}-{delta}'
            saved=files(t,'gap','v',progress=n+delta)[0]
            fill('pause/'+mark,t,partial,saved,s,n,delta)
            if n+delta<4: fill('restart/'+mark,t,saved,end,s,n+delta)
            else: unchanged('restart/'+mark,t,saved,s,SEALED)
    for t,k,actual,restored,s,sealed in reference_cuts():
        for source,bodies in (('cut',actual),('restored',restored)):
            label=f'equal/{k}/{source}'
            if k==4: unchanged(label,t,bodies,s,SEALED)
            else: fill(label,t,bodies,sealed,s,k)
        assert all(rows[index-1][key]==value for key,value in rows[index].items() if key not in ('id','case'))
    t=tags[17]
    initial,s=files(t,'gap','v')
    short,h=files(t,'gap','v',1)
    part=files(t,'gap','v',progress=2)[0]
    unchanged('blank',t,initial,s,HOLD)
    unchanged('gap',t,short,h,HOLD)
    unchanged('premature',t,short[:2]+part[2:],EMPTY,REFUSE)
    for a in ('queued','cancel','pending','stale','stop'):
        pending=a=='pending'
        unchanged(a,t,part,s,PART,2,MEND if pending else STOP,9 if pending else 2)
    for label,body in invalid(t):
        unchanged('bad/'+label,t,body,EMPTY,REFUSE)
    for label,n,before,after in substitutions(t):
        assert before!=after
        check('swap/'+label,t,before,after,NONE,EMPTY,PART,REFUSE,6,n=n)
    t=tags[1]
    prior=files(t,'gap','v',1)[0]
    complete,s=files(t,'gap','v')
    sealed=files(t,'gap','v',progress=4)[0]
    check('joint-work',t,prior,complete,[2,2,0,0],s,LOCK,'Complete journal.',6,'work',[0],1)
    for case in ('joint-accept','review-rollback'):
        check(case,t,complete,sealed,[0,0,2,2],s,OFFER,STOP,2,'review')
    assert index==294 and rows[index+1:]==[dict(kind='passed',boots=index)]
    print('verified 294 boots; 48 repairs of 16 shifts; 82 earlier work pairs stopped')
    print('41 reports and 30 proposals per phase; 3 changes, 2 vetoes; late proposals 11 -> 9')
    print('6 interrupted repairs; 4 indistinguishable pairs; 25 bad configurations; 12 live substitutions')
    print('No new acceptance by recovery. Loss of both review records still permits repetition.')


if __name__=='__main__':
    if len(sys.argv)!=2: sys.exit('usage: audit84.py LOG.jsonl')
    audit(Path(sys.argv[1]))
