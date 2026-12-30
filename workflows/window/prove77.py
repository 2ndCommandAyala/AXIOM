"""Host feasibility only. Compare a raw-table checker with a separate oracle."""
import ctypes as C,json,sys,subprocess
from pathlib import Path
from tempfile import TemporaryDirectory
from hashlib import sha256
from learn77 import features,infer
assert __debug__
here=Path(__file__).resolve().parent
jobs=[(a,b,x,y) for a in range(1,5) for b in range(1,5) for x in range(1,9) for y in range(1,9)]


def lateness(row,swap,mask):
    duration=row[:2]
    due=row[2:]
    t=0
    loss=[0,0]
    for j in ([1,0] if swap else [0,1]):
        t+=duration[j]+int(bool(mask&(1<<j)))
        loss[j]=max(0,t-due[j])
    return loss


def misses(row,swap):
    return sum(v>0 for v in lateness(row,swap,0))


def worse(row,mask):
    return any(b>a for a,b in zip(lateness(row,0,mask),lateness(row,1,mask)))


def score(table,odd):
    ix=[i for i,j in enumerate(jobs) if sum(j)%2==odd]
    return [sum(misses(jobs[i],table[i]) for i in ix),sum(table[i] for i in ix),
            sum(worse(jobs[i],mask) for i in ix if table[i] for mask in range(4))]


def test(gate,model):
    ab=bytes(len(jobs))
    learned=bytes(infer(model,features(*j)) for j in jobs)
    tables=dict(AB=ab,shortest=bytes(a>b for a,b,x,y in jobs),
                earliest=bytes(x>y for a,b,x,y in jobs),learned=learned)
    results={k:[score(t,odd) for odd in range(2)] for k,t in tables.items()}
    print(json.dumps(dict(model=model,columns=['misses','changes','regressions'],scores=results),sort_keys=True))
    assert gate(ab,1024)==gate(learned,1024)==0
    assert all(v[0]<results['AB'][i][0] and v[1] and not v[2] for i,v in enumerate(results['learned']))
    # Directly test all 1,024 single-entry alternatives, including unsafe ones.
    for i,row in enumerate(jobs):
        candidate=ab[:i]+b'\1'+ab[i+1:]
        assert gate(candidate,1024)==(i+1 if any(worse(row,m) for m in range(4)) else 0)
    i=max(i for i,j in enumerate(jobs) if not learned[i] and misses(j,1)<misses(j,0)
          and any(worse(j,m) for m in range(1,4)))
    harmful=learned[:i]+b'\1'+learned[i+1:]
    assert gate(harmful,1024)==i+1
    assert gate(learned[:-1]+b'\xff',1024)==1026 and gate(learned[:-1],1023)==1025
    assert gate(None,0)==1025
    active=ab
    log=[]
    for proposal,confirmed in [(learned,False),(learned,True),(harmful,True),(learned[:-1],True),
                               (learned[:-1]+b'\xff',True),(None,True),(ab,True)]:
        result=gate(proposal,len(proposal) if proposal is not None else 0)
        if result==0 and confirmed:
            active=bytes(proposal)
        log.append([result,sha256(active).hexdigest()])
    assert [h for _,h in log]==[sha256(v).hexdigest() for v in [ab]+[learned]*5+[ab]]
    print(json.dumps(dict(index=i,row=jobs[i],violations=[m for m in range(4) if worse(jobs[i],m)],
                          harmful=[score(harmful,m) for m in (0,1)],trace=log)))


if __name__=='__main__':
    with TemporaryDirectory() as tmp:
        lib=Path(tmp)/'checker.so'
        subprocess.run(['cc','-std=c11','-Wall','-Wextra','-Werror','-O2','-shared','-fPIC',
                        str(here/'gate77.c'),'-o',str(lib)],check=True)
        gate=C.CDLL(str(lib)).gate77
        gate.argtypes=[C.c_char_p,C.c_uint]
        gate.restype=C.c_uint
        test(gate,json.loads(Path(sys.argv[1]).read_text()))
