"""Score recorded evidence, never feed answers or authority back into a guest."""
from hashlib import sha256
from itertools import product
from pathlib import Path
from statistics import median
import json,re,sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from audit88 import (PINS,WPIN,monitor,observe,CASES,files,digest,check_run,compare)
from equiv89 import direct

assert __debug__
PIN='875901aafa1b1672397f4c0e9e5c2609d45a92e6eaac389cf97699d38044bbc3'
EMPTY=bytes(1024)
RULE=bytes(direct(*r) for r in product(range(1,5),range(1,5),range(1,9),range(1,9)))
assert sha256(RULE).hexdigest()==WPIN and sum(RULE)==161
DRAW=Path(__file__).resolve().parents[2]/'evidence/rehearsal/inputs88.json'
assert sha256(DRAW.read_bytes()).hexdigest()=='6aa96cc1340b753b5d35343ed3e33bfaf222a39f64e994adf7b22624c7493a6e'


def check_table(s,expected):
    assert re.fullmatch('[a-f0-9]{256}',s)
    bits=bytes((b>>i)&1 for b in bytes.fromhex(s) for i in range(8))
    assert bits==expected


def advice(rows,case,p,incumbent=False,fault=0,cancel=False):
    v=next(rows)
    offered=not (incumbent or fault)
    approve=offered and not cancel
    check_table(v['staged'],RULE if offered else EMPTY)
    check_table(v['installed'],RULE if incumbent or approve else EMPTY)
    assert type(v['elapsed'])==int and v['elapsed']>0
    assert type(v['ticks'])==int and 0<=v['ticks']<65536
    if fault!=4:assert 0<v['ticks']<=59659
    assert v==dict(kind='advice',case=case,source=p,fault=fault,cancel=cancel,
        code={'w':16,'g':8}[p],length=None if fault==4 else 1024-int(fault==3),
        vector=40 if fault==4 else 32,ip=8 if fault==4 else {'w':133,'g':207}[p],
        reason=[1027 if incumbent else 0,1023,1026,0,0][fault],
        counts=[1,1,int(fault<3)+int(approve)],prior=WPIN if incumbent else sha256(EMPTY).hexdigest(),
        ticks=v['ticks'],elapsed=v['elapsed'],staged=v['staged'],installed=v['installed'])
    return v['ticks']


def tags_of(head,count):
    tags=head['tags']
    assert len(tags)==len(set(tags))==count
    assert all(re.fullmatch('[A-F0-9]{8}',tag) for tag in tags)
    return tags


def authority(path):
    rows=iter(map(json.loads,Path(path).read_text().splitlines()))
    head=next(rows)
    tags=tags_of(head,4)
    assert head==dict(kind='start',pin=PIN,tags=tags)
    CASES['gain']='1141','B00C A09F','w'
    count=0
    for i,tag in enumerate(tags):
        p,other=('w','g') if i%2==0 else ('g','w')
        blank=files(tag,'gain','w',0)[0]
        part,h=files(tag,'gain','w',1)
        full,s=files(tag,'gain','w')
        sealed=files(tag,'gain','w',progress=4)[0]
        if i<2:
            case='authority/'+p
            advice(rows,case,p,cancel=True)
            advice(rows,case,p)
            for fault in range(5):advice(rows,case,other,True,fault)
            visits=[(case,0,'Baseline ready.','Original policy restored.',7,[],bytes(168),blank,0,[0]*4)]
        else:
            case='restart/'+p
            visits=[(case+'/first',0,'Baseline ready.','Step verified.',1,[0],h,part,5,[2,2,0,0]),
                    (case+'/resume',0,'LOCKED.','Complete journal.',1,[1],s,full,6,[2,2,0,0]),
                    (case+'/review',1,'Verified shift.','Accepted locally.',0,[],s,sealed,6,[0,0,2,2]),
                    (case+'/sealed',2,'Sealed copies.','Sealed copies.',0,[],s,sealed,6,[0]*4)]
        total=[0]*4
        before=blank
        for j,(name,role,start,end,models,frames,state,after,mode,writes) in enumerate(visits):
            if i>=2 and j<2:advice(rows,case,(p,other)[j])
            v=next(rows)
            count+=1
            reset=j+1<len(visits)
            total=[a+b for a,b in zip(total,writes)]
            assert v['final'].startswith(end)
            us=v['transition']['us']
            assert us>0 if reset else us==0
            event=dict(guest=True,reason='guest-reset')
            transition=dict(events=[event,event] if reset else [],us=us,
                            firmware='resume/hard/floppy' if reset else 'halt')
            assert v==dict(kind='visit',id=count,case=name,tag=tag,role=role,
                initial=start,final=v['final'],models=models,arms=models+len(frames),
                frames=frames,mode=mode,state=state.hex(),writes=writes,total=total,
                before=digest(before),after=digest(after),same_process=True,same_files=True,
                returns=j+int(reset),action='f8' if reset else 'stop',transition=transition)
            before=after
    assert count==10 and list(rows)==[dict(kind='passed',visits=count)]
    print('10 visits: cancel, equivalent replacement, eight faults, restore, two restarts and F10')
    return set(tags)


