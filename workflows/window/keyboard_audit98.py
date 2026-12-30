"""Independently score the two executed schedules, not inferred proposer identity."""
from pathlib import Path
import json,sys
sys.path.insert(0,str(Path('workflows/window').resolve()))
from audit94 import SOURCES,ACTIONS
from audit97 import Shift,field,closed,combine,digest
from audit98 import PIN,screen,plan
from hashlib import sha256
assert __debug__
assert sha256(Path('build/history98.img').read_bytes()).hexdigest()==PIN
SOURCES['tie98']='1142','A00D B01F B02V A03D'
rows=iter(map(json.loads,Path(sys.argv[1]).read_text().splitlines()))
start=next(rows)
t=start['tag']
assert start==dict(kind='tie',pin=PIN,tag=t)
first=stamp=None
turns=0
for lane,order in enumerate(['2143','2314']):
    s=Shift(t,'tie98',order)
    def step(action,active,paused,mode,models,checks):
        row=next(rows)
        if action=='grant':
            pos=s.grant()
            f=row['frame']
            e=s.events[pos]
            assert 0<f[4]<=59659
            assert f==[pos,s.job[pos],int(e[1:3])+1+256*'VFCD'.index(e[-1]),ACTIONS.index(s.actions[pos]),f[4],s.k+models]
        else:assert row['frame'] is None
        assert row['kind']=='event' and row['action']==action and row['k']==s.k
        assert row['state']==s.text.hex() and row['display']==s.rows
        assert row['media']==digest(combine(first,stamp,s.body)) and row['writes']==s.writes()
        assert [row[k] for k in ['active','paused','mode','models','checks','arms','manual']]==[active,paused,mode,models,checks,s.k+models,s.manual]
    step('boot',0,0,0,0,0)
    step('proposal',0,0,1,1,1)
    step('activate',1,0,0,1,2)
    step('grant',1,0,5,1,2)
    step('pause',0,1,0,1,2)
    if lane:
        step('proposal',0,1,1,2,3)
        step('activate',1,1,0,2,4)
    choice='renew' if lane else 'manual'
    step('ask-'+choice,lane,1,7 if lane else 8,1+lane,2+2*lane)
    s.manual=1-lane
    step('resume-'+choice,lane,0,5,1+lane,2+2*lane)
    for i in range(2,5):step('grant',lane,0,6 if i==4 else 5,1+lane,2+2*lane)
    for role,body in enumerate((s.body,closed(s))):
        assert next(rows)==dict(kind='area',index=lane)
        x=next(rows)
        turns+=1
        assert x['kind']=='switch' and x['role']==role and x['tag']==t and x['returns']==turns
        assert x['writes']==([0,0,2,2,1] if role else [8,8,0,0,0])
        assert x['total']==[8*(lane+1)]*2+[2*(lane+role)]*2+[lane+role]
        assert x['media']==digest(combine(first,stamp,body))
    if not lane:first,stamp=closed(s),field(s)
    losses=[max(0,s.text[37+8*i]-s.row[2+s.job[i]]) for i,_ in s.proposals]
    assert losses==([1,1] if lane else [0,2])
    print(order,'late',sum(x>0 for x in losses),'total',sum(losses))
z,verdict=screen(plan(t,'tie-manual'),plan(t,'tie-renew'))
assert verdict=='equal'
hashes=digest(combine(first,stamp,closed(s)))
totals=[16,16,4,4,2]
assert next(rows)==dict(kind='result',total=totals,media=hashes,screen=z)
assert next(rows)==dict(kind='area',index=1)
assert next(rows)==dict(kind='switch',tag=t,role=1,case='compared',status=z[3],offer=0,debits=0,
                       arms=0,writes=[0]*5,total=totals,returns=5,media=hashes)
assert next(rows)==dict(kind='end',total=totals,returns=5,media=hashes)
assert next(rows,None) is None
print('One process, five resets, two acceptances, eight reports. Comparison: zero arms or writes.')
