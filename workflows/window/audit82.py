"""Reconstruct the full boot sequence offline from the published input cases.
This checks observed data, not the provenance of a log or physical durability.
"""
import json,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from record82 import CASES,INPUTS,ZERO,record,digest,cuts,invalid

assert __debug__
IMAGE='c0a354b68670ce86c407c552e2d081ddb7675f42db69fc43ac42690cfdd0a110'
READY='Baseline ready.'
LOCK='LOCKED.'
REFUSE='MEDIA REFUSED.'
UNCERTAIN='UNCERTAIN grant.'
DONE='Complete journal.'
STOP='STOPPED.'
STEP='Step verified.'
EMPTY=bytes(168)


def audit(path):
    data=[json.loads(line) for line in path.read_text().splitlines()]
    assert data[0]==dict(kind='start',image=IMAGE)
    index=0

    def require(label,initial,before,after,writes,start,state,frames,models,mode,status,cut=0,failed=0):
        nonlocal index
        index+=1
        d=data[index]
        expected=dict(kind='boot',id=index,case=label,initial=initial,before=digest(before),
                      after=digest(after),writes=writes,start=start,units=state[4],visible=state[3],
                      notices=state[23],state=state.hex(),frames=frames,models=models,mode=mode,
                      arms=models+len(frames)+failed,cut=cut,status=d['status'])
        assert d==expected,(label,[k for k in expected if d.get(k)!=expected[k]])
        assert d['status'].startswith(status),label

    def inspect(label,initial,b,s=EMPTY,models=0,mode=2,status=STOP):
        require(label,initial,b,b,[0,0],s[4],s,[],models,mode,status)

    def run(label,name,k,n,manual=0,model=None):
        prev=record(name,2*k,manual if k>=manual else 0)[0]
        end,s=record(name,2*n,manual)
        order=[record(name,2*i,manual)[1][6] for i in range(k+1,n+1)]
        if model is None: model=int(bool(INPUTS[name][2]))
        complete=s[0]==2
        require(label,LOCK if k else READY,prev,end,[2*(n-k)]*2,k,s,order,
                model,6 if complete else 5,DONE if complete else STEP)
        return order

    total=hidden=notices=0
    for name,(_,raw,_) in CASES.items():
        n=len(raw.split())
        order=run(name+'/whole',name,0,n)
        split=[]
        for i in range(1,n+1):
            split.extend(run(f'{name}/grant/{i}',name,i-1,i))
            s=record(name,2*i)[1]
            hidden+=int(s[4]>s[3])
        assert order==split and sorted(order)==list(range(n))
        end,state=record(name,2*n)
        inspect(name+'/inspect',DONE,end,state)
        total+=n
        notices+=state[23]
    run('manual/review','timing',1,2,2,0)
    run('manual/restart','timing',2,3,2,1)
    full,manual=record('timing',6,2)
    inspect('manual/inspect',DONE,full,manual,mode=6,status=DONE)
    assert (record('timing',6)[1][45],manual[45])==(2,3)
    b,s=record('gap',2)
    assert (s[4],s[3],s[23])==(1,0,0)
    inspect('authority',LOCK,b,s,2)
    for name in ('gap','early'):
        for lab,reason in ((4,2),(5,4),(6,3)):
            pair,prior=record(name,3,lab=lab)
            failed=bytearray(prior)
            failed[0],failed[1],failed[5]=3,reason,2
            first=record(name,2,lab=lab)[1][6]
            require(f'failure/{name}/{lab}',READY,ZERO,pair,[3,3],0,failed,[first],1,6,
                    'Worker stopped.',failed=1)
            inspect(f'uncertain/{name}/{lab}',UNCERTAIN,pair,prior)
    for cut,status in enumerate((REFUSE,UNCERTAIN,REFUSE,DONE),5):
        sizes=[(cut+1)//2,cut//2]
        pair=tuple(record('gap',size)[0][i] for i,size in enumerate(sizes))
        working=record('gap',sizes[0])[1]
        require(f'cut/{cut}',READY,ZERO,pair,sizes,0,working,[1,0] if cut>=7 else [1],1,5,STEP,cut)
        inspect(f'restart/{cut}',status,pair,EMPTY if cut%2 else working)
    rejected=0
    for tag,bodies,_ in invalid():
        inspect('reject/'+tag,REFUSE,bodies)
        rejected+=1
    inspect('review',LOCK,b,s,1,7,'Resume this checked')
    inspect('confirmed',LOCK,b,s,1,5,'Resume confirmed.')
    for case in ('change-y','change-space'):
        # Failure clears the in-memory counters, not the host's disk statistics.
        require(case,LOCK,b,(b[0],ZERO[1]),[0,0],1,EMPTY,[],0,6,REFUSE)
    inspect('no-inheritance',LOCK,b,s)
    inspect('queued',LOCK,b,s,1)
    for name in ('over-a','over-b'):
        end,state=record(name,4)
        for k in (0,2):
            require(f'{name}/{k}',LOCK if k else READY,end if k else ZERO,end,[4-2*k]*2,k,
                    bytes([3,1])+state[2:],[0,1][k:],int(bool(INPUTS[name][2])),6,'Budget exhausted.')
    for i in (1,2): run(f'joint/{i}','gap',1,2)
    assert data[index+1:]==[dict(kind='passed',boots=index)]
    assert index==122 and total==41 and rejected==29
    print('verified',index,'boots;',len(CASES),'whole vs split shifts;',total,'reports;',notices,
          'proposals;',hidden,'boundaries with hidden work')
    print(rejected,'cold refusals + 2 live changes; 4 cut points; 6 failed workers; 4 budget stops')
    print('limits: manual review 2 -> 3; restoring both old disks repeated a previously finished grant')


if __name__=='__main__':
    if len(sys.argv)!=2: sys.exit('usage: audit82.py LOG.jsonl')
    audit(Path(sys.argv[1]))
    cuts()
