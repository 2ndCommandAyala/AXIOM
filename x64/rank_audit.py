"""Independent replay from episode indices and rational arithmetic, not rank.py."""
from collections import Counter
from fractions import Fraction
from hashlib import sha256
import json
from pathlib import Path
from random import Random

if not __debug__:
    raise RuntimeError('assertions required')

root = Path('workflows/triage')
result = json.loads(Path('build/rank-result.json').read_bytes())
assert result['image']==sha256(Path('build/rank.img').read_bytes()).hexdigest()
seeds = list(map(int,(root/'rank.order').read_text().split()))
assert len(seeds)==2 and len({33001,*seeds})==3
weights = json.loads((root/'rank_weights.json').read_text())
assert weights['scale']==16 and len(weights['weights'])==21
p = [Fraction(n,16) for n in weights['weights']]


def classify(x):
    y = p[-1]
    for k in range(4):
        h = sum(p[4*k+j]*a for j,a in enumerate(x+[1]))
        if h>0:
            y += h*p[k+16]
    return next(i for i in range(6) if i==5 or y<i-2)


def verify(fixed, seed, report):
    name = 'fixed' if fixed else 'independent'
    assert report['seed']==seed and report['population']==name
    data = Path('build/rank-'+name+'.jsonl').read_bytes()
    assert sha256(data).hexdigest()==report['sha256']
    cases = data.splitlines()
    assert len(cases)==256
    r = Random(seed)
    totals, events, changed = Counter(), 0, 0
    for group in range(64):
        # Rubric opening order: 0=FG, 1=SG, 2=FS?SSG, 3=SFSG.
        # Parity identifies the opening symptom; bit 1 indicates escalation.
        streams = [r.sample(range(4),4) if fixed else [int(4*r.random()) for _ in range(4)]
                   for _ in range(8)]
        for t in range(4):
            record = json.loads(cases[group*4+t])
            jobs = r.sample(range(8),8)
            xs, labels = [], []
            for j in jobs:
                current = streams[j][t]
                kind = current%2
                prefix = streams[j][:t]
                xs.append([kind,prefix.count(kind),prefix.count(kind+2)])
                labels.append(current//2)
            assert xs==record['features'] and labels==record['labels']
            grades = [classify(x) for x in xs]
            assert record['grades']==''.join(map(str,grades))
            events += sum(labels)
            orders = record['orders']
            assert set(orders)=={'arrival','silent','depletion','model'}
            changed += orders['depletion'][:2]!=orders['model'][:2]
            for key,values in [('arrival',[0]*8),('silent',[x[0] for x in xs]),
                               ('depletion',[x[1]-x[2] for x in xs]),('model',grades)]:
                order = orders[key]
                assert sorted(order)==list(range(8))
                # Count strictly better ranks and earlier tied arrivals.
                for i,v in enumerate(values):
                    ahead = sum(other>v for other in values)+values[:i].count(v)
                    assert order[ahead]==i
                    totals[key] += labels[i]*(ahead<2)
    assert events==report['escalations'] and report['positions']==512
    assert dict(totals)==report['hits']
    margin = min(totals['model']-totals[k] for k in totals if k!='model')
    assert margin==report['margin']
    print(name,events,'escalations',dict(totals),'margin',margin,'changed pairs',changed)
    return margin


margins = [verify(i==0,s,res) for i,(s,res) in enumerate(zip(seeds,result['results'],strict=True))]
assert result['decision']==('evaluate further' if min(margins)>=26 else 'retain arrival order')
print('512 slates, 4096 grades, all four orders verified;',result['decision'])
