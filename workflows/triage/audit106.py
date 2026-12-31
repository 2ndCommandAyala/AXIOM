"""Reconstruct the stop schedule and both shifts from observations. No driver import."""
from pathlib import Path
from collections import Counter
import re,sys,json
sys.path.insert(0,str(Path(__file__).resolve().parent))
import audit105 as old
from audit104 import HALT

assert __debug__
NORMAL='f7ceeffffb6becd6bf25a8a9a13dbe233e56b9be2b11266b07f2058d63bf9f77'
FAULT={'start':'51a74fd5954b65c856cb543e5df2104e231b029267c18d3cc65913d330c96f02',
       'source':'6dd246a381ac259d49789e17a146b84edb62d021870539a26e82b3aa4f9e8b6e',
       'test':'cc238f4a8b5f46d0c794261c973fb5ebd62c05d247b05b9ff8f1b812e701c83b'}
# submissions, prompt, gate, cursor, launch count, byte/status,
# count at observation, cause, phase and disposition.
ARM={'start':[0,17,0,0,0,0,0,0,0,0],
     'source':[0,3,0,0,3,0,0,0,2,3],
     'test':[1,5,0,0,5,0,0,0,4,3],
     'select':[33,10,0,32,37,0,0,0,5,3]}
PLAN=[(s,k,0) for s in ARM for k in ('f10+y','y+f10')]
PLAN+=[(s,k,0) for s in FAULT for k in ('expiry','spin','spin')]
PLAN+=[(s,'normal',0) for s in ('start','source') for i in range(3)]
PLAN+=[('test','normal',n) for n in (2,8,16)]+[('test','busy',8),('test','buffered',8)]
KEYS={'start':[],'source':['f3','f6'],'test':['f3','f6','y','f9'],
      'select':['f3','f6','y','f9','y','f5']}
F10='F10 stop.'

def clock(raw,launches,fault):
    slots=bytes.fromhex(raw)
    assert len(slots)==96
    for i in range(6):
        b=slots[16*i:16*i+16]
        if i>=launches:
            assert not any(b)
            continue
        assert b[0]==i and int.from_bytes(b[2:4],'little')==59659 and not any(b[13:])
        if fault and i==min(5,launches-1):
            assert (b[1],b[12])==(4,40)
        else:
            assert (b[1],b[12])==(3,32) and b[4:6]==b[8:10]==b'\x30\0'
            assert 0<int.from_bytes(b[10:12],'little')<=int.from_bytes(b[6:8],'little')<=59659

def window(row,stage,op,target,final):
    before,after,cpu=row['window']
    assert all(len(w)==10 and all(type(x)==int and x>=0 for x in w) for w in (before,after))
    assert all(before[j]<=after[j]<=final[j] for j in (0,4))
    for w in (before,after):
        assert w[2] in (0,0x7032) and w[3]<=32
        if w[5]:
            assert w[5]==final[5] and w[4]==final[4]
        if w[7]:
            assert w[7]==final[7] and w[4]==final[4]
    both=[before,after]
    if op=='spin':
        turn,phase={'start':(1,0),'source':(4,3),'test':(37,5)}[stage]
        assert len(cpu)==2 and all(type(x)==bool for x in cpu)
        ok=all(cpu) and all(w[1]==0 and w[4]==turn and w[8:]==[phase,2] for w in both)
    else:
        assert cpu==[]
        ok=all(not w[1] and not w[7] and not w[5] for w in both)
        if stage=='test':
            ok=ok and all(w[2]==0x7032 and target<=w[3]<32 and 5<=w[4]<=37 for w in both)
        else:
            ok=ok and all(w[4] in ((1,2) if stage=='start' else (4,)) for w in both)
    return (ok,final[4]-after[4],final[0]-after[0])