def run(rows,index,tag,name,row,raw,phase,truth):
    case=name+'/'+phase
    tick=advice(rows,case,phase[-1]) if phase!='ab' else None
    # Validate source names before projecting onto the unchanged two-order
    # checker. The journal contains the order request, not its origin.
    wire='ab' if phase=='ab' else 'restore' if phase.startswith('restore-') else 'w'
    logged=[next(rows) for _ in range(len(raw.split())+4)]
    assert [v['case'] for v in logged]==[case]*(len(logged)-3)+[
        case+'/'+x for x in ('dispatch','review','duplicate')]
    view=iter(dict(v,case=name+'/'+wire+v['case'][len(case):]) for v in logged)
    score=check_run(view,index,tag,name,row,raw,wire,truth)
    assert not list(view)
    return score,tick


def audit(path,controls=False,exclude=()):
    for file,pin in PINS.items():assert sha256(Path(file).read_bytes()).hexdigest()==pin
    step=monitor.load_policy()
    rows=iter(map(json.loads,Path(path).read_text().splitlines()))
    head=next(rows)
    tags=tags_of(head,8 if controls else 104)
    assert set(tags).isdisjoint(exclude)
    data=dict(shifts=[]) if controls else json.loads(DRAW.read_bytes())
    assert head==dict(kind='start',pin=PIN,tags=tags,inputs=data)
    idx=0
    pairs={'all':[],'requested':[]}
    timing={'w':[],'g':[]}
    checks=[('gain','1141','B00C A09F'),('critical','1141','A09C B00C'),
            ('restore','1141','B00C A09F')]
    for i,(name,row,raw) in enumerate(checks+data['shifts']):
        CASES[name]=row,raw,'w'
        truth=observe(step,raw.split())
        arms={}
        phases=['ab','w','g']
        if name=='restore':phases=['restore-w','restore-g']
        elif i>=3:
            k=(i-3)%6
            phases=phases[k//2:]+phases[:k//2]
            if k%2:phases.reverse()
        for phase in phases:
            arms[phase],tick=run(rows,idx,tags[idx],name,row,raw,phase,truth)
            idx+=1
            if i>=3 and tick is not None:timing[phase].append(tick)
        for field in ('order','queue','report','notice','request','veto','late_open'):
            if name=='restore':
                assert arms['restore-w'][field]==arms['restore-g'][field]==gain[field]
            else:assert arms['w'][field]==arms['g'][field],(name,field)
        if name=='gain':
            gain=arms['ab']
            assert compare([(name,truth[0],gain,arms['w'])])['utility']
        elif name=='critical':
            assert arms['w']['veto']==1 and arms['w']['order']==arms['ab']['order']
        elif i>=3:pairs[name[:-2]].append((name,truth[0],arms['ab'],arms['w']))
    assert idx==len(tags) and list(rows)==[dict(kind='passed',sessions=idx,visits=idx*3)]
    print('verified',idx,'guest sessions,',idx*3,'visits')
    if controls:return
    for cohort,items in pairs.items():
        assert len(items)==16
        stats={k:v for k,v in compare(items).items() if not k.startswith('median')}
        print(cohort,json.dumps(stats,sort_keys=True))
    for p,t in timing.items():
        assert len(t)==32
        print(p,'PIT ticks min/median/max',min(t),median(t),max(t))


if __name__=='__main__':
    if len(sys.argv)!=3 or sys.flags.optimize:sys.exit('usage: audit89.py AUTHORITY LOG')
    audit(sys.argv[2],exclude=authority(sys.argv[1]))
