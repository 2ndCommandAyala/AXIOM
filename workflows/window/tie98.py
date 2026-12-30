"""Search valid selected orders for equal total lateness but different late counts."""
from itertools import product,combinations
import sys
from pathlib import Path
sys.path.insert(0,str(Path('workflows/window').resolve()))
from equiv89 import direct
from reference80 import monitor,observe

assert __debug__
def cases():
    for n in range(3,11):
        for pattern in product(range(2),repeat=n):
            ix=[[i for i,j in enumerate(pattern) if j==k] for k in (0,1)]
            if not all(ix):continue
            positions=[]
            for k in range(len(ix[1])+1):
                order=ix[1][:k]+ix[0]+ix[1][k:]
                positions.append([max(order.index(i)+1 for i in range(end+1)) for end in range(n)])
            for x,y in product(range(1,9),repeat=2):
                if not direct(1,1,x,y):continue
                due=[(x,y)[j] for j in pattern]
                loss=[[max(0,a-b) for a,b in zip(pos,due)] for pos in positions]
                if any(a>b for a,b in zip(loss[-1],loss[0])):continue
                for i,j in combinations(range(len(positions)),2):
                    a,b=loss[i],loss[j]
                    if all(v>=w for v,w in zip(a,b)) or all(v<=w for v,w in zip(a,b)):continue
                    for mask in product(range(2),repeat=n):
                        def score(row):
                            values=[v for v,on in zip(row,mask) if on]
                            return sum(values),sum(z>0 for z in values)
                        u,v=score(a),score(b)
                        if u[0]!=v[0] or u[1]==v[1]:continue
                        # unique increasing sequences, alternating new failure and
                        # recovery on each job; a held signal generates no notice
                        levels=[0,0]
                        events=[]
                        for seq,(job,on) in enumerate(zip(pattern,mask)):
                            levels[job]^=on
                            events.append('AB'[job]+('%02d'%seq)+('VF'[levels[job]] if on else 'D'))
                        _,notices,_,_=observe(monitor.load_policy(),events)
                        if [k for k,_ in notices]!=[k for k,on in enumerate(mask) if on]:continue
                        return ('11'+str(x)+str(y),events,i,j,positions[i],positions[j],u,v)
print(cases())
