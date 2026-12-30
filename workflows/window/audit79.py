"""Offline recount from the input digits and observations; no engine imports."""
from hashlib import sha256
from itertools import product
from statistics import median
from pathlib import Path
import sys,json
assert __debug__
events=iter(json.loads(line) for line in Path(sys.argv[1]).read_text().splitlines())


def take(kind):
    e=next(events)
    assert e.pop('kind')==kind
    return e


def h(t):
    return sha256(bytes(t)).hexdigest()


def finish(pair,swap):
    a,b=pair
    return [a+b,b] if swap else [a,a+b]


def losses(row,k):
    a,b,x,y=row
    return [max(0,t-d) for i,j in product(range(2),repeat=2)
            for t,d in zip(finish((a+i,b+j),k),(x,y))]


rows=list(product(range(1,5),range(1,5),range(1,9),range(1,9)))
base=[0]*1024
first=[]
second=[]
for row in rows:
    ab,ba=losses(row,0),losses(row,1)
    ok=all(l<=r for l,r in zip(ba,ab))
    first.append(int(ok and ba[1]==0<ab[1]))
    second.append(int(ok and sum(ba)<sum(ab)))
mixed=second.copy()
mixed[max(i for i,v in enumerate(first) if v)]=0
tables=[base,first,second,mixed]
scores=[]
for table in tables:
    v=[z for row,k in zip(rows,table) for z in losses(row,k)]
    scores.append([sum(table),sum(z>0 for z in v),sum(v),h(table)])
comparison=take('comparison')
assert comparison['edits']==3072 and comparison['tables']==scores and comparison['old_accepts_original']
assert scores[3][2]<scores[1][2] and sum(a>b for a,b in zip(first,mixed))==1
print('domain BA/misses/late', [r[:3] for r in scores])
assert take('start')['image']=='04cfea84beabfb192328f998de9194eaf5e8c3867e76580c9a374562ebc78831'


def boot(case):
    global active,pending,models,calls,arms,jobs
    assert take('boot')['case']==case
    active=pending=models=calls=arms=jobs=0


def decisions(keys):
    global active,pending,models,calls,arms,jobs
    for key in keys.split():
        e=take('decision')
        mode=0
        reason=None
        if key=='y':
            assert pending
            active=pending
            pending=0
            calls+=1
        elif key=='esc':
            assert pending
            pending=0
        elif key in ('f4','f10'):
            active=pending=0
            mode=2 if key=='f10' else 0
        elif key not in ('ret','n'):
            assert not pending
            models+=1
            arms+=1
            calls+=key not in ('s','t')
            if key=='w+f10':
                active=0
                mode=2
            elif key in ('v','o','w','x'):
                j={'v':1,'o':0,'w':2,'x':3}[key]
                prior=tables[active]
                proposal=tables[j]
                diff=[i for i in range(1024) if prior[i]!=proposal[i]]
                worse=[i for i in diff if any(a>b for a,b in zip(
                    losses(rows[i],proposal[i]),losses(rows[i],prior[i])))]
                if worse: reason=min(worse)+1
                elif not diff: reason=1027
                else: pending,mode=j,1
            elif key in ('m','c'):
                reason=1026 if key=='m' else 1023
            else:
                assert key in ('w+y','s','t')
        assert [e[k] for k in ('key','mode','code','models','calls','arms','jobs')]==[
            key,mode,reason,models,calls,arms,jobs]
        assert e['active']==h(tables[active]) and e['pending']==h(tables[pending])


for tag,keys in [('reset','v y w y'),('queue','v y w+f10'),('review','v y w f10'),
                 ('entry','v y w y f10'),('restore','v y w+y w esc w f4 v y v m s c t ret f10')]:
    boot(tag)
    decisions(keys)
boot('trial')
decisions('v y w y')
values=take('inputs')['values']
assert len(values)==33 and all(len(v)==4 and v.isascii() and v.isdigit() and v[:2]!=v[2:] for v in values)
shapes=('2161','1262','1142','1152','1251','1261','4487','4488')
cases=[r+str(i)+str(j)+v for (r,i,j),v in zip(product(shapes,range(2),range(2)),values)]


def check(s,phase):
    global jobs,arms,active
    e=take('run')
    assert e['phase']==phase and e['digits']==s and e['models']==models
    row=tuple(map(int,s[:4]))
    which=tables[active][rows.index(row)]
    order='BA' if which else 'AB'
    done=''
    durations=[int(s[i])+int(s[i+4]) for i in range(2)]
    pos=[0,0]
    sums=[0,0]
    block=0
    for name in order:
        j='AB'.index(name)
        extra=int(s[j+4])
        for step in range(min(durations[j],row[j]+1)):
            baseval=int(s[6+2*j:8+2*j])+64*step
            result=sum(i**2 for i in range(baseval,baseval+64))
            arms+=1
            r=e['records'][block]
            assert r[:-1]==[j,step,extra*65536+baseval,arms,result] and 0<r[-1]<=59659
            block+=1
            sums[j]+=result
        if extra>1:
            assert phase=='withdraw' and done=='B'
            active=0
            break
        jobs+=1
        done+=name
        pos[j]=block
    assert e['order']==done and e['jobs']==jobs and len(e['records'])==block
    assert e['finish']==pos and e['sums']==sums and e['wall_ns']>0
    return [max(0,p-d) for p,d in zip(pos,row[2:])],block,e['wall_ns']


history=[]
for phase,keys in [('original','f4'),('first','v y'),('refused','o v x'),
                   ('second','w y'),('downgrade','v w t'),('restored','f4')]:
    decisions(keys)
    result=[check(s,phase) for s in cases]
    times=[t/1e6 for _,_,t in result]
    loss=[v for pair,_,_ in result for v in pair]
    history.append(loss)
    print(phase,'blocks',sum(n for _,n,_ in result),'misses',sum(v>0 for v in loss),
          'lateness',sum(loss),'host median/max ms',round(median(times),3),round(max(times),3))
assert history[0]==history[5] and history[1]==history[2] and history[3]==history[4]
for i in (1,3):
    assert all(x<=y for x,y in zip(history[i],history[i-1])) and sum(history[i])<sum(history[i-1])
decisions('w y')
assert check('125120'+values[-1],'withdraw')[1]==4
decisions('n f10')
assert (jobs,arms,calls,models)==(385,975,15,11)
assert take('passed')==dict(boots=6) and next(events,None) is None
print('verified 6 boots, 192 ordinary pairs, 1 withdrawal, 975 trial timer arms')
