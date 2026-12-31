"""Offline only. Build no guest kernel. Use the original phase-5 evaluator."""
from pathlib import Path
from hashlib import sha256
from struct import pack_into
from ctypes import c_uint64,c_void_p,c_uint,CDLL,create_string_buffer,byref
import sys,json
sys.path[:0]=['lisp','workflows/window']
from bootstrap import tree,emit
from equiv89 import direct
from itertools import product
assert __debug__
def sha(x):return sha256(x).hexdigest()
def submit(code,offset):
    assert 0<len(code)<=92 and 0<=offset<=1016 and offset%8==0
    # count is zero. No phase-5 input string is visible to the program.
    d=bytearray(4096)
    for i in range(8):
        j=96*i
        pack_into('<HH',d,j,len(code),0)
        d[j+4:j+4+len(code)]=code
        pack_into('<I',d,j+3076,offset+i)
    assert len(d)==4096
    page=create_string_buffer(bytes(d),4096)
    bits=0
    for i in range(8):
        slot=byref(page,i*96)
        work=create_string_buffer(4096)
        value=vm.evaluate(slot,work,5)
        assert page.raw==d
        if value not in [1<<32,(1<<32)+1]:return None
        bits|=(value&1)<<i
    return bits
vm=CDLL(str(Path('build/local101.so').resolve()))
vm.evaluate.argtypes=[c_void_p,c_void_p,c_uint]
vm.evaluate.restype=c_uint64
vm.gate79.argtypes=[c_void_p,c_uint,c_void_p]
vm.gate79.restype=c_uint
trace=list(map(json.loads,Path('evidence/rehearsal/operating101.jsonl').read_bytes().splitlines()))
assert trace[0]['pin']=='29ff04c98ceef2c82b142c52b20ce51e27227e3fb1f45f84833122ea854e4962'
s=Path('workflows/window/direct101.lisp').read_bytes()
for k,program in [('l',s),('h',s.replace(b'(+ 3 (g 0))',b'(+ 2 (g 0))',1))]:
    code=emit(tree(program))
    assert len(code)==82 and all(code.hex()==d['code'] for d in trace if d['kind']=='build' and d['source']==k)
    compact=bytes(submit(code,i) for i in range(0,1024,8))
    assert len(compact)==128
    table=bytes((word>>bit)&1 for word in compact for bit in range(8))
    expected=[d['values'] for d in trace if d['kind']=='table' and d['source']==k]
    assert expected and set(expected)=={table.hex()}
    if k=='l':assert table==bytes(direct(*r) for r in product(range(1,5),range(1,5),range(1,9),range(1,9)))
    gate=vm.gate79(table,1024,bytes(1024))
    assert gate==(0 if k=='l' else 17)
    print(k,len(code),len(compact),sum(table),gate,sha(table))
for i in range(8):
    for bad in ('2','(r x)'):
        program=f'(? (= x {i}) {bad} 1)'.encode()
        assert submit(emit(tree(program)),0) is None
print('Whole-group refusal for both faults at all eight positions. Host VM only.')
