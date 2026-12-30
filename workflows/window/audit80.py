"""Offline recount. No guest driver, gate, model, host policy or network."""
from itertools import product
from statistics import median
from pathlib import Path
from hashlib import sha256
import sys,json
assert __debug__
events=iter(json.loads(line) for line in Path(sys.argv[1]).read_text().splitlines())


def take(kind):
    e=next(events)
    assert e.pop('kind')==kind
    return e


rows=list(product(range(1,5),range(1,5),range(1,9),range(1,9)))
policies=[bytes(1024),bytes(x>=a+b+2 and b<=y<a+b for a,b,x,y in rows),
          bytes(x>=a+b+2 and y<a+b+2 for a,b,x,y in rows)]
digests=[sha256(p).hexdigest() for p in policies]
assert take('start')['image']=='6a044c2b925e9ee40ec895a7a615d827c5dd6c79123eb85aa3e040246c5c5411'


def boot(case):
    global models,calls,arms,jobs,current,pending
    assert take('boot')==dict(case=case)
    models=calls=arms=jobs=current=pending=0


def keys(series):
    global models,calls,arms,current,pending
    for key in series.split():
        d=take('decision')
        mode=0
        reason=None
        if key in ('w','v','x'):
            models+=1
            arms+=1
            calls+=1
            if key=='x':
                assert current==1
                reason=893
            elif key=='v' and current==2:
                reason=26
            else:
                mode=1
                pending=1 if key=='v' else 2
        elif key=='y':
            assert pending>current
            current,pending=pending,0
            calls+=1
        elif key in ('f4','f10'):
            mode=2 if key=='f10' else 0
            current=0
        else:
            assert key in ('n','ret') and not current
        assert [d[k] for k in ('key','code','mode','arms','calls','models','jobs')]==[
               key,reason,mode,arms,calls,models,jobs]
        assert (d['active'],d['pending'])==(digests[current],digests[pending])


def shift(tag,row,items,lab=0):
    global arms,jobs,current
    d=take('shift')
    assert (d['phase'],d['row'],d['events'],d['lab'])==(tag,row,items,lab)
    rule=tuple(map(int,row))
    swap=policies[current][rows.index(rule)]
    roles=['AB'.index(e[0]) for e in items]
    order=sorted(range(len(items)),key=lambda k:roles[k]^swap)
    slots=[[j,int(e[1:3]),'VFCD'.index(e[3]),0,0,0,0,0] for j,e in zip(roles,items)]
    seen=[{},{}]
    level=[3,3]
    counts=[0,0]
    finish=[0,0]
    completed=''
    notices=[]
    times=[]
    reason=0
    front=0
    for tick,k in enumerate(order,1):
        rec,visible,nout,ns=d['steps'][tick-1]
        assert ns>0
        times.append(ns)
        j,seq,signal=slots[k][:3]
        prev=level[j]
        h=seen[j]
        if seq in h: result=1 if h[seq]==signal else 7
        elif seq<max(h,default=-1): result=1
        elif signal==3: result=2
        elif prev==signal: result=0
        elif prev==3: result=0 if not signal else 3
        elif not signal: result=5
        elif not prev: result=3
        else: result=4 if signal==2 else 6
        if counts[j]==rule[j]+1:
            assert not rec
            reason=1
        else:
            arms+=1
            f=1+(lab-1)%3 if lab and tick==1+(lab-1)//3 else 0
            assert rec[:-1]==[k,(32,32,40,6)[f],(result,result^1,0,0)[f],arms]
            assert f==2 or 0<rec[-1]<=59659
            reason=(0,2,4,3)[f]
        if not reason:
            counts[j]+=1
            fresh=result not in (1,7)
            if fresh:
                h[seq]=signal
                if signal!=3: level[j]=signal
            slots[k][3:]=[result+1,tick,0,int(fresh),level[j]]
            if counts[j]==roles.count(j):
                finish[j]=tick
                jobs+=1
                completed+=items[k][0]
            for i in range(front,len(items)):
                if not slots[i][4]: break
                entry=slots[i]
                entry[5]=max(x[4] for x in slots[:i+1])
                if 4<=entry[3]<=7:
                    notices.append([entry[0],entry[1],entry[3]-1,entry[5]])
                front+=1
        assert visible==front and nout==len(notices)
        if reason or tag=='stop': break
    assert len(d['steps'])==tick and (d['arms'],d['models'],d['jobs'])==(arms,models,jobs)
    assert d['slots']==slots and d['notices']==notices and d['levels']==level
    assert d['last']==[1+max(h,default=-1) for h in seen]
    assert (d['reason'],d['order'],d['finish'])==(reason,completed,finish)
    if reason or tag=='stop':
        assert tag in ('failure','overrun','stop')
        if reason:
            current=0
            keys('n')
        return
    assert front==len(items)
    job=[max(0,t-rule[2+j]) for j,t in enumerate(finish)]
    review=[max(0,x[5]-rule[2+x[0]]) for x in slots]
    alerts=[max(0,t-rule[j+2]) for j,seq,code,t in notices]
    logical=([s[:4]+s[6:] for s in slots],[n[:3] for n in notices],level)
    return job,review,alerts,logical,times,[x[5] for x in slots]


