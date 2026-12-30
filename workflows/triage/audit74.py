"""Recount Seed 74 results without any guest, harness, SQL or host policy code."""
from collections import Counter
from hashlib import sha256
from pathlib import Path
from statistics import median
import json,sys

assert __debug__
GUEST='10d7f61b922eb72d3ff4ce89f6ad029d385f1cb3e333031f12314f2f97fd2840'
ACTIONS='quiet replay hold open escalate recover update'.split()
LEVELS='verified failed critical unknown'.split()
TRANSITIONS=(('quiet','open','open'),('recover','quiet','escalate'),
             ('recover','update','quiet'),('quiet','open','open'))


def packed(states):
    values=[]
    for j in 'AB':
        seq,level=states.get(j,[-1,'unknown'])
        values.extend([seq+1,LEVELS.index(level)])
    return values


def disk(letter,history):
    marker=b'BASE' if not letter else b'KEEP'
    tag=b'AX74EVNT' if not letter else b'AX74KEEP'
    buf=(b'AXIOM74-'+marker+b'-0000001 DISPOSABLE QEMU ONLY 74').ljust(512,b'\0')
    for n in range(1,len(history)+1):
        record=bytes(x+1 for event in history[:n] for x in event)
        body=(tag+bytes([n])+record).ljust(511,b'\0')+b'\x74'
        buf+=body+bytes(255-x for x in body)
    return sha256(buf.ljust(1048576,b'\0')).hexdigest()


def audit(path):
    rows=iter(json.loads(line) for line in path.read_text().splitlines())
    setup=next(rows)
    assert setup['kind']=='setup' and setup['guest']==GUEST
    fixed=setup['seed'] is None
    if fixed:
        base=Path(__file__).resolve().parents[2]/'evidence/rehearsal/seed73-2605436215.jsonl'
        assert sha256(base.read_bytes()).hexdigest()=='eb3ff58bcfdb87313219c09b3ae20fafe488d533833ddae8923e5fb997b01113'
        prior=[json.loads(line) for line in base.read_text().splitlines()]
        before={(r['case'],r['i']):r for r in prior if r['kind']=='sample'}
    else:
        assert 0<=setup['seed']<2**32
    actions,checks=Counter(),Counter()
    host,guest,restore=[],[],[]
    n=20 if fixed else 24
    for case in range(12):
        states,known,history,notices={},{},[],[]
        reviews=[]
        for i in range(1,n+1):
            if i in (1,n//2+1):
                b=next(rows)
                assert (b['kind'],b['case'],b['start'],b['checked'])==('ready',case,i-1,i==1)
                assert b['prior']==dict(jobs=states,proposals=notices,paused=False)
                assert b['guest_state']==packed(states)+[len(history),len(notices)]
                if i>1:
                    restore.append(b['guest_ns'])
            r=next(rows)
            assert (r['kind'],r['case'],r['i'])==('sample',case,i)
            if fixed:
                for key in ('event','host','guest','state','guest_state','proposed','writes'):
                    assert r[key]==before[case,i][key],(case,i,key)
            j,k,s=r['event']
            assert j in ('a','b') and 0<=k<=99 and 0<=s<=3
            name=j.upper()
            high,level=states.get(name,[-1,'unknown'])
            boundary=False
            if k<=high:
                signal=known.get((name,k))
                action='refuse' if signal is not None and signal!=s else 'replay'
                checks['conflict' if action=='refuse' else 'unseen' if signal is None else 'exact']+=1
            else:
                assert len(history)<24
                if k//10!=max(high,0)//10:
                    assert high%10==9 and k%10==0 and high+1==k
                    boundary=True
                    reviews.append((name,k))
                    checks['confirmed']+=1
                if s==3:
                    action='hold'
                else:
                    action=TRANSITIONS[LEVELS.index(level)][s]
                    level=LEVELS[s]
                known[name,k]=s
                states[name]=[k,level]
                history.append((int(j=='b'),k,s,8*LEVELS.index(level)+ACTIONS.index(action)))
            assert r['reviewed'] is boundary
            assert action==r['host']==r['guest'] and r['writes']==4*(k>high)
            assert r['state']==states and r['guest_state']==packed(states)
            proposed=[[name,k,action]] if action in ACTIONS[3:] else []
            assert proposed==r['proposed']
            notices+=proposed
            actions[action]+=1
            assert min(r['host_ns'],r['guest_ns'])>0
            host.append(r['host_ns'])
            guest.append(r['guest_ns'])
        assert sorted(reviews)==([] if fixed else [('A',10),('A',20),('B',10),('B',20)])
        assert next(rows)==dict(kind='final',case=case,proposals=notices,
                                disks=[disk(d,history) for d in (0,1)])
    assert next(rows)==dict(kind='end',boots=24) and not list(rows)
    assert checks==({'exact':96} if fixed else {'exact':48,'unseen':24,'conflict':48,'confirmed':48})
    print('draw',setup['seed'],'decisions',sum(actions.values()),'notices',sum(actions[x] for x in ACTIONS[3:]))
    print('actions',dict(actions),'classifications',dict(checks))
    print('median milliseconds: host, guest, guest cold restore',*[median(x)/1e6 for x in [host,guest,restore]])
    print('24 disk hashes matched; receipt',sha256(path.read_bytes()).hexdigest())


if __name__=='__main__':
    for path in sys.argv[1:]:
        audit(Path(path))
