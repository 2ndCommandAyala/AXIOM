"""Reconstruct handoff prefixes, wire bytes, keys, replies and restarts. No driver imports."""
from pathlib import Path
from collections import Counter
import json,re,sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
import audit104 as disk
import audit106 as prev
from audit107 import START,sectors,HALTED,F10

assert __debug__
PINS={
    "send": "a49c86dfe65970342649f5641fe569cb0c676aebfcee188c37e01c77eb80bb82",
    "peer": "bc3841bedf6f6c75aaa41965ead8e4faaa76b62612f12129b23cf2181c202d35",
    "start": "15133ddabc177d81dbe343ef13347e444352f5b799e0b15fc3236ca48e23ab71",
    "source": "97456422e4baebd365d8141ba61704ed75da9abd35e50f606a214dc70db9baea",
    "last": "3d22ec40b5a4bf19cc5d1ab3edb7b831e1cefff791a2b16f9f5d58eed47b1105",
    "cut1": "6a21f2ae6d7793af8fb4931ed5e85834c3700fa32e5240d0e2adebf53d98a05b",
    "cut2": "579781fddf0a475258834798af0611d90cea372e4449a4d5c8eb1be615840f61",
    "cut3": "f671d6cb5f9a9fe77db030f03ac2be276ba75ecbe8ef48f09eb3f4eef73737f5",
    "cut4": "4081538ce2839e45c4975d5513901e714fcb0c40f7d9498d2c18d80d4d4b9790",
    "cut5": "2da62571ca1b52222da63fe12d6835c711be6b98f7455b5d7fb20dbf607e0665",
    "cut6": "c9137e13ffd555a22c266ee1be64a5304571bc25f2e631af0a4a26ef94031c75",
    "cut7": "3896cf9a6e2ea9e16622adf7a52ee36431a5ca60c79a5f2baba9a17d7e20fab3",
    "cut8": "ca84ee1384ac67c38ef2e9a556a4215bef90c3dbe77de03b922f49c33ef179af"
}
MAP={prev.NORMAL:PINS['send'],**{val:PINS['last' if k=='test' else k] for k,val in prev.FAULT.items()}}
INIT={'offer':(12,4),'accept':(14,4),'receipt':(16,6)}
TARGETS=[('offer',1),('accept',1),('accept',2),('accept',3),('receipt',1)]
BOUND=[(a,n,'f10',j) for a,n in TARGETS for j in (1,2)]
BOUND+=[('offer',1,'y',1),('accept',1,'a',1),('accept',3,'y',1),('receipt',1,'a',1)]
BOUND+=[(a,n,'cut',1) for a in INIT for n in range(1,5 if a=='accept' else 3)]
PLAN=[('boundary',args) for args in BOUND]+[('repairs',()),('refusal',())]
PLAN+=[('changed',(k,t)) for k in ('f8','f3') for t in ('select','confirm')]
PLAN+=[('incident',(a,n)) for a in (False,True) for n in (1,2,3)]
PLAN+=[('stop',args) for args in prev.PLAN]+[('shift',(False,)),('shift',(True,)),('rewind',())]

def stopped(code,key,complete):
    assert type(code)==int
    if key=='cut':
        assert code==0
        return disk.CUT,0
    if complete:
        assert not code and key=='f10'
    else:
        assert 0<code<=65535 and code&0xe1ff==0x100+{'f10':68,'a':30,'y':21}[key]
    return (F10,1) if key=='f10' else ('Busy keyboard.',2)

