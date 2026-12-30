"""Separate scorer. Review actual frame order, visibility, media and SQLite semantics."""
import json,re,sys
from collections import Counter
from hashlib import sha256
from pathlib import Path
from statistics import median
sys.path.insert(0,str(Path(__file__).resolve().parent))
from draw87 import W,features,infer,CONTROLS,generate,STRATA
from record88 import files,digest,CASES
from reference80 import observe,monitor

assert __debug__
PIN='ef030fe67615903d1f148a850de9c6c9c78e85921b388149362cf21469d6bd61'
WPIN='531e96ae29cdb8562d571ee1bd06c1cb89dc14dfb9b891eee3ffe2dbf8b62d5f'
PINS={'build/triage.so':'14faa42856582617ebded4cef7ff473ab9dc8b951ef541f3de2a5aaa89811c95',
      'workflows/triage/triage.py':'198b97b300c50db61f343171bb23c2bb36361ec11a43d9109f37a94956bace88',
      'workflows/triage/shift76_reference.py':'1b503bb53264661b71bd119d68c11e7b48417ea9461d1a3c3c43d508fe20a8cb',
      'workflows/window/reference80.py':'69a427ec8b4d1f3063d8473fbbbaf14b1678a3d3aaf12df97d8c4d48d9094af0'}
ACTIONS=monitor.ACTIONS+('refuse',)
LEVELS=monitor.SIGNALS[:3]+('unknown',)


def prefix(order):
    return [max(order.index(j)+1 for j in range(i+1)) for i in range(len(order))]


def check_run(rows,idx,tag,name,row,raw,phase,truth):
    answers,proposals,jobs,count=truth
    events=raw.split()
    case=name+'/'+phase
    n=len(events)
    a,b,da,db=map(int,row)
    queue=['AB'.index(e[0]) for e in events]
    due=[(da,db)[j] for j in queue]
    ab=sorted(range(n),key=queue.__getitem__)
    ba=ab[queue.count(0):]+ab[:queue.count(0)]
    requested=int(phase=='w' and infer(W,features(a,b,da,db)))
    veto=next((k for k,(orig,alt,d) in enumerate(zip(prefix(ab),prefix(ba),due),1)
               if requested and (max(0,alt-d)>max(0,orig-d) or
                   (events[k-1][3]=='C' and alt>orig))),0)
    expected=ba if requested and not veto else ab
    if phase=='w':
        for i,e in enumerate(events):
            if e[-1]=='C':assert prefix(expected)[i]<=prefix(ab)[i],(case,i,'critical')
    intake=next(rows)
    us=intake['policy_us']
    model=int(phase!='ab')
    assert type(us)==int and (us>0 if model else us==0)
    text=row+'0'+''.join(str(j)+e[1:3]+str('VFCD'.index(e[3])) for j,e in zip(queue,events))
    assert intake==dict(kind='intake',case=case,tag=tag,activated=model,text=text,
                        policy_us=us,table=WPIN if phase=='w' else sha256(bytes(1024)).hexdigest())
    order=[]
    timings=[]
    wire='w' if phase=='w' else ''
    for k,pos in enumerate(expected,1):
        frame=next(rows)
        e=events[pos]
        param=1+int(e[1:3])+256*'VFCD'.index(e[3])
        tick=frame['frame'][-1]
        ns=frame['us']
        assert 0<tick<=59659 and type(ns)==int and ns>0
        timings.append(ns)
        s=bytes.fromhex(frame['state'])
        assert frame==dict(kind='grant',case=case,k=k,writes=4*k,state=s.hex(),us=ns,
            frame=[pos,queue[pos],param,32,ACTIONS.index(answers[pos]),1,0,k+model,tick]),(case,k,e,answers[pos])
        order.append(frame['frame'][0])
        assert files(tag,name,wire,k)[1]==s,(case,k,'state')
        front=next((i for i in range(n) if i not in order),n)
        assert (s[3],s[4],s[6],s[24],s[25])==(front,k,pos,veto,requested)
        slots=[s[32+8*i:40+8*i] for i in range(n)]
        for i,slot in enumerate(slots):
            assert slot[4]==(order.index(i)+1 if i in order else 0)
            assert slot[5]==(max(order.index(p)+1 for p in range(i+1)) if i<front else 0)
        offered=[(p,item) for p,item in proposals if p<front]
        assert len(offered)==s[23],(case,k,'notice count')
        for j,(p,item) in enumerate(offered):
            who,run,code,t=s[128+4*j:132+4*j]
            assert ('AB'[who],run,ACTIONS[code])==item and t==slots[p][5],(case,k,p)
    assert [ACTIONS[v[3]-1] for v in slots]==list(answers) and sum(v[6] for v in slots)==count
    assert {j:[s[8+i]-1,LEVELS[s[10+i]]] for i,j in enumerate('AB')}==jobs,(case,'jobs')
    finish=[max(order.index(i)+1 for i in range(n) if queue[i]==j) for j in range(2)]
    assert list(s[16:18])==finish
    releases=prefix(order)
    assert releases==[v[5] for v in slots]
    for j,e in enumerate(events):
        if e[-1]=='C':assert releases[j]<=prefix(ab)[j],(case,j,'critical time')
    total=[0]*4
    pairs=[digest(files(tag,name,wire,0)[0]),digest(files(tag,name,wire)[0]),
           digest(files(tag,name,wire,progress=4)[0])]
    pairs.append(pairs[2])
    for r,(action,initial,final,delta) in enumerate((
          ('dispatch','Baseline ready.','Complete journal.',[2*n,2*n,0,0]),
          ('review','Verified shift.','Accepted locally.',[0,0,2,2]),
          ('duplicate','Already accepted.','Already accepted.',[0]*4))):
        visit=next(rows)
        total=[i+j for i,j in zip(total,delta)]
        reset=r<2
        duration=visit['transition']['us']
        assert (duration>0 if reset else duration==0) and visit['final'].startswith(final)
        event=dict(guest=True,reason='guest-reset')
        transition=dict(events=[event,event] if reset else [],us=duration,
                        firmware='resume/hard/floppy' if reset else 'halt')
        assert visit==dict(kind='visit',case=case+'/'+action,tag=tag,role=int(r!=0),
            id=idx*3+r+1,initial=initial,final=visit['final'],writes=delta,total=total,
            arms=0 if r else n+model,models=0 if r else model,mode=6,frames=[] if r else order,
            state=s.hex(),before=pairs[r],after=pairs[r+1],same_process=True,same_files=True,
            returns=min(2,r+1),action='f8' if reset else 'stop',transition=transition),case
    indices=[i for i,_ in proposals]
    out=dict(request=requested,veto=veto,order=order,policy_us=us,times=timings)
    for label,times,deadlines in (('queue',finish,[da,db]),('report',releases,due),
           ('notice',[releases[i] for i in indices],[due[i] for i in indices])):
        out[label]=(times,[max(0,x-y) for x,y in zip(times,deadlines)])
    out['late_open']=[i for i in indices if answers[i]=='open' and releases[i]>due[i]]
    return out


