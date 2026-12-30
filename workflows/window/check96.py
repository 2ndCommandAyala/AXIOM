"""Check the two fixed-attachment preflights without importing the emulator driver."""
from pathlib import Path
from hashlib import sha256
import sys,json,re
sys.path.insert(0,str(Path('workflows/window').resolve()))
from audit95 import Shift,PLAN,PIN,expected,digest,ACTIONS

assert __debug__
assert sha256(Path('build/run95.img').read_bytes()).hexdigest()==PIN
a=[json.loads(x) for x in Path(sys.argv[1]).read_text().splitlines()]
assert len(a)==40 and a[0]['tag']!=a[20]['tag']
for start in (0,20):
    rows=a[start:start+20]
    t=rows[0]['tag']
    assert re.fullmatch('[0-9A-F]{8}',t)
    assert rows[0]==dict(kind='begin96',tag=t,pin=PIN)
    s=Shift(t,*PLAN['compat'])
    for i,k,action in ((1,0,'boot'),(2,1,'grant'),(4,5,None),(7,5,'boot'),
                       (8,5,'ask-plain'),(9,5,'resume-plain'),(10,6,'grant'),
                       (11,7,'grant'),(12,8,'grant')):
        if i==7:s.reset()
        x=rows[i]
        if action:
            assert x['kind']=='event' and x['action']==action
            frames=[x['frame']] if x['frame'] else []
        else:
            assert x['kind']=='run' and x['key']=='y' and x['spent']==4
            frames=x['frames']
        for f in frames:
            j=s.grant()
            e=s.events[j]
            assert 0<f[4]<=59659
            assert f==[j,s.job[j],int(e[1:3])+1+256*'VFCD'.index(e[-1]),
                       ACTIONS.index(s.actions[j]),f[4],s.arms]
        assert x['k']==s.k==k and not x['active'] and not x['paused']
        assert x['arms']==s.arms and x['writes']==s.writes() and not x['checks']
        assert x['state']==s.text.hex() and x['media']==digest(s.body) and x['display']==s.rows
    for i,k,n in ((3,1,4),(5,5,3)):
        x=rows[i]
        assert x['kind']=='offer' and x['k']==k and x['count']==n
        assert x['media']==digest(expected(t,k=k)[0])
    total=[0]*5
    for j,(i,case,role,k,z,arms,offer,spent,writes) in enumerate((
        (6,'pending-run',0,5,0,5,3,4,[10,10,0,0,0]),
        (13,'complete',0,8,0,3,0,0,[6,6,0,0,0]),
        (16,'inspection',0,8,0,2,0,0,[0]*5),
        (17,'pending-review',1,8,0,0,0,0,[0]*5),
        (18,'accepted',1,8,5,0,0,0,[0,0,2,2,1])),1):
        total=[v+w for v,w in zip(total,writes,strict=True)]
        x=rows[i]
        assert x['status'].startswith(('Run 3','Complete journal.','Checked detail.',
                                       'Reserve then accept','Accepted locally.')[j-1])
        assert x==dict(kind='reset96',tag=t,case=case,role=role,status=x['status'],offer=offer,
                       debits=spent,arms=arms,writes=writes,total=total,returns=j,
                       media=digest(expected(t,k=k,step=z)[0]))
    for j,job in enumerate('AB'):
        x=rows[14+j]
        events=[e for e in s.events if e[0]==job]
        data=bytes([len(events),sum(item[0]==job for _,item in s.proposals),
                    sum(e[-1]=='C' for e in events),int(events[-1][1:3])])
        assert 0<x['ticks']<=59659 and x==dict(kind='demand',job=j,arm=j+1,
            value=int.from_bytes(data,'little'),ticks=x['ticks'],count=len(events),
            answer='Detail (hex) job reports notices critical last: '+job+' '+data.hex(' ').upper()+' demand')
    assert rows[19]==dict(kind='closed96',tag=t,returns=5,writes=total,
                        media=digest(expected(t,k=8,step=5)[0]))
print('Two fixed-attachment preflights: 16 workers, 4 summaries, 10 guest restarts, 2 local acceptances.')

menu=[json.loads(x) for x in Path(sys.argv[2]).read_text().splitlines()]
assert len(menu)==36
labels=set()
for i,n in enumerate([5,10,15]*2):
    case,boot,first,offer,entered,closed=menu[6*i:6*i+6]
    t=case['tag']
    assert t not in labels and re.fullmatch('[0-9A-F]{8}',t)
    labels.add(t)
    assert case==dict(kind='case',case='menu',name='compat',tag=t)
    assert boot['media']==digest(expected(t,k=0)[0])
    assert first['k']==1 and first['media']==digest(expected(t,k=1)[0])
    assert offer['count']==4 and offer['media']==first['media']
    a,b,c=entered['counts']
    assert n<=a<=b<20 and c==20
    assert 'F9 menu' in entered['legend'] and entered['status'].startswith('Step verified.')
    assert entered==dict(kind='menu96',tag=t,pin=PIN,threshold=n,counts=[a,b,c],
        legend=entered['legend'],status=entered['status'],menu=False,
        media=digest(expected(t,k=5)[0]),writes=[10,10,0,0,0])
    assert closed==dict(kind='halt',key='f10',receipt=[32,5,20,
        'Work saved. Inspect the journal on restart.',0,0])
print('Six F9 submissions before budget exhaustion: no menu, 20 verified sectors each.')
