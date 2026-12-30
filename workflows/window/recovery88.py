"""Recount recovery and compatibility controls using the recorded file digests."""
from pathlib import Path
import sys,json,re
sys.path.insert(0,str(Path(__file__).resolve().parent))
from audit88 import PIN,CASES,files,digest,check_run,observe,monitor,PINS,sha256
from record83 import files as legacy

assert __debug__
SAMPLES=[
    ('critical','1141','A09C B00C',1,0),
    ('conflict','2151','A03V A03C B00F',2,0),
    ('stale','2151','A03V A02C B00F',2,0),
    ('repeat','2151','A03C A03C B00F',1,0),
    ('both','1141','A09C B00C B01V',1,2),
    ('preserved','1141','A09F B00C',0,0),
    ('protected','3386','B62F A55F A56V B62F A57C B63F B66D A58F',5,0),
]


def audit(path):
    for p,pin in PINS.items():assert sha256(Path(p).read_bytes()).hexdigest()==pin
    step=monitor.load_policy()
    rows=iter(map(json.loads,Path(path).read_text().splitlines()))
    start=next(rows)
    tags=start['tags']
    assert start==dict(kind='start',pin=PIN,tags=tags) and len(tags)==len(set(tags))==8
    assert all(re.fullmatch('[0-9A-F]{8}',t) for t in tags)
    for i,(name,row,raw,new,old) in enumerate(SAMPLES):
        CASES[name]=row,raw,'w'
        truth=observe(step,raw.split())
        result=check_run(rows,i,tags[i],name,row,raw,'w',truth)
        assert result['veto']==new and legacy(tags[i],name,'w')[1][24]==old
    index=21
    returns=0
    total=[0]*4
    def check(label,role,status,body,state,stop=False,after=None,writes=(0,0,0,0),frames=(),models=0):
        nonlocal index,returns,total
        index+=1
        r=next(rows)
        total=[a+b for a,b in zip(total,writes)]
        returns+=int(not stop)
        ev=dict(guest=True,reason='guest-reset')
        t=r['transition']['us']
        assert (t==0 if stop else t>0) and r['final']
        assert r==dict(kind='visit',id=index,tag=tag,case=label,role=role,initial=status,
            final=r['final'],mode=r['mode'],arms=len(frames)+models,models=models,
            frames=list(frames),before=digest(body),after=digest(after or body),state=state.hex(),
            writes=list(writes),total=total,returns=returns,action='stop' if stop else 'f8',
            same_files=True,same_process=True,transition=dict(us=t,events=[] if stop else [ev,ev],
            firmware='halt' if stop else 'resume/hard/floppy')),label
        if stop:
            returns=0
            total=[0]*4
    for i in (0,4,6):
        tag=tags[i]
        name=SAMPLES[i][0]
        for n in range(-1,5):
            body=legacy(tag,name,'w',1)[0] if n<0 else legacy(tag,name,'w',progress=n)[0]
            label='incomplete' if n<0 else 'prior'+str(n)
            for role in range(3):
                check(name+'/'+label+'/'+str(role),role,'MEDIA REFUSED.',body,bytes(168),stop=role==2)
    tag=tags[-1]
    name='preserved'
    a=legacy(tag,name,'w',0)[0]
    b,h=legacy(tag,name,'w',1)
    c,s=legacy(tag,name,'w')
    z=legacy(tag,name,'w',progress=4)[0]
    assert not h[3] and h[4]==1
    check('hidden',0,'Baseline ready.',a,h,after=b,writes=(2,2,0,0),frames=(1,),models=1)
    check('locked',0,'LOCKED.',b,s,after=c,writes=(2,2,0,0),frames=(0,),models=1)
    check('resumed-review',1,'Verified shift.',c,s,after=z,writes=(0,0,2,2))
    check('resumed-sealed',2,'Sealed copies.',z,s,stop=True)
    for n in range(1,4):
        p=legacy(tag,name,'w',progress=n)[0]
        check('repair/'+str(n),2,'Partial review.',p,s,after=z,writes=(0,0,2-(n+1)//2,2-n//2))
        check('sealed/'+str(n),1,'Already accepted.',z,s,stop=True)
    assert index==85 and list(rows)==[dict(kind='passed',visits=85)]
    print('85 visits: 7 control shifts, 54 no-write refusals, hidden work resumed, 3 compatible repairs')


if __name__=='__main__':audit(sys.argv[1])
