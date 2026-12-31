"""A fixed draw rule. A scored file is created once, only after candidate freeze."""
from pathlib import Path
from itertools import permutations
from random import Random
from hashlib import sha256
import json,secrets,sys
sys.path.insert(0,str(Path('workflows/window').resolve()))
from draw87 import populations, prior
assert __debug__

def previous():
    # Compare entire ordered report strings, even across different headers.
    known=prior()|{'B00F A00V B01F','A00V B00F B01F'}
    for name in ('inputs87','inputs88'):
        inp=Path('evidence/rehearsal',name+'.json')
        for _,_,events in json.loads(inp.read_bytes())['shifts']:
            known.add(events)
    return known

def reports(rng,jobs,offset):
    # Independent of the header, decisions, measured cost and the eventual veto.
    queues={}
    for job in 'AB':
        seq=rng.randrange(80,90)
        sig=rng.randrange(4)
        items=[(seq,sig)]
        if jobs.count(job)>1:
            mode=offset%4
            offset+=1
            items.append(((seq,sig),(seq,(sig+rng.randrange(1,4))%4),
                          (seq-1,rng.randrange(4)),(seq+1,rng.randrange(4)))[mode])
        while len(items)<jobs.count(job):
            seq=max(k for k,_ in items)+rng.randrange(1,3)
            items.append((seq,rng.randrange(4)))
        queues[job]=iter(items)
    out=[]
    for job in jobs:
        seq,sig=next(queues[job])
        assert 0<=seq<100
        out.append(job+('%02d'%seq)+'VFCD'[sig])
    return ' '.join(out),offset

def make(seed):
    assert type(seed)==int and 0<=seed<2**63
    rng=Random(seed)
    strata=[rng.sample(pool,12) for pool in populations()]
    rows=[]
    known=previous()
    for cohort,choices in zip(('all','request'),strata,strict=True):
        offset=0
        orders=[''.join(p) for p in permutations('OWG')]*2
        rng.shuffle(orders)
        for k,(header,jobs) in enumerate(choices):
            raw,offset=reports(rng,jobs,offset)
            # No replacement, even if a prior full report string collides.
            assert raw not in known
            known.add(raw)
            rows.append(dict(name=cohort+'%02d'%k,header=header,events=raw,arms=orders[k]))
    # Interleave the two strata. Scores remain separate.
    return dict(seed=seed,rows=[rows[12*j+i] for i in range(12) for j in range(2)])

def read(file):
    data=json.loads(Path(file).read_bytes())
    assert data==make(data['seed'])
    return data

def check():
    from collections import Counter
    for seed in (0,1,2**63-1):
        trial=make(seed)
        assert trial==make(seed)
        rows=trial['rows']
        assert len(rows)==len({q['events'] for q in rows})==24
        for cohort in (rows[::2],rows[1::2]):
            assert Counter(q['arms'] for q in cohort)=={''.join(p):2 for p in permutations('OWG')}
            assert len({(q['header'],''.join(e[0] for e in q['events'].split())) for q in cohort})==12
            for q in cohort:
                a,b,x,y=map(int,q['header'])
                if q['name'].startswith('request'):assert x>=a+b+2>y
                tokens=q['events'].split()
                for letter,n in zip('AB',(a,b)):
                    assert sum(e[0]==letter for e in tokens) in (n,n+1)
    print('Three fixed generator checks; no scored sample')

if __name__=='__main__':
    if sys.argv[1:]==['test']:check()
    elif len(sys.argv)==3 and sys.argv[1]=='draw':
        # Record seed before generation. A failed attempt is not replaceable.
        target=Path(sys.argv[2])
        note=target.with_suffix('.seed')
        if target.exists():raise FileExistsError(target)
        with note.open('x') as f:
            seed=secrets.randbits(63)
            f.write(str(seed)+'\n')
        assert seed not in (0,1,2**63-1)
        body=make(seed)
        with target.open('x') as f:
            json.dump(body,f,indent=2,sort_keys=True)
            f.write('\n')
        assert read(target)==body
        print(sha256(target.read_bytes()).hexdigest())
    else:sys.exit('usage: draw100.py test | draw NEW.json')
