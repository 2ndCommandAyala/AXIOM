"""One uniform sample per stratum. No timing, veto, notice or score in selection."""
from itertools import product
from pathlib import Path
from hashlib import sha256
from random import Random
import json,secrets,sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from learn77 import infer,features
from record82 import CASES
assert __debug__

HERE=Path(__file__).resolve().parent
MODEL=(HERE/'tree79.json').read_bytes()
assert sha256(MODEL).hexdigest()=='9c90d0299f6897b734faf0381971032d3aff6ee68e6753d470820ba9a942c159'
W=json.loads(MODEL)
STRATA=('all','requested')
# Fixed, previously used controls; not sampled and not scored.
CONTROLS=[('gain','1141','B00C A09F'),('veto','1141','A09F B00C B01V'),
          ('restore','1141','B00C A09F')]


def populations():
    full=[]
    asked=[]
    for row in product(range(1,5),range(1,5),range(1,9),range(1,9)):
        a,b=row[:2]
        request=infer(W,features(*row))
        header=''.join(map(str,row))
        for i,j in product((a,a+1),(b,b+1)):
            for jobs in product('AB',repeat=i+j):
                if jobs.count('A')!=i:continue
                item=(header,''.join(jobs))
                full.append(item)
                if request:asked.append(item)
    assert len(full)==len(set(full))==127360 and len(asked)==8602
    return full,asked


def prior():
    known={raw for _,raw,_ in CASES.values()}
    for file in ('review80','replay80','review81','recover82','accept83','mend84','roles85','return86'):
        p=HERE.parents[1]/'evidence/rehearsal'/(file+'.jsonl')
        for row in map(json.loads,p.read_text().splitlines()):
            if isinstance(row.get('events'),list):
                known.add(' '.join(row['events']))
            if isinstance(row.get('state'),str) and len(row['state'])==336:
                state=bytes.fromhex(row['state'])
                if state[0]==2:
                    known.add(' '.join('AB'[state[i]]+('%02d'%state[i+1])+'VFCD'[state[i+2]]
                              for i in range(32,32+8*state[2],8)))
    return known


def history(rng,jobs,offset):
    # Assign the second report of each multi-report job cyclically:
    # repeat, conflicting observation, previously unobserved stale ID, new.
    queues={}
    for job in 'AB':
        seq=rng.randrange(21,76)
        sig=rng.randrange(4)
        values=[(seq,sig)]
        if jobs.count(job)>1:
            mode=offset%4
            offset+=1
            values.append(((seq,sig),(seq,(sig+rng.randrange(1,4))%4),
                           (seq-1,rng.randrange(4)),(seq+1,rng.randrange(4)))[mode])
        while len(values)<jobs.count(job):
            seq=max(k for k,_ in values)+rng.randrange(1,4)
            values.append((seq,rng.randrange(4)))
        queues[job]=iter(values)
    events=[]
    for job in jobs:
        run,sig=next(queues[job])
        events.append(job+('%02d'%run)+'VFCD'[sig])
    return ' '.join(events),offset


def generate(seed):
    assert type(seed)==int and 0<=seed<2**63
    rng=Random(seed)
    picks=[rng.sample(pool,16) for pool in populations()]
    known=prior()
    shifts=[]
    for group,items in zip(STRATA,picks):
        offset=0
        for i,(row,jobs) in enumerate(items):
            raw,next_offset=history(rng,jobs,offset)
            while raw in known:
                raw,next_offset=history(rng,jobs,offset)
            known.add(raw)
            offset=next_offset
            shifts.append([group+'%02d'%i,row,raw])
    return dict(seed=seed,shifts=shifts)


def load(path):
    data=json.loads(Path(path).read_text())
    assert data==generate(data['seed'])
    return data


if __name__=='__main__':
    if len(sys.argv)!=2:sys.exit('usage: draw87.py NEW_FILE')
    with Path(sys.argv[1]).open('x') as f:
        json.dump(generate(secrets.randbits(63)),f,sort_keys=True,indent=2)
        f.write('\n')
