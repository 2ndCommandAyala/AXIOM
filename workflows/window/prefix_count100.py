"""Separate enumeration of guard decisions with the unmodified prefix88.c."""
import sys,os,ctypes,json
from ctypes import c_uint,c_ubyte,POINTER
from itertools import combinations,product
from pathlib import Path
from collections import Counter
sys.path.insert(0,str(Path('workflows/window').resolve()))
from reference80 import observe,monitor
assert __debug__
guard=ctypes.CDLL(str(Path(sys.argv[1]).resolve())).prefix81
guard.argtypes=(POINTER(c_ubyte),c_uint,c_uint,c_uint)
guard.restype=c_uint
policy=monitor.load_policy()
seen=set()
c=Counter()
for a,b in product(range(1,5),repeat=2):
    for na,nb in product((a,a+1),(b,b+1)):
        n=na+nb
        for js in combinations(range(n),nb):
            for slot in range(n):
                raw=(c_ubyte*(8*n))()
                na0=nb0=0
                events=[]
                for j in range(n):
                    job=int(j in js)
                    seq=nb0 if job else na0
                    sig=1 if j==slot else 3
                    events.append('AB'[job]+'%02d'%seq+'VFCD'[sig])
                    raw[8*j:8*j+3]=job,seq,sig
                    nb0+=job
                    na0+=1-job
                    if j==slot:
                        left=na+nb0 if nb0 else na0
                        alt=nb+na0 if na0 else nb0
                if (tuple(events) not in seen) and a+b<=6:
                    acts,notes,_,_=observe(policy,events)
                    assert len(notes)==1 and notes[0][0]==slot
                    seen.add(tuple(events))
                for x in range(a+b+2,9):
                    for y in range(1,a+b+2):
                        veto=guard(raw,n,x,y)
                        assert veto<=n
                        due=y if slot in js else x
                        p,q=max(0,left-due),max(0,alt-due)
                        c['cases']+=1
                        c['veto']+=bool(veto)
                        c['worse']+=q>p
                        c['better']+=q<p
                        c['gain']+=q<p and not veto
                        c['harm']+=q>p and not veto
                        c['original']+=p
                        c['checked']+=p if veto else q
assert [c[k] for k in ['cases','veto','worse','better','gain','harm','original','checked']]==[53430,16234,4435,9326,8231,0,51798,37843]
print('Distinct SQLite inputs:',len(seen),dict(c))
