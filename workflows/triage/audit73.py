"""Reconstruct accepted records and score the unchanged challenge inputs."""
from collections import Counter
from hashlib import sha256
from pathlib import Path
from statistics import median
import json,sys

assert __debug__
def audit(path):
    rows=iter(json.loads(x) for x in path.read_text().splitlines())
    setup=next(rows)
    assert setup['kind']=='setup' and setup['guest']=='2713f1b591e4375af80aa70011559486aa8c7f8b21fe73decb587392e0a46e0e'
    print('input seed',setup['seed'])
    baseline=Path(__file__).resolve().parents[2]/'evidence/rehearsal/seed72.jsonl'
    assert sha256(baseline.read_bytes()).hexdigest()=='4aebfc42588e9b5301a690474589660377a0c31acc9c9a6f053f9f5dcbd43a84'
    before=[json.loads(x) for x in baseline.read_text().splitlines()]
    frozen={(r['case'],r['i']):r for r in before if r['kind']=='sample'}
    fixed=setup['seed']==before[0]['seed']
    challenge={r['case']:r['event'] for r in before if r['kind']=='challenge'}
    a=['a',1,1]
    checks={'current':[a],'superseded':[a,['a',2,2]],'restart':[a],'capacity':[a]*24}
    alphabet=['quiet','replay','hold','open','escalate','recover','update']
    levels=['verified','failed','critical','unknown']
    actions=Counter()
    guest_ns,host_ns=[],[]
    for case in [*range(12),*checks]:
        ordinary=type(case)==int
        n=20 if ordinary else len(checks[case])+1
        states={}
        accepted={}
        notices=[]
        prefix=b''
        drives=[(b'AXIOM73-'+u+b'-0000001 DISPOSABLE QEMU ONLY 73').ljust(512,b'\0')
                for u in (b'BASE',b'KEEP')]
        for i in range(1,n+1):
            if i==1 or ordinary and i==11 or case=='restart' and i==2:
                r=next(rows)
                assert (r['kind'],r['case'],r['start'],r['checked'])==('ready',case,i-1,ordinary and i==1)
                assert r['prior']==dict(jobs=states,proposals=notices,paused=False)
            r=next(rows)
            assert (r['kind'],r['case'],r['i'])==('sample',case,i)
            if ordinary and fixed:
                old=frozen[case,i]
                for key in ['event','host','guest','state','guest_state','proposed','oracle']:
                    assert old[key]==r[key]
            if not ordinary:
                assert r['event']==(checks[case]+[challenge[case]])[i-1]
            job,k,s=r['event']
            name=job.upper()
            high,prev=states.get(name,[-1,'unknown'])
            if (job,k) in accepted and accepted[job,k]!=s:
                action='refuse'
            elif k<=high:
                action='replay'
            else:
                if s==3:
                    action='hold'
                    states[name]=[k,prev]
                else:
                    action=(('quiet','open','open'),('recover','quiet','escalate'),
                            ('recover','update','quiet'),('quiet','open','open'))[levels.index(prev)][s]
                    states[name]=[k,levels[s]]
                accepted[job,k]=s
                prefix+=bytes([1+(job=='b'),k+1,s+1,1+alphabet.index(action)+8*levels.index(states[name][1])])
                for j,tag in enumerate([b'AX73EVNT',b'AX73KEEP']):
                    sector=(tag+bytes([len(accepted)])+prefix).ljust(511,b'\0')+b'\x73'
                    drives[j]+=sector+bytes(255-x for x in sector)
            assert action==r['guest']==r['host']==r['oracle']
            assert r['writes']==(0 if action in ('refuse','replay') else 4)
            assert states==r['state']
            guest=[]
            for key in ['A','B']:
                seq,level=states.get(key,[-1,'unknown'])
                guest.extend([seq+1,levels.index(level)])
            assert guest==r['guest_state']
            proposal=[[name,k,action]] if action in alphabet[3:] else []
            assert r['proposed']==proposal
            notices.extend(proposal)
            if ordinary:
                actions[action]+=1
                guest_ns.append(r['guest_ns'])
                host_ns.append(r['host_ns'])
        if not ordinary:
            assert action==('open' if case=='capacity' else 'refuse')
            print('challenge',case,action,'writes',r['writes'])
        end=next(rows)
        assert (end['kind'],end['case'],end['proposals'])==('final',case,notices)
        assert end['disks']==[sha256(vol.ljust(1048576,b'\0')).hexdigest() for vol in drives]
    assert next(rows)==dict(kind='end',boots=29) and not list(rows)
    print('ordinary',sum(actions.values()),dict(actions),'notices',sum(actions[k] for k in alphabet[3:]))
    print('median observation ms: host',median(host_ns)/1e6,'guest',median(guest_ns)/1e6)
    print('fixed inputs' if fixed else 'additional draw','32 disks matched')
    print('receipt',sha256(path.read_bytes()).hexdigest())

if __name__=='__main__':
    audit(Path(sys.argv[1]))
