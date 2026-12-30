"""Reconstruct on-disk expectations without executing either guest guard."""
from record83 import CASES,files as previous,both,digest
from exposure87 import released

assert __debug__


def files(tag,name,model,k=None,progress=0):
    row,raw,_=CASES[name]
    events=raw.split()
    jobs=['AB'.index(e[0]) for e in events]
    old,state=previous(tag,name,model,k,progress)
    if not state[25]:return old,state
    ab,ba=[released(jobs,j) for j in (0,1)]
    risk=next((i for i,(e,a,b) in enumerate(zip(events,ab,ba),1)
               if e[-1]=='C' and b>a),0)
    if not risk or 0<state[24]<=risk:return old,state

    # If the first violation moved, AB still applies but the witnessed
    # position must move too. Rebuild every sector, not only the last one.
    baseline,expected=previous(tag,name,'',k,progress)
    def stamp(wire,addr):
        assert wire[addr:addr+2]==b'\0\0'
        return wire[:addr]+bytes([risk,1])+wire[addr+2:]
    updated=[]
    for index,volume in enumerate(baseline):
        result=bytearray(volume)
        count=(len(events) if k is None else k)*2 if index<2 else (progress+3-index)//2
        for sector in range(1,count+1):
            off=sector*512
            payload=volume[off:off+256]
            assert payload[:2]==b'AX'
            result[off:off+512]=both(stamp(payload,48 if index<2 else 40))
        updated.append(bytes(result))
    return tuple(updated),stamp(expected,24)
