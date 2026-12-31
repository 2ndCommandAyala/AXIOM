"""Separate expected schedule and media for the two permutations on the unchanged guest."""
from pathlib import Path
import sys,json,re
from hashlib import sha256
sys.path.insert(0,str(Path('workflows/window').resolve()))
from sources_audit99 import PIN,History,ACTIONS,SOURCES,POLICIES,TABLE,digest,combine,view
assert __debug__
assert sha256(Path('build/source99.img').read_bytes()).hexdigest()==PIN
rows=iter(map(json.loads,Path(sys.argv[1]).read_bytes().splitlines()))
assert next(rows)==dict(kind='begin',pin=PIN)
tags=set()
for source in 'WG':
    ident,offset,name,pin=POLICIES[source]
    for case,raw,base,chosen,veto in [
        ('before100','B00F A00V B01F','213','132',0),
        ('after100','A00V B00F B01F','123','123',2)]:
        x=next(rows)
        t=x['tag']
        assert t not in tags and re.fullmatch('[0-9A-F]{8}',t)
        tags.add(t)
        assert x==dict(kind='trial',tag=t,name=case,source=source)
        first=stamp=None
        for lane in range(2):
            key=case if lane else 'plain'+case
            SOURCES[key]='1141',raw
            s=History(t,key,chosen if lane else base,source+source.lower()*2 if lane else 'OOO')
            s.veto=lane*veto
            assert len(s.proposals)==1 and s.proposals[0][0]==(0 if not veto else 1)
            for k in range(4):
                if k==1 and lane:
                    assert next(rows)==dict(kind='active',code=ident,checks=2,offset=offset,program=pin,table=TABLE,
                        status='Policy: '+name+'   BA rows: 0161')
                row=next(rows)
                frame=None
                active=int(k>0 and lane)
                if k:
                    pos=s.grant()
                    e=s.events[pos]
                    ticks=row['frame'][4]
                    assert 0<ticks<=59659
                    frame=[pos,s.job[pos],int(e[1:3])+1+256*'VFCD'.index(e[-1]),ACTIONS.index(s.actions[pos]),ticks,k+lane]
                status='Baseline ready.' if not k else 'Complete journal.' if k==3 else 'Step verified.'
                assert row['status'].startswith(status)
                assert row==dict(kind='event',action='grant' if k else 'boot',active=active,arms=k+active,checks=active*2,k=k,
                    frame=frame,manual=0,mode=6 if k==3 else 5 if k else 0,models=active,paused=0,display=s.rows,state=s.text.hex(),
                    media=digest(combine(first,stamp,s.body)),writes=s.writes(),status=row['status'])
            assert s.text[131]==(1 if lane and not veto else 2)
            for role in (0,1):
                assert next(rows)==dict(kind='area',index=lane)
                x=next(rows)
                body=combine(first,stamp,s.sealed() if role else s.body)
                assert x['status'].startswith('Accepted locally.' if role else 'Complete journal.')
                assert x==dict(kind='switch',case='accepted' if role else 'work',role=role,tag=t,arms=0 if role else 3+lane,
                    debits=0,offer=0,media=digest(body),returns=lane*2+role+1,writes=[0,0,2,2,1] if role else [6,6,0,0,0],
                    total=[6*(1+lane)]*2+[2*(lane+role)]*2+[lane+role],status=x['status'])
            if not lane:a,first,stamp=s,body,s.stamp()
        z,result=view(a,s)
        assert result==('equal' if veto else 'lower')
        assert next(rows)==dict(kind='view',screen=z,media=digest(body),total=[12,12,4,4,2])
        print(source,case,'release',a.text[131],s.text[131],'veto',veto)
assert next(rows)==dict(kind='end') and next(rows,None) is None
