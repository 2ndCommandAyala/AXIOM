"""Host-only check for ambiguity in the Seed 83 review cut records."""
import json,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from record83 import files,digest

assert __debug__


def compare(path):
    data=[json.loads(line) for line in path.read_text().splitlines()]
    assert data[-1]==dict(kind='passed',boots=214)
    boots={r['case']:r for r in data[1:-1]}
    assert len(boots)==214
    ambiguous=[]
    for k in range(1,5):
        cut=boots['cut-'+str(k)]
        label=cut['tag']
        complete=files(label,'gap','v',progress=4)[0]
        old=files(label,'gap','v',progress=2)[0]
        initial=files(label,'gap','v',progress=0)[0]
        assert cut['before']==digest(initial)
        # Allow either review disk to be restored from blank, intent, or final.
        copies=[initial,old,complete]
        states=[]
        for left in range(3):
            for right in range(3):
                candidate=complete[:2]+(copies[left][2],copies[right][3])
                if digest(candidate)==cut['after']: states.append((left,right))
        assert states==[((k+1)//2,k//2)]
        if k<4:
            ambiguous.append(k)
            print('interruption',k,'also matches a completed set after restoring',
                  sum(x!=2 for x in states[0]),'review disk(s)')
        else:
            assert cut['after']==digest(complete)
    assert ambiguous==[1,2,3]
    print('all 3 partial prefixes ambiguous; number 3 needs only one older copy')


if __name__=='__main__':
    if len(sys.argv)!=2: sys.exit('usage: preflight84.py SEED83_LOG')
    compare(Path(sys.argv[1]))
