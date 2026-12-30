"""Offline verifier and prospective scorer. There is no verdict input to QEMU."""
from collections import Counter
from hashlib import sha256
from itertools import product
from pathlib import Path
import json,re,sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from record88 import files,digest,CASES
from pilot90 import train,majority,streams

assert __debug__
PIN='a1c0d37740f2ad57c31a029fd7f86493a1d08a85b946e64a2284256882c537b9'
FIT=bytes(train())
assert sha256(FIT).hexdigest()=='368c95d2cfd2d5fbb0bd3064361fe85c42ca92a6b3c1836c3c84f34789d8055d'
NAMES=('demand','repeat','opposite','transition','learned')
POP=(('persistent',85,10),('drift',75,30),('independent',50,10))
ZERO=[0]*4
LINE='Detail (hex) job reports notices critical last: '
# Construct all expected views before opening any observations. Compare
# the SQLite monitor's exact proposal sequence and decisions with the
# reconstructed state as well as querying its per-job notice totals.
from audit88 import monitor,observe,PINS,ACTIONS


def reference():
    for path,pin in PINS.items():assert sha256(Path(path).read_bytes()).hexdigest()==pin
    step=monitor.load_policy()
    table={}
    for k in ('compat','stale','full'):
        raw=CASES[k][1].split()
        actions,notices,jobs,admitted=observe(step,raw)
        state=files('00000000',k,'')[1]
        assert state[0]==2 and state[2]==len(raw) and state[23]==len(notices)
        assert sum(state[38:32+8*len(raw):8])==admitted
        slots=[state[i:i+8] for i in range(32,32+8*len(raw),8)]
        for e,s,action in zip(raw,slots,actions,strict=True):
            assert s[:4]==bytes(['AB'.index(e[0]),int(e[1:3]),'VFCD'.index(e[3]),ACTIONS.index(action)+1])
        for i,(pos,(job,seq,action)) in enumerate(notices):
            assert state[128+4*i:132+4*i]==bytes(['AB'.index(job),seq,ACTIONS.index(action),slots[pos][5]])
        for j,job in enumerate('AB'):
            inputs=[x for x in raw if x[0]==job]
            count=sum(t[0]==job for _,t in notices)
            assert count==sum(s[0]==j and 4<=s[3]<=7 for s in slots)
            table[k,j]=bytes([len(inputs),count,sum(e[3]=='C' for e in inputs),int(inputs[-1][1:3])])
    return table


VIEWS=reference()


def view(name,j):
    return VIEWS[name,j]


def line(name,j,path):
    return LINE+'AB'[j]+' '+view(name,j).hex(' ').upper()+' '+path


def frame(f,role,arm,arg,ip,result,vector=32):
    assert len(f)==8 and all(type(x)==int for x in f)
    assert f[:6]==[role,arm,arg,vector,ip,result],f
    assert 0<=f[7]<=65535 and f[6] in (0,1)
    if vector==32:assert not f[6] and 0<f[7]<=59659


def worker(f,name,j,role,arm,wrong=False):
    value=view(name,j)
    frame(f,role,arm,value[0],61 if wrong else 58,int.from_bytes(value,'little')^int(wrong))


def prepare(rows,name,h,p,base):
    if not p:
        assert rows==[]
        return None
    pred=[None,h&1,1-(h&1),majority(h),FIT[h]][p]
    assert len(rows)==2
    frame(rows[0],3,base+1,h,[0,7,9,35,12][p],pred)
    worker(rows[1],name,pred,4,base+2)
    return pred


def path(rows,name,h,p,j,base):
    r=next(rows)
    before,after=r['before'],r['after']
    predicted=prepare(before,name,h,p,base)
    assert before==after[:len(before)]
    hit=predicted==j
    if not hit:worker(after[-1],name,j,5,base+len(before)+1)
    assert len(after)==len(before)+int(not hit)
    result=line(name,j,'hit' if hit else 'miss' if p else 'demand')
    assert r==dict(kind='path',h=h,policy=p,request=j,before=before,after=after,answer=result)
    return tuple(f[0] for f in after)


def controls(rows):
    assert next(rows)==dict(kind='cancel',count=2,arms=0)
    n=0
    for p in range(5,10):
        r=next(rows)
        fs=r['frames']
        vec={6:40,7:6}.get(p,32)
        frame(fs[0],3,n+1,10,7 if vec==32 else 0,2 if p==5 else 0,vec)
        if p>=8:worker(fs[1],'compat',0,4,n+2,p==8)
        assert len(fs)==1+int(p>=8)
        n+=len(fs)
        assert r==dict(kind='refusal',mode=p,frames=fs,arms=n)
    r=next(rows)
    prepare(r['withdrawn'],'compat',11,4,7)
    f,=r['demand']
    worker(f,'compat',0,5,10)
    assert r==dict(kind='rollback',withdrawn=r['withdrawn'],demand=[f],
                   answer=line('compat',0,'demand'),arms=10)
    r=next(rows)
    assert set(r)=={'kind','frames'} and r['kind']=='pending'
    prepare(r['frames'],'compat',9,4,10)


