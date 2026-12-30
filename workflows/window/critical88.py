"""Counterfactual on published evidence only, not a new guest result."""
import json
from pathlib import Path
from hashlib import sha256
from collections import Counter

assert __debug__


def preflight(path):
    blob=path.read_bytes()
    assert sha256(blob).hexdigest()=='705f32b87057b905bc5f6fbd0b85e2316c0409802d0cac78f562ec794d1339ac'
    start,*rows,end=map(json.loads,blob.splitlines())
    assert end==dict(kind='passed',sessions=69,visits=207)
    records={r['case'][:-9]:bytes.fromhex(r['state']) for r in rows
             if r.get('case','').endswith('/dispatch')}
    for prefix in ('all','requested'):
        c=Counter()
        for key,row,raw in start['inputs']['shifts']:
            if not key.startswith(prefix):continue
            ab,w=(records[key+'/'+s] for s in ('ab','w'))
            events=raw.split()
            def times(state):
                return [state[37+i*8] for i in range(len(events))]
            orig,learned=times(ab),times(w)
            delay=[i for i,e in enumerate(events) if e[-1]=='C' and learned[i]>orig[i]]
            use=ab if delay else w
            if delay:
                print(key,'critical signal positions (one-based)',[i+1 for i in delay])
                c['additional_vetoes']+=1
            c['retained_changes']+=int(use[7]!=ab[7])
            c['prior_vetoes']+=int(w[24]!=0)
            for name,state in (('ab',ab),('w',w),('protected',use)):
                for i,(e,t) in enumerate(zip(events,times(state))):
                    due=int(row[2+'AB'.index(e[0])])
                    if state[35+i*8] in (4,5,6,7):
                        c[name+'_notice_loss']+=max(0,t-due)
                        c[name+'_late_notices']+=int(t>due)
                        c[name+'_notices_later']+=int(t>orig[i])
                    if e[-1]=='C':
                        c[name+'_critical_later']+=int(t>orig[i])
        assert c['protected_critical_later']==0
        print(prefix,dict(sorted(c.items())))


if __name__=='__main__':
    preflight(Path('evidence/rehearsal/unseen87.jsonl'))
