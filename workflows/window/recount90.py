"""No trainer, test driver or scorer imports. Replay measured resource use."""
from pathlib import Path
from random import Random
from collections import Counter
from hashlib import sha256
from itertools import product
import json,sys

assert __debug__


def regenerate(seed,n,weight,switch):
    rng=Random(seed)

    def below(k):
        while True:
            value=rng.getrandbits(k.bit_length())
            if value<k:return value

    result=[]
    for _ in range(n):
        change=below(2)
        seq=[below(2)]
        for i in range(5):
            if below(100)<switch:change=1-change
            same_bias=below(100)<weight
            seq.append(seq[-1]^(change if same_bias else 1-change))
        result.append(int(''.join(map(str,seq)),2))
    return bytes(result)


def audit(path):
    counts=Counter(regenerate(90001,4096,85,10))
    fit=[int(counts[2*i+1]>counts[2*i]) if counts[2*i+1]!=counts[2*i] else i%2 for i in range(32)]
    h,*records,end=map(json.loads,Path(path).read_text().splitlines())
    assert bytes(fit).hex()==h['fit'] and not h['smoke']
    assert end==dict(kind='passed',paths=320,visits=10)
    all_paths=[r for r in records if r['kind']=='path']
    assert len(all_paths)==324
    costs={}
    grants=Counter()
    for r in all_paths[4:]:
        i,p,j=r['h'],r['policy'],r['request']
        history=format(i,'05b')
        changes=sum(a!=b for a,b in zip(history,history[1:]))
        last=int(history[-1])
        pred=[None,last,1-last,1-last if changes>=3 else last,fit[i]][p]
        hit=pred==j
        expected='A 05 03 02 0B' if not j else 'B 03 01 01 0A'
        suffix='hit' if hit else 'miss' if pred is not None else 'demand'
        assert r['answer'].endswith(expected+' '+suffix)
        frames=r['after']
        roles=[f[0] for f in frames]
        assert roles==([3,4] if hit else [3,4,5] if p else [5])
        assert r['before']==frames[:(2 if p else 0)]
        if p:assert frames[0][2]==i and frames[0][5]==pred
        for role,arm,arg,vector,ip,answer,late,ticks in frames:
            assert arm==sum(grants.values())+1 and vector==32 and not late and 0<ticks<=59659
            grants[role]+=1
            if role!=3:
                job=pred if role==4 else j
                assert (arg,answer)==((5,0x0b020305),(3,0x0a010103))[job]
        assert (p,2*i+j) not in costs
        costs[p,2*i+j]=tuple(roles)
    assert set(costs)==set(product(range(5),range(64)))
    assert grants=={3:256,4:256,5:192}
    print('verified 320 measurements:',dict(grants))
    return costs


def replay(costs,draw,results):
    seeds=json.loads(Path(draw).read_text())
    summary=json.loads(Path(results).read_text())
    assert len(set(seeds.values()))==3 and not {90001,90002}.intersection(seeds.values())
    qualifies=True
    for key,a,b in [('persistent',85,10),('drift',75,30),('independent',50,10)]:
        raw=regenerate(seeds[key],2048,a,b)
        m=summary['populations'][key]
        assert m['sample_sha256']==sha256(raw).hexdigest()
        hits=[]
        for p,k in enumerate(('demand','repeat','opposite','transition','learned')):
            n=Counter(raw)
            h=sum(count for x,count in n.items() if costs[p,x]==(3,4))
            total=sum(count*len(costs[p,x]) for x,count in n.items())
            assert m['policies'][k]==dict(hits=h,total=total,demand=len(raw)-h,
                advice=len(raw) if p else 0,preview=len(raw) if p else 0,wrong=0,refused=0)
            hits.append(h)
        assert m['delta_vs_repeat']==hits[-1]-hits[1]
        delta=hits[-1]-max(hits[1:4])
        assert delta==m['delta_vs_best']
        qualifies &= hits[-1]+103>=hits[1] if key=='independent' else delta>=103
        print(key,hits,'learned minus best',delta)
    assert summary['qualifies_for_more_testing'] is qualifies
    print('qualifies:',qualifies)


if __name__=='__main__':
    if len(sys.argv) not in (2,4):sys.exit('usage: recount90.py LOG [DRAW RESULTS]')
    observations=audit(sys.argv[1])
    if len(sys.argv)==4:replay(observations,*sys.argv[2:])