def compare(pairs):
    stats=Counter()
    stats['shifts']=len(pairs)
    for name,answers,left,right in pairs:
        stats['requests']+=right['request']
        stats['changed']+=int(left['order']!=right['order'])
        stats['vetoes']+=bool(right['veto'])
        stats.update(answers)
        for field in ('queue','report','notice'):
            before,ab=left[field]
            after,w=right[field]
            stats[field+'s']+=len(before)
            assert len(before)==len(after)==len(ab)==len(w)
            for i,(a,b) in enumerate(zip(ab,w)):
                assert b<=a,(name,field,i,a,b)
            for tag,loss in (('ab',ab),('w',w)):
                stats[field+'_loss_'+tag]+=sum(loss)
                stats[field+'_late_'+tag]+=sum(n>0 for n in loss)
            for i,(a,b) in enumerate(zip(before,after)):
                stats[field+'_later']+=int(b>a)
                stats[field+'_earlier']+=int(b<a)
                stats[field+'_max_delay']=max(stats[field+'_max_delay'],b-a)
                assert b<=a or not w[i]
        for tag,arm in (('ab',left),('w',right)):
            stats['late_open_'+tag]+=len(arm['late_open'])
    stats['utility']=bool(stats['changed'] and stats['notice_loss_w']<stats['notice_loss_ab'])
    stats['median_approval_us']=median(w['policy_us'] for _,_,_,w in pairs)
    for tag,k in (('ab',2),('w',3)):
        stats['median_observed_grant_us_'+tag]=median(t for pair in pairs for t in pair[k]['times'])
    return dict(sorted(stats.items()))


def audit(path,controls=False):
    for file,pin in PINS.items():assert sha256(Path(file).read_bytes()).hexdigest()==pin
    step=monitor.load_policy()
    rows=iter(map(json.loads,Path(path).read_text().splitlines()))
    first=next(rows)
    data,tags=first['inputs'],first['tags']
    assert first==dict(kind='start',pin=PIN,tags=tags,inputs=data)
    assert data==(dict(shifts=[]) if controls else generate(data['seed']))
    assert len(tags)==len(set(tags))==(5 if controls else 69)
    assert all(re.fullmatch('[A-F0-9]{8}',s) for s in tags)
    idx=0
    scores={key:[] for key in STRATA}
    for i,(name,row,raw) in enumerate(list(CONTROLS)+data['shifts']):
        CASES[name]=row,raw,'w'
        truth=observe(step,raw.split())
        arms={}
        phases=('restore',) if name=='restore' else (('ab','w') if i<3 or (i-3)%2==0 else ('w','ab'))
        for phase in phases:
            arms[phase]=check_run(rows,idx,tags[idx],name,row,raw,phase,truth)
            idx+=1
        if name=='gain':
            gain=arms['ab']
            assert compare([(name,truth[0],gain,arms['w'])])['utility']
        elif name=='veto':
            assert arms['w']['veto']==2 and arms['w']['order']==arms['ab']['order']
        elif name=='restore':
            for k in ('order','queue','report','notice','request'):
                assert arms['restore'][k]==gain[k]
        else:
            scores[name[:-2]].append((name,truth[0],arms['ab'],arms['w']))
    assert list(rows)==[dict(kind='passed',sessions=idx,visits=idx*3)]
    print('verified',idx,'sessions,',idx*3,'visits; gain, veto, restore and F10 controls passed')
    if not controls:
        for key,pairs in scores.items():
            assert len(pairs)==16
            print(key,json.dumps(compare(pairs),sort_keys=True))
            for name,answers,ab,w in pairs:
                print(name,'AB/W late opening positions (zero-based):',ab['late_open'],w['late_open'])


if __name__=='__main__':
    assert len(sys.argv)==2 or sys.argv[2:]==['controls']
    audit(sys.argv[1],len(sys.argv)==3)
