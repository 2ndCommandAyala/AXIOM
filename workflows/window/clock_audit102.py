"""All scheduled runs count. No utility inference from launch count alone."""
import json,re,sys
from pathlib import Path
from statistics import median
from operating_audit102 import compiler,emit,tree,src,tables,sha,PIN
assert __debug__
ORDER='l18 h81 l81 h18 h81 l18 h18 l81'
BASE='29ff04c98ceef2c82b142c52b20ce51e27227e3fb1f45f84833122ea854e4962'
def score(file):
    records=list(map(json.loads,Path(file).read_bytes().splitlines()))
    assert len(records)==18 and records[0]==dict(kind='begin',single=BASE,grouped=PIN,order=ORDER)
    assert records[-1]==dict(kind='end')
    samples={(s,w):[] for s in 'lh' for w in (1,8)}
    seen=set()
    failures=[]
    for i,(entry,x) in enumerate(zip([p[0]+w for p in ORDER.split() for w in p[1:]],records[1:-1],strict=True)):
        k,w=entry[0],int(entry[1])
        t=x['tag']
        assert re.fullmatch('[0-9A-F]{8}',t) and t not in seen
        seen.add(t)
        assert x['kind']=='attempt' and (x['index'],x['source'],x['width'])==(i,k,w)
        limit=5+1024//w
        assert x['writes']==[0]*5 and 1<=x['arms']<=limit and x['build_us']>0 and x['evaluate_us']>=0
        if x['evaluate_us']:
            assert x['program']==sha(emit(tree(src[k]))) and x['compiler']==sha(compiler)
            assert 5<=x['build_ticks']<=5*59659
        else:assert not x['compiler'] and not x['program'] and x['build_ticks']==0
        if w==1:assert x['receipt']==[0]*8
        if not x['completed']:
            assert x['completed'] is False and x['status'].startswith(('Lisp time expired.','Lisp result refused.'))
            assert not x['table'] and not x['ticks'] and not x['peak']
            if w==8:
                c,n,a,spent,high,vec,last,late=x['receipt']
                assert (a,n,vec,last,late)==(x['arms'],x['arms']-1,x['vec'],x['last'],x['late'])
                assert c==(7 if vec==40 else 8 if late else 9 if not 0<last<=59659 else 6)
            failures.append((i,k,w,x['arms'],x['vec'],x['late'],x['last']))
            continue
        assert x['completed'] is True and x['arms']==limit and x['vec']==32 and not x['late']
        assert x['table']==sha(tables[k]) and x['status']=='Table ready. R checks it. No authority.'
        assert 0<x['last']<=x['peak']<=59659 and x['evaluate_us']>0
        assert x['ticks']>=x['peak'] and 1<=x['ticks']-x['build_ticks']<=(limit-5)*x['peak']
        if w==8:
            assert x['receipt']==[2,132,133,x['ticks'],x['peak'],32,x['last'],0]
        samples[k,w].append(x['build_us']+x['evaluate_us'])
    assert len(seen)==16
    passing=not failures
    for k in 'lh':
        pair=[samples[k,w] for w in (1,8)]
        a,b=[median(times) if times else None for times in pair]
        print(k,'completed',*(len(s) for s in pair),'of 4 each; median completed us',a,b)
        passing=passing and b<a
    print('unexpected',failures)
    print('Timing criterion only:', 'PASS' if passing else 'NOT MET')
    return passing
if __name__=='__main__':score(sys.argv[1])
