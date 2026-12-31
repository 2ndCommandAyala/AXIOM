"""Check the ordinary-boot transcript from the synthetic schedule, without guest imports."""
from collections import Counter
from pathlib import Path
from statistics import median
import json,re,sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
import audit104 as r
from audit104 import snap,model,HALT,CHECKED,INTAKE,ACTIONS

assert __debug__
IMAGE='616d8c30dddde09e550dc58485582ea402e60bc4b47e1c69123eaa490dce690c'
FAULT={'spin':'2ef03ce9c0aa40a91c177490fe5a88a9d61cfa87e118d7a11067ca0f60bc2964',
       'reject':'b91f1fae0e11dd02047f318cd35325cb3068548d011a98266d80fade1a1b4a3a'}
ORDER='spin reject absent shortcut decline withdraw rollback vol0 vol1 mail cancel stop stop-f8 stop-f3'.split()
PLAN=ORDER+['pending']*3+['changed']*4+['shift']*2+['rewind']+['f8','f3','f3','f8']*2+['f8','f3']

class Replay(r.Replay):
    def own(self,name,keys='',events=0):
        self.keys[0]+=keys.split() if isinstance(keys,str) else keys
        for i in range(self.n,self.n+events):
            self.w[0][i%2]+=1
        self.n+=events
        row=next(self.events)
        assert row[:4]==[self.offset,name,self.w[0],snap(self.L,self.n,self.u,self.k)],(row[:2],name)
        return row[4]
    def display(self,op='inspect',keys=''):
        info=self.own(op,keys)
        assert info[-1]=='No task or rule selected. No automatic retry.'
        r.screen(self.L,self.n,self.u,info[:-1]+['No compiler. No selected rule. No automatic retry.'])
    def start(self,n=24,u=16,k=6,peer=False,book=True,skip=None,fault=None):
        self.begin(n,u,k,'ordinary',FAULT[fault] if fault else IMAGE,peer)
        self.b=self.boots[0][1]
        assert self.b['book'] is book and self.b['skip']==skip
        self.chosen=False
        if not skip:
            self.display()
    def finish(self,probes):
        self.end()
        assert self.b['probes']==probes
        assert ('choice' in self.b)==self.chosen
        if self.chosen:
            assert 0<self.b['choice']<=self.b['elapsed']-self.b['ready']
    def choice(self,key):
        self.display(key,key)
        self.chosen=True
        if key=='f3':
            assert self.own('compiler','y')==['Select a saved version. Nothing submitted.','Original requires a fresh boot.']
        else:
            self.step('original','y')
    def failure(self,name):
        self.start(fault=name)
        if name=='spin':
            self.display('f3','f3')
            self.step('halt','y',msg='Compiler timeout.')
            stage=0
        else:
            self.choice('f3')
            self.step('halt',CHECKED[:5],msg='Rule refused. No events processed.')
            stage=5
        index,raw,sub=self.own('expiry')
        clock=bytes.fromhex(raw)
        assert (index,sub,len(clock))==(stage,33 if stage else 0,96)
        for i in range(6):
            slot=clock[16*i:16*i+16]
            if i>stage:
                assert not any(slot)
                continue
            assert slot[0]==i and int.from_bytes(slot[2:4],'little')==59659
            assert not any(slot[13:])
            if i==stage:
                assert slot[1]==4 and slot[12]==40
            else:
                assert slot[1]==3 and slot[12]==32 and slot[4:6]==slot[8:10]==b'\x30\0'
                assert 0<int.from_bytes(slot[10:12],'little')<=int.from_bytes(slot[6:8],'little')<=59659
        self.finish(2)
        self.start(book=False)
        self.choice('f8')
        self.stop()
        self.finish(4)
    def cold(self,name,n):
        missing=name in ('vol0','vol1','mail')
        self.start(n,12 if n<24 else 16,4 if n<24 else 6,
                   book=name not in ('absent','pending'),skip=name if missing else None)
        probes=2
        if missing:
            self.step('halt',msg='Incident or mailbox refused. Preserve all drives.')
            probes=1
        elif name=='cancel':
            for key in ('f3','f8'):
                self.display(key,key)
                self.display('withdraw','esc')
            self.stop()
            probes=6
        elif name.startswith('stop'):
            if '-' in name:
                self.display(name[-2:],name[-2:])
                probes+=1
            self.stop()
        elif name in ('f8','pending'):
            self.choice('f8')
            if name=='pending':
                self.step('pending','f7')
                self.step('esc','esc')
            self.stop()
            probes=4
        else:
            self.choice('f3')
            if name=='absent':
                self.step('halt','f3',msg='Rule storage refused.')
            elif name=='shortcut':
                self.step('halt','f8',msg='Reboot for original.')
            elif name=='f3':
                self.stop()
            else:
                assert self.own('match',CHECKED[:5])==[0,32]
                if name=='decline':
                    self.step('halt','f4',msg='Selection declined.')
                elif name=='withdraw':
                    self.step('halt','f5 esc',msg='Selection cancelled.')
                else:
                    assert name=='rollback'
                    self.step('checked','f5 y')
                    self.step('original','f4')
                    self.stop()
        self.finish(probes)
    def changed(self,key,at):
        assert (self.r['key'],self.r['at'])==(key,at)
        self.start(24,14,4,True)
        if at=='confirm':
            self.display(key,key)
        self.take(False)
        self.step('halt','y' if at=='confirm' else key,msg=r.CHANGE)
        self.finish(3 if at=='confirm' else 2)
        self.start()
        self.stop()
        self.finish(2)
    def shift(self,active):
        assert self.r['checked'] is active
        assert [(x,n) for x,n,t in self.r['inputs']]==[(x,0 if x in ('refuse','replay') else 4) for x in ACTIONS]
        assert all(t>0 for x,n,t in self.r['inputs'])
        self.start(0,0,0,True)
        self.choice('f3' if active else 'f8')
        if active:
            self.step('checked',CHECKED)
            self.step('intake',INTAKE,events=24)
        else:
            assert self.own('baseline',INTAKE,24)==model(24)
        self.step('outbox','f2')
        for j in range(1,4):
            self.offer()
            self.take()
            self.close(drop=j==3)
        assert (self.u,self.k)==(16,6)
        self.finish(2 if active else 4)
        self.start(peer=True)
        self.choice('f8')
        self.step('outbox','f2')
        self.close()
        assert self.w==[[0,0,2],[0,0]]
        assert self.own('recovered')==[0,0]
        self.offer()
        self.take()
        self.close()
        self.stop()
        self.finish(4)
        assert (self.n,self.u,self.k)==(24,24,8)
        self.begin(24,24,8)
        self.stop()
        self.end()
    def rewind(self):
        for k in (4,6,4):
            self.start(24,14,k,True)
            self.choice('f8')
            self.step('outbox','f2')
            self.take()
            self.close()
            self.stop()
            self.finish(4)
            assert (self.u,self.k)==(18,6) and self.w[1]==[2,6-k]

