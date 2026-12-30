"""Recompute both 96B cold controls from the independent review oracle."""
from pathlib import Path
import re,json,sys
from hashlib import sha256
sys.path.insert(0,str(Path('workflows/window').resolve()))
from audit92 import expected,digest,KNOWN,SEALED
from paired_audit96 import PIN,IDLE

assert __debug__ and sha256(Path('build/paired96.img').read_bytes()).hexdigest()==PIN
arg,=sys.argv[1:]
records=iter(map(json.loads,Path(arg).read_text().splitlines()))
labels=set()
for case in ('ordinary','tail'):
    for role in range(3):
        x=next(records)
        if not role:
            t=x['tag']
            assert re.fullmatch('[0-9A-F]{8}',t) and t not in labels
            labels.add(t)
            body=expected(t,step=5)[0]
            if case=='tail':
                other=expected(t,'other',step=5)[0]
                body=tuple(a[:10752]+b[:10752]+bytes(1048576-21504) for a,b in zip(body,other,strict=True))
        assert x==dict(kind='sealed',case=case,role=role,tag=t,receipt=[0,0,0,IDLE,0,0],
                       media=digest(body),label=SEALED if role==2 else KNOWN)
assert next(records,None) is None
print('6 sealed cold opens; 0 arms; 0 writes')
