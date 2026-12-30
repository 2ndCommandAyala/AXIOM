"""Recompute the full status-last run from saved return records."""
from pathlib import Path
import sys,json
from itertools import product
from statistics import median
sys.path.insert(0,str(Path(__file__).resolve().parent))
from audit78 import check,ROWS
assert __debug__
PIN='d09961ce76522ac80742a3e42d2a58d86b34850325aff046fc908661e7add5cd'


def audit(path):
    stream=iter(map(json.loads,path.read_text().splitlines()))
    assert next(stream)==dict(kind='start',image=PIN)
    held=next(stream)
    assert held['phase']=='stop-control' and held['reason']==1
    check(held,1,0,True)
    lost=next(stream)
    assert lost['phase']=='lost-model' and lost['models']==3
    check(lost,3,0,True)
    assert next(stream)==dict(kind='controls',boots=6,invalid=7,stops=5)
    phases=['original','approved','rejected','restored']
    times={p:[] for p in phases}
    ticks={p:[] for p in phases}
    sets=[]
    for draw in stream:
        assert draw['kind']=='inputs'
        data=draw['values']
        assert len(data)==24 and all(len(x)==4 and x.isdigit() and x[:2]!=x[2:] for x in data)
        assert data not in sets
        sets.append(data)
        arm=jobs=models=0
        totals=[]
        for phase in phases:
            if phase!='restored':
                arm+=1
                models+=1
            misses=changes=blocks=0
            for i,(cost,u,v) in enumerate(product(ROWS,range(2),range(2))):
                r=next(stream)
                assert r['phase']==phase and r['digits']==cost+str(u)+str(v)+data[i]
                assert r['models']==models
                a,b,x,y=map(int,cost)
                swap=phase in ('approved','rejected') and cost in ROWS[:2]
                arm,jobs=check(r,arm,jobs,swap)
                for end,base,due in zip(r['finish'],[a+u,a+b+u+v],[x,y]):
                    assert max(0,end-due)<=max(0,base-due)
                    misses+=end>due
                changes+=swap
                blocks+=len(r['records'])
                times[phase].append(r['wall_ns'])
                ticks[phase].extend(q[-1] for q in r['records'])
            totals.append((misses,changes,blocks))
        assert totals==[(15,0,104),(11,8,104),(11,8,104),(15,0,104)]
        assert arm==419 and jobs==128
        for i,(why,name) in enumerate(product(range(1,5),('first','second'))):
            arm+=1
            models+=1
            r=next(stream)
            code=str(why+1)
            assert r['digits']=='1141'+('0'+code if name=='first' else code+'0')+data[i+16]
            assert r['phase']==name and r['reason']==why and r['models']==models
            arm,jobs=check(r,arm,jobs,True)
        assert (arm,jobs,models)==(441,132,11)
        assert next(stream)==dict(kind='passed',boots=1)
        print('set',len(sets),'replay',draw['replay'],'misses, changes, blocks',totals)
    assert sets
    for name in phases:
        print(name,'host median/max ms',round(median(times[name])/1e6,3),round(max(times[name])/1e6,3),
              'PIT median/max ticks',median(ticks[name]),max(ticks[name]))
    print('boots',len(sets)+6,'ordinary verified blocks',416*len(sets),'withdrawals',8*len(sets))


if __name__=='__main__':
    audit(Path(sys.argv[1]))