def audit(file,smoke=False):
    rows=iter(map(json.loads,Path(file).read_text().splitlines()))
    header=next(rows)
    tags=header['tags']
    assert header==dict(kind='start',pin=PIN,tags=tags,smoke=smoke,fit=FIT.hex())
    assert len(tags)==len(set(tags))==4 and all(re.fullmatch('[A-F0-9]{8}',t) for t in tags)
    index=0
    def visit(slot,case,initial,final,n,role,returns,halt=False):
        nonlocal index
        name=('compat','stale','full','compat')[slot]
        tag=tags[slot]
        done,state=files(tag,name,'')
        sealed=files(tag,name,'',progress=4)[0]
        before=after=done
        writes=ZERO
        work=[]
        total=[16,16,0,0] if slot==0 else ZERO.copy()
        if case=='produce':
            before=files(tag,name,'',0)[0]
            work=[1,3,4,5,7,0,2,6]
            writes=total.copy()
        if case in ('accept','review'):
            after=sealed
            writes=[0,0,2,2]
        if case in ('duplicate','sealed'):before=after=sealed
        if after==sealed:total[2:]=[2,2]
        index+=1
        v=next(rows)
        us=v['transition']['us']
        assert (us==0 if halt else us>0) and v['final'].startswith(final)
        trans=dict(events=[] if halt else [dict(guest=True,reason='guest-reset')]*2,
                   firmware='halt' if halt else 'resume/hard/floppy',us=us)
        assert v==dict(kind='visit',id=index,case=case,tag=tag,role=role,initial=initial,
            final=v['final'],before=digest(before),after=digest(after),writes=writes,total=total,
            mode=6,frames=work,state=state.hex(),arms=n,models=0,action='stop' if halt else 'f8',
            transition=trans,returns=returns,same_process=True,same_files=True),case

    done='Complete journal.'
    ready='Ready. Request A or B.'
    answer='Checked detail.'
    visit(0,'produce','Baseline ready.',done,8,0,1)
    controls(rows)
    visit(0,'controls',done,ready,12,0,2)
    r=next(rows)
    f,=r['frames']
    worker(f,'compat',1,5,1)
    assert r==dict(kind='demand',frames=[f],answer=line('compat',1,'demand'))
    visit(0,'restart',done,answer,1,0,3)
    visit(0,'accept','Verified shift.','Accepted locally.',0,1,4)
    visit(0,'sealed','Already accepted.','Already accepted.',0,0,4,True)
    for i,name in enumerate(('stale','full'),1):
        path(rows,name,31,1,0,0)
        path(rows,name,0,2,1,3)
        r=next(rows)
        assert r==dict(kind='stop',frames=r['frames'])
        prepare(r['frames'],name,15,4,5)
        visit(i,name,done,ready,7,0,0,True)
    n=0
    costs={}
    for h,p,j in product(range(2 if smoke else 32),range(5),range(2)):
        costs[h,p,j]=path(rows,'compat',h,p,j,n)
        n+=len(costs[h,p,j])
    visit(3,'compat',done,answer,n,0,1)
    visit(3,'review','Verified shift.','Accepted locally.',0,1,2)
    visit(3,'duplicate','Already accepted.','Already accepted.',0,1,2,True)
    assert list(rows)==[dict(kind='passed',paths=len(costs),visits=index)]
    assert index==10 and n==(44 if smoke else 704)
    print('verified',len(costs),'paths,',n,'grants, 10 visits, 5 refusals, restart and local acceptance')
    return costs


def score(costs,draw):
    assert len(costs)==320
    seeds=json.loads(Path(draw).read_text())
    assert list(seeds)==[p[0] for p in POP] and len(set(seeds.values()))==3
    assert all(type(x)==int and 0<=x<2**64 and x not in (90001,90002) for x in seeds.values())
    metrics={}
    for name,follow,change in POP:
        rows=list(streams(seeds[name],2048,follow,change))
        assert len(rows)==2048
        stats={}
        for p,policy in enumerate(NAMES):
            grants=Counter(g for h,j in rows for g in costs[h,p,j])
            stats[policy]=dict(hits=2048-grants[5],demand=grants[5],preview=grants[4],
                advice=grants[3],total=sum(grants.values()),wrong=0,refused=0)
        strong=max(stats[p]['hits'] for p in NAMES[1:4])
        metrics[name]=dict(policies=stats,delta_vs_best=stats['learned']['hits']-strong,
            delta_vs_repeat=stats['learned']['hits']-stats['repeat']['hits'],
            sample_sha256=sha256(bytes(h*2+j for h,j in rows)).hexdigest())
    qualified=(all(metrics[k]['delta_vs_best']>=103 for k in ('persistent','drift'))
               and metrics['independent']['delta_vs_repeat']>=-103)
    return dict(populations=metrics,qualifies_for_more_testing=qualified)


if __name__=='__main__':
    if len(sys.argv) not in (2,4):sys.exit('usage: score90.py LOG [DRAW RESULTS]')
    costs=audit(sys.argv[1])
    if len(sys.argv)==4:
        result=score(costs,sys.argv[2])
        Path(sys.argv[3]).write_text(json.dumps(result,sort_keys=True,indent=2)+'\n')
        for name,p in result['populations'].items():
            print(name,'hits',*(v['hits'] for v in p['policies'].values()),'delta',p['delta_vs_best'])
        print('qualifies for another isolated test:',result['qualifies_for_more_testing'])