def audit(path):
    rows=[json.loads(line) for line in path.read_text().splitlines()]
    assert [v['kind'] for v in rows]==PLAN
    labels=set()
    for i,v in enumerate(rows):
        name=v['kind']
        label=v['label'].encode()
        assert re.fullmatch(b'[0-9A-F]{8}',label) and label not in labels
        labels.add(label)
        x=Replay(v,label)
        try:
            if name in FAULT:
                x.failure(name)
            elif name=='changed':
                x.changed('f8' if i<19 else 'f3','confirm' if i%2==0 else 'review')
            elif name=='shift':
                x.shift(i==22)
            elif name=='rewind':
                x.rewind()
            else:
                x.cold(name,i-5 if name=='pending' else 24)
            assert x.i==len(v['boots']) and next(x.events,None) is None
        except Exception:
            print('failed record',i+1,name,file=sys.stderr)
            raise
    boots=[b for v in rows for b in v['boots']]
    print('records',len(rows),'boots',len(boots),dict(Counter(b['side'] for b in boots)),
          'observations',sum(len(v['events']) for v in rows),'no-task probes',sum(b.get('probes',0) for b in boots))
    for v in rows[21:23]:
        bs=v['boots']
        print('checked' if v['checked'] else 'original','boots',len(bs),
              'keys',sum(len(b['keys']) for b in bs),'tx',sum(len(b['tx'])//2 for b in bs),
              'sector writes',sum(sum(b['writes']) for b in bs))
    for label,field in [('inspect','ready'),('f8','choice'),('f3','choice')]:
        ms=[v['boots'][0][field]/1e6 for v in rows[-10:] if label=='inspect' or label==v['kind']]
        print(label,len(ms),'min/median/max ms',*(round(z,2) for z in (min(ms),median(ms),max(ms))))
    print('forced expiries 2; stale stops 4; repeat after joint rollback 1')
    return labels

if __name__=='__main__':
    assert len(sys.argv)==2
    audit(Path(sys.argv[1]))
