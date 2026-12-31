"""Host feasibility only: compile the untrusted proposal as Lisp, never install it."""
from ctypes import CDLL,c_uint64,c_uint,c_void_p,create_string_buffer
from pathlib import Path
from hashlib import sha256
from struct import pack
from itertools import product
import sys
assert __debug__
sys.path[:0]=[str(Path(p).resolve()) for p in ['lisp','workflows/window']]
from bootstrap import tree,emit,record,A,B
from audit import as_source
from equiv89 import direct
here=Path(__file__).resolve().parent
vm=CDLL(str(Path(sys.argv[1]).resolve()))
vm.evaluate.argtypes=[c_void_p,c_void_p,c_uint]
vm.evaluate.restype=c_uint64
vm.gate79.argtypes=[c_void_p,c_uint,c_void_p]
vm.gate79.restype=c_uint
def compile_vm(compiler,source):
    out=create_string_buffer(4096)
    n=vm.evaluate(record(compiler,source),out,0)
    assert 0<n<=640
    code=out.raw[:n]
    assert code==emit(tree(source))==as_source(B,source)
    return code

def invoke(code,i):
    data=pack('<HH',len(code),0)+code.ljust(1024,b'\0')+bytes(2048)+pack('<I',i)+bytes(1016)
    assert len(data)==4096
    return vm.evaluate(data,create_string_buffer(4096),5)

def table(source):
    code=compile_vm(c1,source)
    assert code==compile_vm(c2,source)
    values=[invoke(code,i) for i in range(1024)]
    assert set(values)<={1<<32,(1<<32)+1}
    return code,bytes(v&1 for v in values)
def digest(b):return sha256(b).hexdigest()
def gate(test,prior=bytes(1024)):
    return vm.gate79(test,len(test),prior)

start=emit(tree(A,b' \n'))
c1=compile_vm(start,B)
c2=compile_vm(c1,B)
assert c1==c2==compile_vm(c2,B)
s=(here/'direct101.lisp').read_bytes()
code,out=table(s)
expected=bytes(direct(*r) for r in product(range(1,5),range(1,5),range(1,9),range(1,9)))
assert out==expected and sum(out)==161
assert gate(out)==0 and gate(out,out)==1027
assert s.count(b'(+ 3 (g 0))')==2
bad=s.replace(b'(+ 3 (g 0))',b'(+ 2 (g 0))',1)
_,wrong=table(bad)
first=next(i+1 for i,(a,b) in enumerate(zip(out,wrong,strict=True)) if a!=b)
assert gate(wrong)==first and wrong[first-1]==1
print('compiler',len(c1),digest(c1))
print('source',len(s),'code',len(code),digest(code))
print('table',len(out),sum(out),digest(out),'first unsafe row (one-based)',first,'wrong swaps',sum(wrong))

# Require both products from the unchanged, read-only build guest.
# No guest bytecode runs on the host unless it matches the independent translation.
if len(sys.argv)==3:
    import json
    from struct import pack
    records=list(map(json.loads,Path(sys.argv[2]).read_bytes().splitlines()))
    assert len(records)==2
    marker=b'AXIOM67-FILE-0000001 DISPOSABLE QEMU ONLY 67'
    raw=marker.ljust(512,b'\0')
    for n,src in enumerate((s,bad),1):
        block=b''.join(pack('<8sBBH4x496s',b'AX67FILE',n,p,len(src),src[p*496:p*496+496]) for p in range(3))
        raw+=block+bytes(v^255 for v in block)
    raw=raw.ljust(25*512,b'\0').ljust(1048576,b'\x67')
    img=digest(Path('build/compile68.img').read_bytes())
    assert img=='e188680126729fbf0fc6f03fbaabebfccbabb8dd04ea744aba5ab11e451cc53e'
    for i,(src,observed) in enumerate(zip((s,bad),records,strict=True),1):
        translated=emit(tree(src))
        assert observed==dict(slot=i,source=digest(src),bytecode=translated.hex(),product=digest(translated),
            image=img,disk=digest(raw),copies=2,writes=0)
    print('Guest compiler products match both independent translations. No dispatch authority.')
