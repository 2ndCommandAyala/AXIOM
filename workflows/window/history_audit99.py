"""Offline evidence: reconstruct the five volumes after each grant and acceptance."""
from pathlib import Path
from hashlib import sha256
import sys,json,re
sys.path.insert(0,str(Path('workflows/window').resolve()))
from audit94 import ACTIONS
from audit97 import Shift,closed,digest
from audit98 import PIN

assert __debug__
image=Path('build/history98.img').read_bytes()
assert sha256(image).hexdigest()==PIN
traces=iter(map(json.loads,Path(sys.argv[1]).read_text().splitlines()))
answers=[]
programs=[
 ('w','learned',16,133,'f6b589e9e9f630ac739780f89b6d2015215c1d4208bc2f2c2f2443f66ab9f93d'),
 ('g','direct',8,207,'e7e660d65a753f86751051824524c58589986dda718412acc0a838a14667b202')]
for i,(key,name,ident,offset,pin) in enumerate(programs*2):
    renew=i>=2
    row=next(traces)
    if not i:t=row['tag']
    assert re.fullmatch('[0-9A-F]{8}',t)
    s=Shift(t,'timing','123')
    assert row==dict(kind='trial',tag=t,key=key,pin=PIN,blank=digest(s.empty),renew=renew)
    def check(k):
        x=next(traces)
        frame=None
        models=int(k>0)+int(renew and k>1)
        if k:
            j=s.grant()
            e=s.events[j]
            ticks=x['frame'][4]
            assert 0<ticks<=59659
            frame=[j,s.job[j],int(e[1:3])+1+256*'VFCD'.index(e[-1]),ACTIONS.index(s.actions[j]),ticks,k+models]
        status=('Baseline ready. No proposal.' if not k else 'Step verified. Space runs one more. F10 stops.'
                if k<3 else 'Complete journal. Inspection only. F10 stops.')
        assert x==dict(kind='event',action='grant' if k else 'boot',active=int(k>0),arms=k+models,
              checks=2*models,k=k,frame=frame,manual=0,mode=0 if not k else 5 if k<3 else 6,
              models=models,paused=0,display=s.rows,state=s.text.hex(),media=digest(s.body),writes=s.writes(),status=status)
    check(0)
    binary=Path('build/'+('learned' if key=='w' else 'rule')+'89.bin').read_bytes()
    assert binary in image and sha256(binary).hexdigest()==pin and binary[offset-2:offset]==bytes([205,32])
    assert next(traces)==dict(kind='active',program=pin,code=ident,offset=offset,checks=2,
        table='531e96ae29cdb8562d571ee1bd06c1cb89dc14dfb9b891eee3ffe2dbf8b62d5f',status='Policy: '+name+'   BA rows: 0161')
    points=[]
    for k in range(1,4):
        check(k)
        points.append(digest(s.body))
        if renew and k==1:
            for action,active,mode,models,checks,paused,status in [
                ('pause',0,0,1,2,1,'PAUSED. Progress kept. No active policy or grant.'),
                ('proposal',0,1,2,3,1,'All 4096 checks passed. Y activates. Esc cancels.'),
                ('activate',1,0,2,4,1,'Learned policy active.'),
                ('ask-renew',1,7,2,4,1,'Resume this checked order? Y confirms. Esc stays locked.'),
                ('resume-renew',1,5,2,4,0,'Resume confirmed. Space grants one remaining report.')]:
                assert next(traces)==dict(kind='event',action=action,k=k,mode=mode,arms=k+models,models=models,
                    checks=checks,manual=0,active=active,paused=paused,status=status,frame=None,
                    display=s.rows,state=s.text.hex(),media=digest(s.body),writes=s.writes())
            assert next(traces)==dict(kind='renewed',code=16,state=s.text.hex(),
                table='531e96ae29cdb8562d571ee1bd06c1cb89dc14dfb9b891eee3ffe2dbf8b62d5f')
    points.append(digest(closed(s)))
    for role in (0,1):
        assert next(traces)==dict(kind='switch',case='sealed' if role else 'work',
            returns=1+role,tag=t,role=role,offer=0,debits=0,arms=0 if role else 4+int(renew),
            status='Accepted locally. No delivery. F10 stops.' if role else 'Complete journal. Inspection only. F10 stops.',
            total=[6,6,2*role,2*role,role],writes=[0,0,2,2,1] if role else [6,6,0,0,0],media=points[2+role])
    x=next(traces)
    z=x['screen']
    assert len(z)==25 and z[3]=='Already accepted. No further work. F10 stops.'
    assert z[5]=='Policy: original   BA rows: 0000' and z[16:21]==s.rows
    assert x==dict(kind='cold',screen=z,media=points[-1])
    answers.append((points,z))
assert next(traces)==dict(kind='equal',tag=t,paths=4,disks=5,bytes_per_point=5*1048576,points=4)
assert next(traces,None) is None and answers[0]==answers[1]==answers[2]==answers[3]
print('W, G, W then W, G then W: four paths, 12 reports, 80 disk digests, identical cold reviews.')
