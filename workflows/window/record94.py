"""Driver-side sector expectations, retaining Seed 88's critical veto."""
import record92 as m
from record82 import record,INPUTS
from record83 import both,source
from cases94 import REPEAT

assert __debug__
m.CASES['repeat94']=REPEAT


def volumes(t,name,learned,k,manual=0,sealed=False):
    row,raw,program=m.CASES[name]
    n=len(raw.split())
    assert not sealed or k==n
    if name=='veto':
        assert learned and not manual and not sealed
        return m.sets(t,name,k=k)
    body,_=m.sets(t,name,k=0)
    if not k:return body,bytes(168)
    label=source(name,program if learned else '')
    assert label in INPUTS
    wire,state=record(label,k*2,manual=manual)
    parts=list(body)
    for j in range(2):
        disk=bytearray(body[j])
        for off in range(512,512*(2*k+1),512):
            sector=bytearray(wire[j][off:off+256])
            sector[:8]=b'AX83LOG1'
            sector[192:200]=t.encode()
            disk[off:off+512]=both(sector)
        parts[j]=bytes(disk)
    if sealed:
        order=bytes(j+1 for j in sorted(range(n),key=lambda j:state[36+8*j]))
        def sector(magic):
            return both((magic+t.encode()+state+bytes([manual])+order).ljust(256,bytes(1)))
        logs=sector(b'AX83ASK1')+sector(b'AX83ACK1')
        for i in (2,3):parts[i]=body[i][:512]+logs+body[i][1536:]
        parts[4]=body[4][:512]+sector(b'AX92USE1')+body[4][1024:]
    return tuple(parts),state
