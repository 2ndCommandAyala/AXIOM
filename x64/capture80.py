"""Live evidence, sampled before operator actions. Do not repair old logs."""
from contextlib import redirect_stdout
from io import StringIO
from arrival80_test import (desk,Shift80,emit,STEP,DONE,HELD,STOP,IMAGE,PIN,
                            REFUSE,RESTORE,PHASES,workload,monotonic_ns,json,
                            u32,unpack_from,secrets,sys,Path)
assert __debug__


class Observer:
    def __init__(self,g):
        self.g=g

    def __getattr__(self,name):
        return getattr(self.g,name)

    def key(self,k):
        self.start=monotonic_ns()
        self.g.key(k)


class Journal(Shift80):
    def __init__(self,g):
        self.out=sys.stdout
        super().__init__(Observer(g))

    def key(self,*args,**kwargs):
        # Record the original key receipts as the operator acts.
        with redirect_stdout(self.out):
            super().key(*args,**kwargs)

    def read(self,s,mode=0):
        observed=monotonic_ns()
        data,r=super().read(s,mode)
        if s not in (STEP,HELD,DONE):
            return data,r
        # From the stopped console, before another key can be sent.
        reason,n,front,units,attempts=data[0x2a1:0x2a6]
        count=data[0x2b7]
        record=[]
        if reason!=1:
            base=0xc00+96*(attempts-1)
            record=[data[base+83],u32(data,base),u32(data,base+56),
                    u32(data,base+92),unpack_from('<H',data,base+80)[0]]
        self.timeline.append([record,front,count,observed-self.g.start])
        if s!=STEP or self.phase=='stop':
            slots=[list(data[i:i+8]) for i in range(0x2c0,0x2c0+8*n,8)]
            notices=[list(data[i:i+4]) for i in range(0x320,0x320+4*count,4)]
            self.receipt=dict(kind='shift',phase=self.phase,
                 row=''.join(map(str,data[0x2b2:0x2b6])),
                 events=['AB'[a]+('%02d'%b)+'VFCD'[c] for a,b,c,*_ in slots],
                 steps=self.timeline,finish=list(data[0x2b0:0x2b2]),
                 lab=data[0x2b6],reason=reason,order=data[0x214:0x216].rstrip(bytes(1)).decode(),
                 slots=slots,notices=notices,models=u32(data,0x228),jobs=u32(data,0x21c),
                 arms=u32(data,0x234),levels=list(data[0x2aa:0x2ac]),last=list(data[0x2a8:0x2aa]))
            print(json.dumps(self.receipt,sort_keys=True,separators=(',',':')),file=self.out,flush=True)
        return data,r

    def shift(self,row,events,phase,lab=0,stop=False):
        self.phase=phase
        self.timeline=[]
        self.receipt=None
        summary=StringIO()
        with redirect_stdout(summary):
            super().shift(row,events,phase,lab,stop)
        # The old summary arrived after N/F10. Compare every non-clock
        # field, but never substitute it for the actual live snapshot.
        expected=json.loads(summary.getvalue())
        actual=self.receipt.copy()
        for obj in (actual,expected):
            obj['steps']=[step[:3] for step in obj['steps']]
        assert actual==expected


def run(saved):
    emit('start',image=PIN)
    emit('boot',case='stop')
    with desk.boot(IMAGE) as g:
        p=Journal(g)
        p.approve('v')
        p.shift('1141',['A09F','B00C'],'stop',stop=True)
    emit('boot',case='failures')
    with desk.boot(IMAGE) as g:
        p=Journal(g)
        assert not any(g.read(0x1002a0,176))
        for text in ('1','0141000911002','1141000912002','1141000911004','2141000911002'):
            p.enter(text)
            p.key('ret','Invalid shift.')
        for lab in range(1,7):
            p.approve('w')
            p.shift('1142',['A09F','B00C'] if lab<=4 else ['B00C','A09F'],'failure',lab)
        for head in ('A','B'):
            p.approve('w')
            p.shift('1142',[head+'01F',head+'02C',head+'03V',('B' if head=='A' else 'A')+'01F'],'overrun')
        p.key('f10',STOP,2)
        p.stopped()
    emit('boot',case='trial')
    with desk.boot(IMAGE) as g:
        p=Journal(g)
        p.approve('v')
        p.approve('w')
        if saved:
            rec,=[v for line in saved.read_text().splitlines() if (v:=json.loads(line))['kind']=='inputs']
            a,b=rec['a'],rec['b']
            assert type(a)==type(b)==int and 0<=a<99 and 0<=b<99 and a!=b
        else:
            a,b=secrets.SystemRandom().sample(range(99),2)
        emit('inputs',a=a,b=b)
        for phase in PHASES:
            if phase in ('original','restored'): p.key('f4',RESTORE)
            if phase=='first': p.approve('v')
            if phase=='refused': p.key('x',REFUSE,reason=893)
            if phase=='second': p.approve('w')
            if phase=='downgrade': p.key('v',REFUSE,reason=26)
            for row,events in workload(a,b):
                p.shift(row,events,phase)
        p.key('f10',STOP,2)
        p.stopped()
    emit('passed',boots=3)


if __name__=='__main__':
    assert len(sys.argv)<=2
    run(Path(sys.argv[1]) if len(sys.argv)==2 else None)
