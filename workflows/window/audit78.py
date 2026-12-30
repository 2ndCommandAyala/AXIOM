"""Read only the saved trial. No guest, model, or harness imports."""
from itertools import product
from pathlib import Path
from statistics import median
import json,sys

assert __debug__
PIN='9754cf09a256cad70c3319bc69ec910fcae34dfed194007a2575e9430eb1c3ba'
ROWS=['2161','1262','4488','4487']


def total(n):
    return n*(n+1)*(2*n+1)//6


def check(row,prior,done,swap):
    text=row['digits']
    units=list(map(int,text[:2]))
    extra=list(map(int,text[4:6]))
    data=[int(text[6:8]),int(text[8:10])]
    expected=[]
    sums=[0,0]
    finish=[0,0]
    order=''
    reason=0
    for j in ([1,0] if swap else [0,1]):
        e=extra[j]
        steps=1 if e>=3 else units[j]+min(e,1)
        for k in range(steps):
            base=data[j]+k*64
            delta=total(base+63)-total(base-1)
            if e<3:
                sums[j]+=delta
            vector=6 if e==4 else 40 if e==5 else 32
            expected.append([j,k,prior+len(expected)+1,vector,delta+(e==3) if vector==32 else 0,int(e<3)])
        if e>1:
            reason=e-1
            break
        order+='AB'[j]
        finish[j]=len(expected)
    assert row['order']==order and row['sums']==sums and row['finish']==finish
    assert row['reason']==reason and row['jobs']==done+len(order)
    assert [v[:6] for v in row['records']]==expected
    assert row['wall_ns']>0
    for v in row['records']:
        if v[3]!=40:
            assert 0<v[6]<=59659
    return prior+len(expected),row['jobs']


def audit(path):
    rows=iter(json.loads(line) for line in path.read_text().splitlines())
    control=next(rows)
    assert control['phase']=='stop-control' and control['reason']==1
    check(control,1,0,True)
    lost=next(rows)
    assert lost['phase']=='lost-model' and lost['models']==3
    check(lost,3,0,True)
    assert next(rows)==dict(kind='controls',invalid=7,boots=5,stops=4)
    assert next(rows)==dict(kind='start',image=PIN)
    draw=next(rows)
    assert draw['kind']=='inputs' and len(draw['values'])==24
    values=draw['values']
    assert all(len(n)==4 and n.isdigit() and n[0:2]!=n[2:] for n in values)
    arm=jobs=models=0
    scores={}
    for name in ('original','approved','rejected','restored'):
        if name!='restored':
            arm+=1
            models+=1
        misses=changed=blocks=0
        times=[]
        pit=[]
        for i,(cost,u,v) in enumerate(product(ROWS,range(2),range(2))):
            row=next(rows)
            assert row['phase']==name and row['digits']==cost+str(u)+str(v)+values[i]
            assert row['models']==models
            a,b,x,y=map(int,cost)
            swap=name in ('approved','rejected') and cost in ROWS[:2]
            arm,jobs=check(row,arm,jobs,swap)
            old=[a+u,a+b+u+v]
            for actual,limit,due in zip(row['finish'],old,[x,y]):
                assert max(0,actual-due)<=max(0,limit-due)
                misses+=actual>due
            changed+=int(swap)
            blocks+=len(row['records'])
            times.append(row['wall_ns'])
            pit.extend(v[-1] for v in row['records'])
        scores[name]=(misses,changed,blocks)
        print(name,'misses, swaps, blocks',scores[name],
              'host ms median/max',round(median(times)/1e6,3),round(max(times)/1e6,3),
              'PIT ticks median/max',median(pit),max(pit))
    assert scores['original']==scores['restored'] and scores['approved']==scores['rejected']
    assert scores['approved'][0]<scores['original'][0] and scores['approved'][1]==8
    assert jobs==128 and arm==419
    for i,(reason,name) in enumerate(product(range(1,5),['first','second'])):
        arm+=1
        models+=1
        row=next(rows)
        f=str(reason+1)
        assert row['digits']=='1141'+('0'+f if name=='first' else f+'0')+values[i+16]
        assert row['models']==models and row['phase']==name and row['reason']==reason
        arm,jobs=check(row,arm,jobs,True)
    assert arm==441 and jobs==132 and models==11
    assert next(rows)==dict(kind='passed',boots=1) and not list(rows)
    print('6 boots; 64 matched pairs; 416 ordinary blocks; 8 failures withdrawn; 441 main timer arms')


if __name__=='__main__':
    audit(Path(sys.argv[1]))