boot('stop')
keys('v y')
shift('stop','1141',['A09F','B00C'])
keys('f10')
boot('failures')
keys('ret ret ret ret ret')
for lab in range(1,7):
    keys('w y')
    shift('failure','1142',['A09F','B00C'] if lab<=4 else ['B00C','A09F'],lab)
for h,t in [('A','B'),('B','A')]:
    keys('w y')
    shift('overrun','1142',[h+'01F',h+'02C',h+'03V',t+'01F'])
keys('f10')
boot('trial')
keys('v y w y')
inputs=take('inputs')
a,b=inputs['a'],inputs['b']
assert a!=b and 0<=a<99 and 0<=b<99
cases=[]
for row in ('1141','1142','1121'):
    for na,nb in product((1,2),repeat=2):
        aa=[f'A{a:02}F',f'A{a+1:02}C'][:na]
        bb=[f'B{b:02}C',f'B{b+1:02}V'][:nb]
        cases.extend([(row,aa+bb),(row,bb+aa)])
cases.extend([('1251',s.split()) for s in ('A09F B00C B01F','B00C B01F A09F')])
cases.extend([('4387','B00C A09F B09D A10C A10C A10V B10D A11V'.split()),
              ('4487','A01V B02D A03C B03C A02F B04F A04V B05V'.split())])
all_scores=[]
for tag,series in [('original','f4'),('first','v y'),('refused','x'),
                   ('second','w y'),('downgrade','v'),('restored','f4')]:
    keys(series)
    results=[shift(tag,*c) for c in cases]
    job,review,alerts,logical,times,when=map(list,zip(*results))
    if not all_scores: baseline=logical
    assert baseline==logical
    values=[sum(z,[]) for z in (job,review,alerts)]
    assert when[0][1]==2 and when[1][0]==(1 if current else 2)
    all_scores.append((values,when))
    print(tag,'reports',len(values[1]),'notices',len(values[2]),'lateness job/review/notice',
          *map(sum,values),'late counts',*[sum(n>0 for n in z) for z in values],
          'median grant observation ms',round(median(sum(times,[]))/1e6,3))
assert all_scores[0]==all_scores[5] and all_scores[1]==all_scores[2] and all_scores[3]==all_scores[4]
for i in (1,3):
    for new,old in zip(all_scores[i][0],all_scores[i-1][0]):
        assert sum(new)<sum(old) and all(x<=y for x,y in zip(new,old,strict=True))
keys('f10')
assert take('passed')=={'boots':3} and next(events,None) is None
print('verified 3 boots, 168 ordinary shifts, 8 withdrawals, 1 hidden-result stop, trial arms',arms)
