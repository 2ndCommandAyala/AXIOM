"""Audit saved observations from complete synthetic inputs, offline."""
import sys,json,re
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from record83 import files,CASES,invalid,changes,digest,notice_list

assert __debug__
PINS={
    'dispatch83.img':'e8da55c6a29887f31333710f5f5cf3c004b0f51b49f7c0cef82986a0d5eda946',
    'accept83.img':'6e213a810c378735f467cde94a422e433102fc2e8f2db0a2eb21e49edb3cf159',
    'park83_1.img':'fe690022e5f556b6ee495f3553f634f8a01530d3f75dab2a88df3f687143cc4c',
    'park83_2.img':'df14f09b337bd224e7684d0888003baf654ac63c68f8774b45c502b51140a951',
    'park83_3.img':'05ae6c9ed58a2eb23dfe4ef4af1ea01864ae7e9698bdd7683a95a6518acae30b',
    'park83_4.img':'0b52eb35c3081c6bab24536368c2fae661b8f50fc8bd59d80746190700ac9043',
}
READY='Baseline ready.'
LOCK='LOCKED.'
REFUSE='MEDIA REFUSED.'
STOP='STOPPED.'
OFFER='Verified shift.'
ASK='Accept this complete set'
KNOWN='Already accepted.'
HOLD='HOLD.'
EMPTY=bytes(168)
NONE=[0]*4


def score(s):
    decisions=[]
    losses=[]
    late=0
    for i in range(s[2]):
        j,run,sig,action,t,visible,admit,level=s[32+8*i:40+8*i]
        assert 0<t<=visible<=s[2] and visible==max(s[36:37+8*i:8])
        decisions.append((j,run,sig,action,admit,level))
        losses.append(max(0,visible-s[20+j]))
        late+=int(action in (4,5,6,7) and losses[-1]>0)
    return decisions,notice_list(s),losses,late


def audit(path):
    rows=[json.loads(s) for s in path.read_text().splitlines()]
    tags=rows[0]['tags']
    assert rows[0]==dict(kind='start',images=PINS,tags=tags)
    assert len(tags)==len(set(tags))==21 and 'FFFFFFFF' not in tags
    assert all(re.fullmatch('[A-F0-9]{8}',t) for t in tags)
    index=0

    def expect(label,tag,role,before,start,state=EMPTY,*,after=None,writes=NONE,
               frames=(),models=0,final=STOP,mode=2,park=0):
        nonlocal index
        index+=1
        d=rows[index]
        want=dict(kind='boot',id=index,case=label,tag=tag,role=role,initial=start,
                  final=d['final'],before=digest(before),after=digest(after or before),writes=writes,
                  frames=list(frames),models=models,arms=models+len(frames),mode=mode,state=state.hex(),park=park)
        assert d==want,(label,[k for k in want if d.get(k)!=want[k]])
        assert d['final'].startswith(final),label
        assert d['writes'][:2]==[0,0] if role=='review' else d['writes'][2:]==[0,0]
        return bytes.fromhex(d['state'])

    i=old=total=changed=vetoes=notices=0
    lateness=[0,0]
    late=[0,0]
    for name,(_,raw,learned) in CASES.items():
        n=len(raw.split())
        for phase,model in enumerate(('',learned or 'w')):
            tag=tags[i]
            i+=1
            prefix=name+'/'+(model or 'ab')+'/'
            initial=files(tag,name,model,0)[0]
            work,s=files(tag,name,model)
            sealed=files(tag,name,model,progress=4)[0]
            order=sorted(range(n),key=lambda p:s[36+p*8])
            assert [s[36+p*8] for p in order]==list(range(1,n+1))
            observed=expect(prefix+'work',tag,'work',initial,READY,s,after=work,
                            frames=order,models=phase,writes=[2*n,2*n,0,0])
            accepted=expect(prefix+'accept',tag,'review',work,OFFER,s,after=sealed,writes=[0,0,2,2])
            assert observed==accepted
            for role in ('work','review'):
                expect(prefix+'again-'+role,tag,role,sealed,KNOWN,s)
            for k in range(n):
                earlier=files(tag,name,model,k)[0]
                expect(prefix+f'old-{k}',tag,'work',earlier[:2]+sealed[2:],REFUSE)
                old+=1
            variant,other=files(tag,name,model,variant=True)
            assert other!=s and notice_list(other)==notice_list(s)
            expect(prefix+'other',tag,'review',variant[:2]+sealed[2:],REFUSE)
            results=score(accepted)
            if not phase:
                baseline=results
                first_order=order
                total+=n
                notices+=len(results[1])
            else:
                assert results[:2]==baseline[:2]
                assert all(a<=b for a,b in zip(results[2],baseline[2]))
                changed+=int(order!=first_order)
                vetoes+=int(s[25] and s[24]!=0 and order==first_order)
            lateness[phase]+=sum(results[2])
            late[phase]+=results[3]
    assert (i,old,total,notices,changed,vetoes)==(16,82,41,30,3,2)
    assert lateness==[17,14] and late==[11,9]
    t=tags[16]
    b,s=files(t,'gap','v')
    hidden,h=files(t,'gap','v',1)
    assert not h[3] and h[4]==1 and not h[23]
    expect('hidden',t,'review',hidden,HOLD,h)
    expect('empty',t,'review',files(t,'gap','v',0)[0],HOLD)
    for case in ('queued','cancel','pending','reboot','stop'):
        pending=case=='pending'
        expect(case,t,'review',b,OFFER,s,final=ASK if pending else STOP,mode=9 if pending else 2)
    for k,a in enumerate(tags[17:],1):
        fresh,s=files(a,'gap','v')
        parked=files(a,'gap','v',progress=k)[0]
        expect(f'cut-{k}',a,'review',fresh,OFFER,s,after=parked,writes=[0,0,(k+1)//2,k//2],
               final=ASK,mode=9,park=k)
        for role in ('work','review'):
            expect(f'restart-{k}-{role}',a,role,parked,KNOWN if k==4 else HOLD,s)
    for label,body in invalid(t):
        expect('reject-'+label,t,'review',body,REFUSE)
    for label,before,after in changes(t):
        dispatch=label=='before-grant'
        expect(label,t,'work' if dispatch else 'review',before,LOCK if dispatch else OFFER,
               after=after,final=REFUSE,mode=6)
    t=tags[1]
    prior=files(t,'gap','v',1)[0]
    complete,s=files(t,'gap','v')
    sealed=files(t,'gap','v',progress=4)[0]
    expect('joint-work',t,'work',prior,LOCK,s,after=complete,frames=[0],models=1,
           writes=[2,2,0,0],mode=6,final='Complete journal.')
    for case in ('joint-accept','review-rollback'):
        expect(case,t,'review',complete,OFFER,s,after=sealed,writes=[0,0,2,2])
    assert index==214 and rows[index+1:]==[dict(kind='passed',boots=index)]
    print('verified',index,'boots; 16 local acceptances; 32 repeat inspections; 82 older pairs stopped')
    print('per phase: 41 reports, 30 proposals; 3 changes, 2 vetoes; late notices',late,'review loss',lateness)
    print('16 changed inputs, 25 invalid sets and 5 live changes stopped; cuts: 3 holds, 1 complete')
    print('limit: resetting both review copies allowed reacceptance; full rollback also repeated a grant')


if __name__=='__main__':
    if len(sys.argv)!=2: sys.exit('usage: audit83.py LOG.jsonl')
    audit(Path(sys.argv[1]))
