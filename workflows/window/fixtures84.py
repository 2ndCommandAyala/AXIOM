"""Synthetic fixtures shared by the recovery drill and offline replay."""
import json
from hashlib import sha256
from pathlib import Path
from record83 import files,digest


def reference_cuts():
    raw=Path('evidence/rehearsal/accept83.jsonl').read_bytes()
    assert sha256(raw).hexdigest()=='52c3cce23a1b4fbfd10c88f14039f6463aca19d45cbd808a25f20a945a9e8319'
    prior={r['case']:r for r in map(json.loads,raw.splitlines()[1:-1])}
    for k in range(1,5):
        cut=prior[f'cut-{k}']
        tag=cut['tag']
        actual,state=files(tag,'gap','v',progress=k)
        assert digest(actual)==cut['after']
        sealed=files(tag,'gap','v',progress=4)[0]
        intent=files(tag,'gap','v',progress=2)[0]
        empty=files(tag,'gap','v',progress=0)[0]
        versions=(empty,intent,sealed)
        restored=sealed[:2]+(versions[(k+1)//2][2],versions[k//2][3])
        assert actual==restored
        yield tag,k,actual,restored,state,sealed


def substitutions(tag):
    # All replacements happen after R and before Y. Include transitions
    # to a different *valid* frontier. Do not silently adopt a new decision.
    old=files(tag,'gap','v',1)[0]
    versions=[files(tag,'gap','v',progress=i)[0] for i in range(5)]
    for n in range(1,4):
        b=versions[n]
        for i in (0,1):
            yield f'work-{n}-{i}',n,b,b[:i]+(old[i],)+b[i+1:]
        for m in (n-1,n+1):
            yield f'frontier-{n}-{m}',n,b,versions[m]
