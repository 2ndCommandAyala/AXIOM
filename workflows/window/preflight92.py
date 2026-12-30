"""Host prediction only, based on the actual Seed 91 states. No permissions."""
from pathlib import Path
from itertools import product
from collections import Counter
from hashlib import sha256
import json

assert __debug__


def run():
    trace=Path('evidence/rehearsal/restore91.jsonl').read_bytes()
    assert sha256(trace).hexdigest()=='890854faee2aba6bc0c251cfa85925d8972080fb5944fd03afc8ce4423de5807'
    rows=list(map(json.loads,trace.splitlines()))
    proof={r['label']:r['disks'] for r in rows if r['kind']=='package'}
    codes=next(r['dispositions'] for r in rows if r['kind']=='host')
    def at(slot):
        names=['work'+str(i) for i in range(9)] if slot<2 else ['work8','seal2','seal4']
        return [proof[k][slot] for k in names]
    matrices={k:Counter() for k in ('missing','unused','matching','other')}
    for n,disks in enumerate(product(at(0),at(2),at(1),at(3))):
        status=codes[3*n:3*n+3]
        for witness,counts in matrices.items():
            if status=='000':v='invalid'
            elif witness in ('missing','other'):v='stop'
            elif witness=='unused':
                v={'177':'empty','277':'locked','357':'review'}.get(status,'stop')
            else:
                v={'666':'sealed','775':'repair'}.get(status,'stop')
            counts[v]+=1
    for w,counts in matrices.items():
        print(w,dict(counts))
        assert sum(counts.values())==729
    assert matrices['matching']==Counter(invalid=716,stop=9,repair=3,sealed=1)
    assert matrices['unused']==Counter(invalid=716,empty=1,locked=7,review=1,stop=4)
    assert matrices['missing']==matrices['other']==Counter(invalid=716,stop=13)
    assert proof['work8']==proof['seal4'][:2]+proof['work0'][2:]


if __name__=='__main__':run()