class Check(prev.Check):
    def begin(self,n,u,k,side='recovery',image=None,peer=False,peer_image=None):
        super().begin(n,u,k,side,image,peer,peer_image or PINS['peer'])
    def start(self,n=24,u=16,k=6,peer=False,book=True,image=prev.NORMAL):
        super().start(n,u,k,peer,book,MAP.get(image,image))
    def peer_stop(self,op,keys,msg):
        self.keys[1]+=keys
        idx,name,time,state,writes,info=next(self.events)
        assert self.only and (idx,name)==(self.offset,op) and time>0
        assert state==disk.state(self.L,self.u,self.k) and writes==self.w[1] and info==[msg]
        self.end()
    def inspect_both(self):
        self.begin(24,self.u,self.k)
        self.stop()
        self.end()
        self.begin(24,self.u,self.k,'peer')
        self.step('refresh','',1)
        self.peer_stop('f10',['f10'],F10)
    def resume(self):
        if self.u==17:
            self.start(24,17,6)
            self.choice('f8')
            self.step('outbox','f2')
            self.step('RECEIPT','r')
            self.step('unanswered','y',msg='No matching reply. No receipt written.')
            self.stop()
            self.finish(4)
        self.start(24,self.u,self.k,True)
        self.choice('f8')
        self.step('outbox','f2')
        if self.u<14:self.offer()
        if self.u<16:self.take()
        if self.u<18:self.close()
        self.stop()
        self.finish(4)
        assert (self.u,self.k)==(18,6)
    def observe(self,r,pos,key):
        private=6-self.k if self.only else 0
        limit=private+2-self.u%2
        def count(pair):
            assert len(pair)==2 and all(type(a)==int and a>=0 for a in pair)
            n=sum(pair)
            assert n<=limit and pair==[max(0,n-private),min(n,private)]
            return n
        end=r['writes']
        n=count(end)
        keys=['y']
        metrics=None
        if key=='cut':
            assert r['window'] is None and n==pos
        else:
            before,after=map(count,r['window'])
            assert pos<=before<=after<=n and n-after<=1
            metrics=(before,after,n,after<limit,n-after)
            keys.append(key)
        keys+='r y t y'.split()
        first,later=r['readings']
        assert first==later
        title,why,regs=first
        code=regs[1]
        msg,cause=stopped(code,key,n==limit)
        assert (title,why)==(HALTED[0],msg) and regs==[0,code,0,cause]
        if self.only:
            self.u+=end[0]
            self.k+=end[1]
            self.w[1]=end
            self.peer_stop('halt',keys,msg)
        else:
            self.step('halt',keys,add=end[0],msg=msg)
            self.finish(3)
        assert r['terminal']==disk.snap(self.L,24,self.u,self.k)
        return metrics
    def boundary(self,role,pos,key,trial):
        v=self.r
        assert (v['role'],v['pos'],v['key'],v['trial'])==(role,pos,key,trial)
        u,k=INIT[role]
        if role=='accept':
            pin=PINS['cut'+str(pos+2) if key=='cut' else 'peer']
            self.begin(24,u,k,'peer',peer_image=pin)
            self.step('ACCEPT','r',1)
        else:
            receipt=role=='receipt'
            pin=PINS['cut'+str(pos+6*receipt) if key=='cut' else 'send']
            self.start(24,u,k,receipt,image=pin)
            self.choice('f8')
            self.step('outbox','f2')
            if receipt:
                self.step('RECEIPT','r')
                self.step('REPLY ONLY','r',1)
                self.step('y','y',1,msg=disk.REPLY)
            else:
                self.step('OFFER','t')
        m=self.observe(v['record'],pos,key)
        self.inspect_both()
        self.resume()
        return m
    def repairs(self):
        self.u,self.k=14,4
        for i,(record,op) in enumerate(zip(self.r['records'],('ACCEPT','FINISH','PUBLISH','PUBLISH'),strict=True),3):
            self.begin(24,self.u,self.k,'peer',peer_image=PINS['cut'+str(i)])
            self.step(op,'r',1)
            self.observe(record,1,'cut')
            self.inspect_both()
        assert (self.u,self.k)==(16,6)
        self.resume()
    def refusal(self):
        b,=self.r['boots']
        assert b['side']=='peer' and b['image']==PINS['peer'] and b['ready']>0
        assert b['missing'] is True and b['connected'] is False
        assert b['initial']==b['final']==disk.state(self.L,14,4)
        assert b['keys']=='r y r y'.split() and b['tx']=='' and b['writes']==[0,0]
        i,name,time,state,writes,info=next(self.events)
        assert i==0 and name=='halt' and time>0 and state==b['final'] and writes==[0,0]
        assert info==['Mailbox refused. Preserve all drives.']
        self.i=1
    def incident(self,active,pos):
        v=self.r
        assert v['active'] is active and v['pos']==pos
        before,after,n=map(sectors,v['window'])
        assert pos<=before<=after<=n<=4 and n-after<=1
        code=v['receipt'][5]
        stopped(code,'f10',n==4)
        launches=37 if active else 0
        assert v['receipt']==[33 if active else 0,0,0,0,launches,code,launches if code else 0,1,
                               5 if active else 0,3 if active else 0]
        self.start(0,0,0)
        self.choice('f3' if active else 'f8')
        if active:self.step('checked',disk.CHECKED)
        self.step('halt','b 0 0 c f10',events=n,msg=F10)
        self.finish(2 if active else 3)
        self.begin(n,0,0)
        self.stop()
        self.end()
        self.start(n,0,0)
        self.choice('f8')
        if n<4:
            self.step('pending','f7')
            self.step('esc','esc')
            self.step('pending','f7')
            self.step('y','y',events=4-n)
        self.stop()
        self.finish(4)
        assert self.n==4
        return after<4,n-after
    def verify(self,kind,args):
        assert self.r['kind']==kind
        if kind=='shift':assert self.r['selected']==START[args[0]]
        f=self.control if kind=='stop' else getattr(self,kind)
        m=f(*args)
        assert self.i==len(self.r['boots']) and next(self.events,None) is None
        return m

def audit(path):
    rows=list(map(json.loads,path.read_bytes().splitlines()))
    assert len(rows)==len(PLAN)==65
    labels=set()
    metrics=[]
    for i,(v,(kind,args)) in enumerate(zip(rows,PLAN,strict=True),1):
        L=v['label'].encode()
        assert re.fullmatch(b'[A-F0-9]{8}',L) and L not in labels
        labels.add(L)
        try:
            m=Check(v,L).verify(kind,args)
        except Exception:
            print('failed record',i,file=sys.stderr)
            raise
        if m is not None:metrics.append((kind,args,m))
    boots=[b for v in rows for b in v['boots']]
    print(len(rows),'records;',len(boots),'boots',dict(Counter(b['side'] for b in boots)),
          'observations',sum(len(v['events']) for v in rows))
    for role,n in TARGETS:
        cases=[m for k,a,m in metrics if k=='boundary' and a[:3]==(role,n,'f10')]
        print(role,n,'overlap',sum(m[3] for m in cases),'of',len(cases),'samples',cases)
    for k,a,m in metrics:
        if k=='boundary' and a[2]!='f10' or k=='incident':print(k,a,m)
    for op in ('normal','spin','busy','buffered'):
        items=[(a[0],*m) for k,a,m in metrics if k=='stop' and a[1]==op]
        print(op,'overlap',sum(m[1] for m in items),'of',len(items),items)
    print('8 cuts; 4 successive repairs; 1 refusal; 4 changed reviews; 28 task controls; 2 shifts; joint rewind repeats')
    return labels,metrics

if __name__=='__main__':
    assert len(sys.argv)==2
    audit(Path(sys.argv[1]))
