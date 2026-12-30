"""Independent whole-domain reference versus the compiled C predicates."""
import ctypes as C
from hashlib import sha256
from pathlib import Path
import json,subprocess
from tempfile import TemporaryDirectory
from learn77 import features,infer
from learn79 import train
from prove77 import jobs,lateness

assert __debug__
here=Path(__file__).resolve().parent
one,two=(json.loads((here/f'tree{n}.json').read_bytes()) for n in (77,79))
assert train()==two
ab=bytes(1024)
first,second=(bytes(infer(t,features(*j)) for j in jobs) for t in (one,two))
assert first[892]==second[892]==1
mixed=second[:892]+bytes(1)+second[893:]
tables=[ab,first,second,mixed]
loss=[[tuple(v for m in range(4) for v in lateness(j,k,m)) for k in (0,1)] for j in jobs]


def oracle(p,q):
    better=False
    for i,(a,b) in enumerate(zip(p,q,strict=True)):
        if a==b==0: continue
        ref,after,before=loss[i][0],loss[i][a],loss[i][b]
        if any(v>min(old,base) for v,old,base in zip(after,before,ref)): return i+1
        better |= after!=before
    return 0 if better else 1027


def score(p):
    v=[z for i,k in enumerate(p) for z in loss[i][k]]
    return [sum(p),sum(z>0 for z in v),sum(v),sha256(p).hexdigest()]


def exercise(old,new):
    assert old(ab,1024)==old(first,1024)==old(second,1024)==old(mixed,1024)==0
    assert new(ab,1024,first)==25 and new(mixed,1024,first)==893
    assert new(first,1024,ab)==new(second,1024,first)==0
    assert new(first,1024,second)!=0
    for q in tables[:3]:
        for p in tables:
            assert new(p,1024,q)==oracle(p,q)
        assert new(q,1024,q)==1027
        for i in range(1024):
            p=q[:i]+bytes([1-q[i]])+q[i+1:]
            assert new(p,1024,q)==oracle(p,q)
        for n in (0,1023,1025):
            assert new(first,n,q)==1025
        for k in (None,):
            assert new(k,1024,q)==new(q,1024,k)==1025
        for bad in (2,255):
            p=q[:-1]+bytes([bad])
            assert new(p,1024,q)==new(q,1024,p)==1026
    # A deliberate invalid reference must not substitute for AB protection.
    unsafe=ab[:-1]+bytes([1])
    assert new(unsafe,1024,unsafe)==1024
    scores=[score(t) for t in tables]
    assert scores[2][2]<scores[3][2]<scores[1][2]<scores[0][2]
    print(json.dumps(dict(kind='comparison',columns=['BA','misses','late','sha256'],
                          tables=scores,edits=3072,old_accepts_original=True),sort_keys=True))


if __name__=='__main__':
    with TemporaryDirectory() as tmp:
        out=Path(tmp)/'predicates.so'
        subprocess.run(['cc','-std=c11','-Os','-Wall','-Wextra','-Werror','-fPIC','-shared',
                        here/'gate77.c',here/'gate79.c','-o',out],check=True)
        lib=C.CDLL(str(out))
        lib.gate77.argtypes=[C.c_char_p,C.c_uint]
        lib.gate79.argtypes=[C.c_char_p,C.c_uint,C.c_char_p]
        exercise(lib.gate77,lib.gate79)
