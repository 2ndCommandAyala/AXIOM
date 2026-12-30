"""Compare the unmodified host build of the VM with exhaustive simulation."""
from ctypes import CDLL,c_uint64,create_string_buffer
import sys
from pathlib import Path
sys.path.insert(0,str(Path('lisp').resolve()))
from bootstrap import B,tree,emit,record
from audit import as_source
from score import ROOT,ORDERS,samples,evaluate

code=emit(tree((ROOT/'protected.lisp').read_bytes()))
assert as_source(B,(ROOT/'protected.lisp').read_bytes())==code
fn=CDLL('build/window-check.so').evaluate
fn.restype=c_uint64
table=bytes(x for p in ORDERS for x in p)
print(len(code),'bytes')
for case in ('A','B'):
    for i,(jobs,_) in enumerate(samples(4201,case,512)):
        inp=bytes(v for j in jobs for v in j)+table
        v=fn(record(code,inp),create_string_buffer(4096),5)
        target=evaluate(jobs)[0]
        assert v==(1<<32)+target,(i,jobs,v,target)
    print(case,'512 development queues matched')
