"""Recount a synthetic rehearsal receipt. Deliberately imports no AXIOM code."""
from collections import Counter,defaultdict
from hashlib import sha256
from pathlib import Path
from statistics import median
import json,sys

assert __debug__
def audit(path):
    rows=iter(json.loads(x) for x in path.read_text().splitlines())
    setup=next(rows)
    assert setup['kind']=='setup' and setup['guest']=='fa26ff1e5f15055cc854bd86153aebacb500ee987a773c9818ee4a359c235144'
    print('input seed',setup['seed'])
    action=Counter()
    times=defaultdict(list)
    codes=['quiet','replay','hold','open','escalate','recover','update']
    status=['verified','failed','critical','unknown']
    total=0
    for case in range(12):
        states={}
        labels={}
        notices=[]
        prefix=b''
        volumes=[(b'AXIOM72-'+unit+b'-0000001 DISPOSABLE QEMU ONLY 72').ljust(512,b'\0')
                 for unit in [b'BASE',b'KEEP']]
        for i in range(1,21):
            if i in (1,11):
                r=next(rows)
                assert (r['kind'],r['case'],r['start'],r['checked'])==('ready',case,i-1,i==1)
                assert r['prior']==dict(jobs=states,proposals=notices,paused=False)
                for key in ['host_ns','guest_ns']:
                    times[('initial' if i==1 else 'restore',key)].append(r[key])
            r=next(rows)
            assert (r['kind'],r['case'],r['i'])==('sample',case,i)
            j,k,s=r['event']
            assert j in ('a','b') and 0<=k<=9 and 0<=s<=3
            assert labels.setdefault((j,k),s)==s
            job=j.upper()
            watermark,level=states.get(job,[-1,'unknown'])
            if k<=watermark:
                expected='replay'
            elif s==3:
                expected='hold'
                states[job]=[k,level]
            else:
                # Rows are prior levels (incl. unknown), columns are new outcomes.
                expected=[['quiet','open','open'],['recover','quiet','escalate'],
                          ['recover','update','quiet'],['quiet','open','open']][status.index(level)][s]
                states[job]=[k,status[s]]
            expected_notice=[[job,k,expected]] if expected in codes[3:] else []
            notices.extend(expected_notice)
            assert r['host']==r['guest']==r['oracle']==expected
            assert r['proposed']==expected_notice and r['state']==states
            native=[]
            for name in 'AB':
                seq,level=states.get(name,[-1,'unknown'])
                native.extend([seq+1,status.index(level)])
            assert r['guest_state']==native
            action[expected]+=1
            for key in ['host_ns','guest_ns']:
                times['observation',key].append(r[key])
            prefix+=bytes([1+(job=='B'),1+k,1+s,1+8*status.index(states[job][1])+codes.index(expected)])
            for n,tag in enumerate([b'AX72EVNT',b'AX72KEEP']):
                payload=(tag+bytes([i])+prefix).ljust(511,b'\0')+b'\x72'
                volumes[n]+=payload+bytes(255-c for c in payload)
        r=next(rows)
        assert (r['kind'],r['case'],r['proposals'])==('final',case,notices)
        assert r['disks']==[sha256(v.ljust(1048576,b'\0')).hexdigest() for v in volumes]
        total+=len(notices)
    print('decisions',dict(action),'notices',total,'restores',12,'volume matches',24)
    for key,vals in times.items():
        print(*key,len(vals),'median_ms',round(median(vals)/1e6,4),'max_ms',round(max(vals)/1e6,4))
    errors=0
    for case in ('current','superseded','restart','capacity'):
        r=next(rows)
        assert r['kind']=='challenge' and r['case']==case
        if case=='capacity':
            assert r['host']=='open' and r['host_notices']==[['B',1,'open']]
        else:
            assert r['host']=='refuse' and not r['host_notices']
        mismatch=(r['host']!=r['guest'] or
                  (case!='capacity' and (r['guest']!='refuse' or r['guest_writes']!=0)))
        assert r['mismatch']==mismatch
        errors+=int(mismatch)
        print(case,r['host'],r['guest'],r['guest_writes'],'mismatch' if mismatch else 'match')
    assert next(rows)==dict(boots=29,kind='end') and not list(rows)
    print('challenge mismatches',errors,'parity','NO' if errors else 'YES')
    print('receipt sha256',sha256(path.read_bytes()).hexdigest())


if __name__=='__main__':
    audit(Path(sys.argv[1]))