class Check(old.Replay):
    def start(self,n=24,u=16,k=6,peer=False,book=True,image=NORMAL):
        self.begin(n,u,k,'ordinary',image,peer)
        self.b=self.boots[0][1]
        assert self.b['book'] is book and self.b['skip'] is None
        self.chosen=False
        self.display()
    def stop(self):
        self.step('halt','f10',msg=HALT if self.boots[0][1]['side']=='recovery' else F10)
    def control(self,stage,op,target):
        v=self.r
        assert (v['stage'],v['op'],v['target'])==(stage,op,target)
        assert v['armed']==ARM[stage] and v['later']==v['result']
        msg,end,raw=v['result']
        assert len(end)==10 and all(type(z)==int and z>=0 for z in end)
        sub,menu,grant,cur,launched,byte,seen,cause,phase,disposition=end
        assert menu==grant==cur==0
        fault=op in ('spin','expiry')
        chord='+' in op
        clock(raw,launched,fault)
        self.start(image=FAULT[stage] if fault else NORMAL)
        if stage=='start':
            self.display('f3','f3')
        else:
            self.choice('f3')
        keys=KEYS[stage]+([op] if chord else ['y'])
        metrics=None
        if chord or op=='expiry':
            assert v['window'] is None
        else:
            keys.append({'busy':'a','buffered':'y'}.get(op,'f10'))
            metrics=window(v,stage,op,target,end)
        if chord:
            want=ARM[stage].copy()
            want[1]=want[3]=0
            want[7]=1
            assert end==want and msg==F10
        elif fault:
            assert byte==seen==cause==0 and disposition==4
            assert (launched,phase,sub)=={'start':(1,0,0),'source':(4,3,1),'test':(37,5,33)}[stage]
            assert msg==('Rule timeout.' if stage=='test' else 'Compiler timeout.')
        else:
            scan={'normal':0x44,'busy':0x1e,'buffered':0x15}[op]
            assert (cause,msg)==((1,F10) if op=='normal' else (2,'Busy keyboard.'))
            if byte:
                assert byte<65536 and byte&0xe1ff==0x100+scan and seen==launched
            else:
                assert not seen and op=='normal' and launched=={'start':3,'source':5,'test':37}[stage]
            if stage=='start':
                assert 1<=launched<=3 and sub==0
                assert (phase,disposition)==((launched,0) if launched<3 else (2,3))
            elif stage=='source':
                assert launched in (4,5) and sub==1
                assert (phase,disposition)==(4,0 if launched==4 else 3)
            else:
                assert 6<=launched<=37 and sub==min(33,launched-3)
                assert (phase,disposition)==(5,3)
        self.step('halt',keys+['f3','y','f5','y','f8','y'],msg=msg)
        self.finish(2)
        self.start(book=False)
        self.choice('f8')
        self.stop()
        self.finish(4)
        return metrics

def audit(path):
    rows=list(map(json.loads,path.read_bytes().splitlines()))
    assert [v['kind'] for v in rows]==['stop']*28+['shift','shift','rewind']
    assert len(PLAN)==28
    labels=set()
    metrics=[]
    for i,v in enumerate(rows):
        L=v['label'].encode()
        assert re.fullmatch(b'[0-9A-F]{8}',L) and L not in labels
        labels.add(L)
        x=Check(v,L)
        try:
            if i<28:
                m=x.control(*PLAN[i])
                if m:
                    metrics.append((*PLAN[i],*m))
            elif i==30:
                x.rewind()
            else:
                x.shift(i==29)
                assert v['selected']==([33,6,1,32,37,0,0,0,5,3] if i==29 else [0,6]+[0]*8)
            assert x.i==len(v['boots']) and next(x.events,None) is None
        except Exception:
            print('failed record',i+1,file=sys.stderr)
            raise
    boots=[b for v in rows for b in v['boots']]
    assert len(boots)==72
    print('31 records; 72 boots',dict(Counter(b['side'] for b in boots)),
          'observations',sum(len(v['events']) for v in rows))
    for op in ('normal','spin','busy','buffered'):
        for stage in FAULT:
            items=[a[3:] for a in metrics if a[:2]==(stage,op)]
            if items:
                print(stage,op,'overlap',sum(c for c,l,s in items),'of',len(items),
                      'post-sample launches/submissions',[(l,s) for c,l,s in items])
    print('8 chords; 9 timer expiries; 28 cold rechecks; 2 lost replies recovered; joint rewind repeats')
    return labels,metrics

if __name__=='__main__':
    assert len(sys.argv)==2
    audit(Path(sys.argv[1]))
