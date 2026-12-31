"""Check the saved prefix independently. The prefix has no known proposer."""
from pathlib import Path
import sys,json,re
from hashlib import sha256
sys.path.insert(0,str(Path('workflows/window').resolve()))
from audit94 import Shift,ACTIONS,digest
from audit98 import PIN
assert __debug__
image=Path('build/history98.img').read_bytes()
assert sha256(image).hexdigest()==PIN
rows=iter(map(json.loads,Path(sys.argv[1]).read_text().splitlines()))
for key,name,ident,offset,pin in [
 ('w','learned',16,133,'f6b589e9e9f630ac739780f89b6d2015215c1d4208bc2f2c2f2443f66ab9f93d'),
 ('g','direct',8,207,'e7e660d65a753f86751051824524c58589986dda718412acc0a838a14667b202')]:
    x=next(rows)
    if key=='w':t=x['tag']
    assert re.fullmatch('[0-9A-F]{8}',t)
    s=Shift(t,'timing','123')
    s.grant()
    s.reset()
    assert x==dict(kind='prefix',tag=t,key=key,pin=PIN,media=digest(s.body))
    def check(action,mode,status):
        x=next(rows)
        m=int(action!='boot')
        frame=None
        if action=='grant':
            j=s.grant()
            e=s.events[j]
            ticks=x['frame'][4]
            assert 0<ticks<=59659
            frame=[j,s.job[j],int(e[1:3])+1+256*'VFCD'.index(e[-1]),ACTIONS.index(s.actions[j]),ticks,s.k]
        assert x==dict(kind='event',action=action,active=m,arms=m+s.k-1,checks=2*m,k=s.k,
            frame=frame,manual=0,mode=mode,models=m,paused=0,display=s.rows,
            state=s.text.hex(),media=digest(s.body),writes=s.writes(),status=status)
    check('boot',0,'LOCKED. Inspect only. R reviews resume. F4 reviews manual AB.')
    binary=Path('build/'+('learned' if key=='w' else 'rule')+'89.bin').read_bytes()
    assert binary in image and sha256(binary).hexdigest()==pin and binary[offset-2:offset]==bytes([205,32])
    assert next(rows)==dict(kind='active',program=pin,code=ident,offset=offset,checks=2,
        table='531e96ae29cdb8562d571ee1bd06c1cb89dc14dfb9b891eee3ffe2dbf8b62d5f',status='Policy: '+name+'   BA rows: 0161')
    check('ask-renew',7,'Resume this checked order? Y confirms. Esc stays locked.')
    check('resume-renew',5,'Resume confirmed. Space grants one remaining report.')
    check('grant',5,'Step verified. Space runs one more. F10 stops.')
    check('grant',6,'Complete journal. Inspection only. F10 stops.')
assert next(rows)==dict(kind='equal',tag=t,disks=5,bytes_per_point=5*1048576)
assert next(rows,None) is None
print('Two cold resumptions, four checked reports. Matching disks after each report.')
