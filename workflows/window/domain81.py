"""Compare the exact guest predicate with an arrival-ordered FIFO simulation."""
from collections import Counter
from itertools import product
from pathlib import Path
from tempfile import TemporaryDirectory
import ctypes as C,json,subprocess
from learn77 import infer,features
assert __debug__


def simulation(jobs,swap,limits):
    pending=set()
    released=[]
    finish=[0,0]
    order=sorted(range(len(jobs)),key=lambda i:jobs[i]^swap)
    for tick,i in enumerate(order,1):
        finish[jobs[i]]=tick
        pending.add(i)
        while len(released) in pending:
            released.append(tick)
    return ([max(0,t-limits[j]) for t,j in zip(released,jobs)],
            [max(0,t-d) for t,d in zip(finish,limits)])


def exercise(guard):
    here=Path(__file__).resolve().parent
    models=[json.loads((here/f'tree{n}.json').read_bytes()) for n in (77,79)]
    assert guard(None,2,1,1)==11
    for bad in (bytes(16),bytes([1])*16,bytes(8)+bytes([2])+bytes(7)):
        assert guard(bad,2,1,1)==11
    valid=bytes(8)+bytes([1])+bytes(7)
    for args in ((0,1,1),(1,1,1),(11,1,1),(2,9,8),(2,8,0)):
        assert guard(valid,*args)==11
    total=0
    c=[Counter(),Counter()]
    for n in range(2,11):
        for jobs in product((0,1),repeat=n):
            a,b=jobs.count(0),jobs.count(1)
            if not (1<=a<=5 and 1<=b<=5): continue
            slots=b''.join(bytes([j])+bytes([255])*7 for j in jobs)
            for x,y in product(range(1,9),repeat=2):
                base,new=(simulation(jobs,k,(x,y)) for k in (0,1))
                delta=[u-v for u,v in zip(new[0],base[0])]
                fail=next((i for i,d in enumerate(delta,1) if d>0),0)
                for u,v in product((a,a-1),(b,b-1)):
                    if not (1<=u<=4 and 1<=v<=4): continue
                    total+=1
                    result=guard(slots,n,x,y)
                    assert result==fail
                    requested=[infer(m,features(u,v,x,y)) for m in models]
                    assert requested[0]<=requested[1]
                    prior=base
                    for k,ask in enumerate(requested):
                        if not ask: continue
                        c[k]['selected']+=1
                        c[k]['fallback' if result else 'gain' if min(delta)<0 else 'tie']+=1
                        if result and min(delta)<0: c[k]['mixed']+=1
                        actual=base if result else new
                        for p,q in zip(prior,actual):
                            assert all(r<=s for r,s in zip(q,p))
                        prior=actual
    assert total==127360
    assert c==[dict(selected=3542,fallback=970,gain=2313,tie=259,mixed=293),
               dict(selected=8602,fallback=2486,gain=4357,tie=1759,mixed=854)]
    print(total,'finite cases, first and second model:',*[dict(v) for v in c])


if __name__=='__main__':
    with TemporaryDirectory() as tmp:
        lib=Path(tmp)/'guard.so'
        raw=Path(tmp)/'guest.bin'
        subprocess.run(['cc','-nostdlib','-shared','build/prefix81.o','-o',lib],check=True)
        subprocess.run(['objcopy','-O','binary','-j','.text',lib,raw],check=True)
        assert raw.read_bytes()==Path('build/prefix81.bin').read_bytes()
        assert Path('build/review81.img').read_bytes().count(raw.read_bytes())==1
        fn=C.CDLL(str(lib)).prefix81
        fn.argtypes=[C.c_char_p,C.c_uint,C.c_uint,C.c_uint]
        fn.restype=C.c_uint
        exercise(fn)
