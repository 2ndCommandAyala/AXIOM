"""Independent expected files. Only synthetic input; no devices or live data."""
from record82 import CASES,INPUTS,SIZE,record,digest
import re

assert __debug__
IDS=tuple('AXIOM83-'+r+'-0000001' for r in ('BASE','KEEP','DESK','COPY'))
VARIANTS=('A09C','B00F','A09C','A01C','B00F','A01D','B01V','B00F')


def source(name,model,variant=False):
    row,raw,_=CASES[name]
    if variant:
        i=list(CASES).index(name)
        items=raw.split()
        items[3 if name=='full' else 0]=VARIANTS[i]
        raw=' '.join(items)
    label=name+'-'+model+('-other' if variant else '')
    INPUTS[label]=row,raw,model
    return label


def both(s):
    assert len(s)==256
    return bytes(s)+bytes(255-b for b in s)


def files(tag,name,model,k=None,progress=0,variant=False):
    assert re.fullmatch('[A-F0-9]{8}',tag) and 0<=progress<=4
    serial=tag.encode()
    parts=[bytearray((i+' DISPOSABLE QEMU ONLY 83').encode()+serial) for i in IDS]
    parts=[v.ljust(512,bytes(1)) for v in parts]
    label=source(name,model,variant)
    n=len(INPUTS[label][1].split())
    if k is None: k=n
    pair,state=record(label,k*2)
    for j,v in enumerate(parts[:2]):
        for i in range(1,2*k+1):
            s=bytearray(pair[j][i*512:i*512+256])
            s[:8]=b'AX83LOG1'
            s[192:200]=serial
            v+=both(s)
    if progress:
        assert k==n
        order=bytes(i+1 for i in sorted(range(n),key=lambda p:state[36+p*8]))
        for i in range(progress):
            magic=b'AX83ASK1' if i<2 else b'AX83ACK1'
            s=magic+serial+state+bytes(1)+order
            parts[2+i%2]+=both(s.ljust(256,bytes(1)))
    return tuple(bytes(v).ljust(SIZE,bytes(1)) for v in parts),state if k else bytes(168)


def notice_list(s):
    return [tuple(s[i:i+3]) for i in range(128,128+4*s[23],4)]

def invalid(tag):
    clean,state=files(tag,'gap','v')
    sealed=files(tag,'gap','v',progress=4)[0]
    wrong=files('FFFFFFFF','gap','v',progress=4)[0]
    for i in range(4):
        for key,value in [('missing',None),('other-tag',wrong[i]),('marker',bytes(512)+sealed[i][512:])]:
            yield f'{key}-{i}',sealed[:i]+(value,)+sealed[i+1:]
    yield 'exchange',sealed[:2]+sealed[2:][::-1]
    for i in (2,3):
        yield 'stale-'+str(i),sealed[:i]+(clean[i],)+sealed[i+1:]
        yield 'tear-'+str(i),sealed[:i]+(sealed[i][:1311]+bytes(SIZE-1311),)+sealed[i+1:]
    yield 'seal-only',sealed[:2]+tuple(b[:512]+bytes(512)+b[1024:] for b in sealed[2:])
    yield 'extra',sealed[:2]+tuple(b[:1536]+b[512:1024]+b[2048:] for b in sealed[2:])
    for label,pos in [('tag',8),('review',16+37),('decision',16+35),('order',185)]:
        def alter(b):
            x=bytearray(b)
            for off in (512,768,1024,1280): x[off+pos]^=1
            return bytes(x)
        yield label,sealed[:2]+tuple(map(alter,sealed[2:]))
    yield 'foreign-content',sealed[:2]+tuple(sealed[i][:512]+wrong[i][512:] for i in (2,3))
    yield 'foreign-work',tuple(clean[i][:512]+wrong[i][512:] for i in (0,1))+clean[2:]


def changes(tag):
    ready=files(tag,'gap','v')[0]
    short=files(tag,'gap','v',1)[0]
    done=files(tag,'gap','v',progress=4)[0]
    for i in range(4):
        yield 'change-'+str(i),ready,ready[:i]+((short if i<2 else done)[i],)+ready[i+1:]
    yield 'before-grant',short,short[:2]+done[2:]
