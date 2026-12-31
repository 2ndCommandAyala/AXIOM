"""Independent history and completed I/O check, separate from display latency."""
from pathlib import Path
from hashlib import sha256
import json,re,sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from sources_audit99 import PIN,History,combine,digest,view
from audit94 import IDLE
assert __debug__
assert sha256(Path('build/source99.img').read_bytes()).hexdigest()==PIN
rows=iter(map(json.loads,Path(sys.argv[1]).read_text().splitlines()))
start=next(rows)
t=start['tag']
assert re.fullmatch('[0-9A-F]{8}',t)
a,b=History(t,'timing','132','WMM'),History(t,'plain','312','OOO')
for s in (a,b):
    for code in s.path:
        s.manual=int(code=='M')
        s.grant()
media=digest(combine(a.sealed(),a.stamp(),b.sealed()))
assert start==dict(kind='visible',tag=t,pin=PIN,media=media,screen=view(a,b)[0])
times=[]
for j in range(6):
    x=next(rows)
    assert x==dict(kind='refresh',index=j,reads=[42,42,126,126,106],samples=x['samples'],us=x['us'],writes=[0]*5)
    assert x['samples']>=1 and 0<x['us']<6000000
    times.append(x['us'])
assert next(rows)==dict(kind='end',media=media,receipt=[0,0,0,IDLE,0,0])
assert next(rows,None) is None
print(json.dumps(dict(complete=6,earliest_us=min(times),latest_us=max(times),over140=sum(x>140000 for x in times),reads=2652)))
