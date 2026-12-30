"""Standalone shadow experiment. Do not import adapters or send notifications."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import random
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE / 'backup_trial'))
from trial import EPISODES

TRAIN = 33001
OPENINGS = tuple((pattern, labels) for pattern, labels in EPISODES if labels[0]=='open')
assert tuple(p for p,_ in OPENINGS) == ('FG','SG','FS?SSG','SFSG')
WEIGHTS = HERE / 'rank_weights.json'
DOMAIN = [(s,q,e) for s in range(2) for q in range(4) for e in range(4-q)]


def slates(seed, groups, replace):
    rng = random.Random(seed)
    for _ in range(groups):
        history = [[[0,0],[0,0]] for _ in range(8)]
        streams = [(rng.choices(OPENINGS,k=4) if replace else rng.sample(OPENINGS,4))
                   for job in range(8)]
        for r in range(4):
            arrival = rng.sample(range(8),8)
            # Take the feature snapshot before resolving the round.
            inputs = []
            for job in arrival:
                silent = int(streams[job][r][0][0]=='S')
                inputs.append((silent,*history[job][silent]))
            future = []
            for job, (silent,_,_) in zip(arrival,inputs,strict=True):
                target = int('escalate' in streams[job][r][1])
                future.append(target)
                history[job][silent][target] += 1
            yield inputs, future


def fit():
    import numpy as np
    # Full-batch gradients. Aggregate repeated inputs before training.
    pairs = [(x,y) for rows,labels in slates(TRAIN,128,False)
             for x,y in zip(rows,labels,strict=True)]
    assert len(pairs)==4096 and sum(y for x,y in pairs)==2048
    counts = Counter(pairs)
    X = np.array(DOMAIN, dtype=np.float64)
    total = np.array([counts[x,1]+counts[x,0] for x in DOMAIN])
    positive = np.array([counts[x,1] for x in DOMAIN])
    rng = np.random.default_rng(33002)
    w = rng.normal(0,0.4,(3,4))
    b = np.full(4,0.2)
    v = rng.normal(0,0.4,4)
    c = 0.
    for _ in range(600):
        hidden = np.maximum(0,X@w+b)
        pred = 1/(1+np.exp(-(hidden@v+c)))
        dz = (total*pred-positive)/len(pairs)
        dh = dz[:,None]*v*(hidden>0)
        w -= 0.1*X.T@dh
        b -= 0.1*dh.sum(axis=0)
        v -= 0.1*hidden.T@dz
        c -= 0.1*dz.sum()
    quant = np.rint(16*np.concatenate((np.column_stack((w.T,b)).ravel(),v,[c])))
    assert np.all(np.abs(quant)<=127)
    return json.dumps(dict(training=TRAIN,examples=len(pairs),
                           sha256=sha256(json.dumps(pairs).encode()).hexdigest(),
                           scale=16,weights=quant.astype(int).tolist()),sort_keys=True)+'\n'


def weights():
    data = json.loads(WEIGHTS.read_text())
    params = data['weights']
    assert data['scale']==16 and len(params)==21
    assert all(type(n) is int and abs(n)<=127 for n in params)
    return params


def grade(x, params):
    # Separate scalar reference, with the bias in the same units as the logit.
    assert x in DOMAIN
    a = (*x,1)
    h = [max(0,sum(f*w for f,w in zip(a,params[i:i+4],strict=True)))
         for i in range(0,16,4)]
    value = sum(v*p for v,p in zip(h+[16],params[16:],strict=True))
    return sum(value>=threshold for threshold in (-512,-256,0,256,512))


def advise(rows, output, params):
    """Keep arrival order unless a complete, verified slate is available."""
    fifo = list(range(8))
    if len(rows)!=8 or any(x not in DOMAIN for x in rows):
        return fifo, False
    if not isinstance(output,bytes) or len(output)!=8:
        return fifo, False
    if output != bytes(48+grade(x,params) for x in rows):
        return fifo, False
    order = sorted(fifo,key=lambda i:-output[i])
    return (order,True) if sorted(order)==fifo else (fifo,False)


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('assertions required')
    if sys.argv[1:]==['--train']:
        print(fit(),end='')
    elif sys.argv[1:]==['--header']:
        for i,w in enumerate(weights()):
            print(f'#define P{i} ({w})')
    else:
        raise SystemExit('expected --train or --header')
