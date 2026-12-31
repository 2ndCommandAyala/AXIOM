"""Reconstruct each adviser result, including adverse returns, without the keyboard driver."""
import sys,json,re
from pathlib import Path
from itertools import product
from hashlib import sha256
sys.path.insert(0,str(Path(__file__).resolve().parent))
from sources_audit99 import History,digest,expected
from equiv89 import direct
assert __debug__
PIN='4cafa6c22bbd47208541e43d429a3810189e825de958692943855b83e996dc56'
IMAGE=Path('build/cost100.img').read_bytes()
assert sha256(IMAGE).hexdigest()==PIN
IDENT={
    'w':(16,133,'learned89.bin',137,'f6b589e9e9f630ac739780f89b6d2015215c1d4208bc2f2c2f2443f66ab9f93d'),
    'g':(8,120,'compact100.bin',122,'54f9c541872580d5b5d3bae9dc617fd9ec8de979f1c3d6b28b10bf78e5387207')}
for code,ip,name,size,pin in IDENT.values():
    blob=Path('build',name).read_bytes()
    assert len(blob)==size and sha256(blob).hexdigest()==pin
    assert blob[ip-2:ip]==b'\xcd\x20' and blob[8:10]==b'\xeb\xfe'
    assert IMAGE.count(blob)==2
ROWS=list(product(range(1,5),range(1,5),range(1,9),range(1,9)))
DATA=bytes(direct(*row) for row in ROWS)
assert sum(DATA)==161 and DATA==bytes(x>=a+b+2>y for a,b,x,y in ROWS)
TABLE=sum(v<<j for j,v in enumerate(DATA)).to_bytes(128,'little').hex()
EMPTY='00'*128
ZERO=[0]*5
BASE='Baseline ready. No proposal.'
RESTORE='Original policy restored.'
def label(t,tags):
    assert re.fullmatch('[0-9A-F]{8}',t) and t not in tags
    tags.add(t)

def advice(x,p,inc='',fault=0,cancel=False,launch=1,prior=0):
    code,ip,name,size,pin=IDENT[p]
    pending=not (inc or fault)
    who=p if pending and not cancel else inc
    t=x['ticks']
    if fault==4:assert t is None
    else:assert type(t)==int and 0<t<=59659
    us=x['us']
    assert type(us)==int and us>0
    count=prior+int(fault<3)+int(pending and not cancel)
    assert x==dict(kind='advice',source=p,inc=inc,installed=who,code=code,
        offset=8 if fault==4 else ip,reason=1027 if inc and not fault else (0,1023,1026,0,0)[fault],
        fault=fault,cancel=cancel,vector=40 if fault==4 else 32,length=None if fault==4 else 1024-int(fault==3),
        ticks=t,us=us,program=pin,staged=TABLE if pending else EMPTY,table=TABLE if who else EMPTY,
        arms=launch,models=launch,checks=count,writes=ZERO)
    return count

def clear(x,action,arms,checks,media):
    assert x==dict(kind='event',action=action,k=0,mode=0,active=0,paused=0,manual=0,
        models=arms,arms=arms,checks=checks,writes=ZERO,status=RESTORE if action=='withdraw' else BASE,
        frame=None,display=['']*5,state='00'*168,media=media)

def run(rows):
    assert next(rows)==dict(kind='begin',pin=PIN)
    tags=set()
    for p,other in [('w','g'),('g','w')]:
        row=next(rows)
        t=row['tag']
        label(t,tags)
        assert row==dict(kind='challenge',tag=t,inc=p)
        media=digest(expected(t,k=0)[0])
        count=advice(next(rows),p,cancel=True)
        count=advice(next(rows),p,launch=2,prior=count)
        for f in range(5):count=advice(next(rows),other,p,f,launch=f+3,prior=count)
        assert count==6
        clear(next(rows),'withdraw',7,6,media)
        assert next(rows)==dict(kind='switch',tag=t,case='withdrawn',role=0,status=RESTORE,offer=0,
            debits=0,arms=7,writes=ZERO,total=ZERO,returns=1,media=media)
        clear(next(rows),'cold',0,0,media)
    for role in range(3):
        row=next(rows)
        if not role:
            t=row['tag']
            label(t,tags)
            s=History(t,'timing','123','Ggg')
            for _ in range(3):s.grant()
            media=digest(s.sealed())
        assert row==dict(kind='legacy',role=role,tag=t,status='MEDIA REFUSED. No release or retry. F10 stops.',
                         writes=ZERO,media=media)
    assert next(rows)==dict(kind='end') and next(rows,None) is None
    print('14 attempts, 2 cancellations, 2 approvals, 2 ties, 8 faulty returns, 2 restores, 3 legacy refusals, zero writes.')

if __name__=='__main__':run(iter(map(json.loads,Path(sys.argv[1]).read_bytes().splitlines())))
