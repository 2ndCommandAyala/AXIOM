"""Evidence-only check. No emulator, guest or driver imports."""
from pathlib import Path
from hashlib import sha256
from collections import Counter
import sys,re,json
sys.path.insert(0,str(Path(__file__).resolve().parent))
import audit106 as prev
import audit104 as disk
from chain107 import chain,IMAGE,HALTED

assert __debug__
F10=HALTED[1]
STALL=dict(zip(prev.FAULT.values(),"""d9a9dc0baa83e4c9e7d7d64e7e7a19c6ae7968ba36d8bf5e7252a1f6b55a18ba
4f5829fae4b9abbdd3fc1f24f1e64fb2c93adef4c7a775ea550cb8375bdc936d
0d5f4f418a1b75e56ccdf9dcce859e86213e7fae25a9ed454261334bdb132dc7""".split(),strict=True))
CUTS="""05b28ed731ddcf1aa07cacbb21739a0485250e4c780729ce51ea9069922b2074
d3e34b6f8b14659c1aa7aeba53ca29824ed5505c11e4113c3bd29e128ea5c9fe
c4a6e3a809b5981bdca6f6a4a6cd42eac093e40024cb851a8cf8e253006ad617
22c593076780eabfb689f569d227517d0e11b2c2da48499998d062dfc65fbdca""".split()
SAVES=[(a,'f10',i,j) for a in (False,True) for i in range(1,4) for j in (1,2)]
SAVES+=[(False,'a',1,1),(True,'y',1,1)]
SAVES+=[(a,'cut',i,1) for a in (False,True) for i in range(1,5)]
BAD='vol0 vol1 mail gap changed conflict'.split()
CHANGES=[(k,at) for k in ('f8','f3') for at in ('select','confirm')]
PLAN=([('save',args) for args in SAVES]+[('chain',())]+[('withdraw',(n,)) for n in (1,2,3)]
      +[('refusal',(m,)) for m in BAD]+[('changed',args) for args in CHANGES]
      +[('stop',args) for args in prev.PLAN]+[('shift',(False,)),('shift',(True,)),('rewind',())])
START=[[0,6]+[0]*8,[33,6,1,32,37,0,0,0,5,3]]

def refusal(row,L,mode):
    assert row['mode']==mode
    b,=row['boots']
    assert b['image']==IMAGE and b['side']=='ordinary' and b['elapsed']>b['ready']>0
    assert b['keys']=='f3 y f8 y f7 y'.split() and b['tx']==''
    assert b['skip']==(mode if mode in BAD[:3] else None)
    assert b['writes']=={k:0 for k in ('book','vol0','vol1','mail') if k!=mode}
    first=disk.journal(L,0,0 if mode=='gap' else 2,mode=='changed')
    second=disk.journal(L,1,2)
    if mode=='conflict':
        # A B00 FAILED payload against the primary B00 CRITICAL.
        head=b'AXIOM76-KEEP-0000001 DISPOSABLE QEMU ONLY 76'.ljust(504,b'\0')+L
        body=(b'AX76KEEP'+bytes([1,2,1,2,12])).ljust(480,b'\0')+L+bytes(23)+b'\x76'
        second=sha256((head+body).ljust(1<<20,b'\0')).hexdigest()
    rule='838a072e3b0e6d6c6aeb517be2b20c0b88c022bfe4e755b36311d47704d97789'
    assert b['before']==b['after']==[first,second,rule,disk.disk(L,0,'MAIL'),disk.disk(L,0,'SEEN')]
    assert row['events']==[[HALTED[0],'Incident or mailbox refused. Preserve all drives.',[0]*10]]

def sectors(pair):
    assert len(pair)==2 and all(type(x)==int and 0<=x<=2 for x in pair)
    n=sum(pair)
    assert tuple(pair)==disk.counters(n)
    return n

class Check(prev.Check):
    def start(self,n=24,u=16,k=6,peer=False,book=True,image=prev.NORMAL):
        # Bind the inherited task and shift schedules to this seed's images.
        if image==prev.NORMAL:image=IMAGE
        elif image not in CUTS:image=STALL[image]
        super().start(n,u,k,peer,book,image)
    def choose(self,active):
        self.choice('f3' if active else 'f8')
        if active:self.step('checked',disk.CHECKED)
    def rescue(self,n):
        self.begin(n,0,0)
        self.stop()
        self.end()
    def save(self,active,op,pos,attempt):
        v=self.r
        assert v['active'] is active and (v['op'],v['pos'],v['attempt'])==(op,pos,attempt)
        assert v['start']==START[active]
        cut=op=='cut'
        self.start(0,0,0,image=CUTS[pos-1] if cut else prev.NORMAL)
        self.choose(active)
        n=sectors(v['end'])
        assert pos<=n<=4
        keys='b 0 0 c'
        extra=overlap=None
        if cut:
            assert v['window'] is None and n==pos
            msg,cause,code=disk.STOP,0,0
        else:
            before,after=map(sectors,v['window'])
            assert pos<=before<=after<=n
            extra=n-after
            overlap=after<4
            assert not overlap or extra<=1
            keys+=' '+op
            msg,cause=(F10,1) if op=='f10' else ('Busy keyboard.',2)
            code={'a':0x1e,'y':0x15,'f10':0x44}[op]
        result=self.own('halt',keys,n)
        assert result==self.own('later','f8 y f7 y')
        title,why,regs=result
        assert (title,why)==(HALTED[0],msg)
        assert len(regs)==10 and all(type(x)==int for x in regs)
        byte=regs[5]
        if n==4 or cut:
            assert not byte and (cut or op=='f10')
        else:
            assert 0<byte<=65535 and byte&0xe1ff==0x100+code
        launches=37 if active else 0
        assert regs==[33 if active else 0,0,0,0,launches,byte,launches if byte else 0,cause,
                      5 if active else 0,3 if active else 0]
        self.finish(2 if active else 3)
        self.rescue(n)
        self.start(n,0,0,book=False)
        self.choice('f8')
        if n<4:
            self.step('pending','f7')
            self.step('esc','esc')
            self.step('pending','f7')
            self.step('y','y',events=4-n)
        self.stop()
        self.finish(4)
        assert self.n==4
        return active,op,pos,n,overlap,extra
    def withdraw(self,n):
        assert self.r['n']==n
        self.start(n,0,0)
        self.choose(True)
        self.step('pending','f7')
        self.step('original','f4')
        self.stop()
        self.finish(2)
        self.rescue(n)

def audit(path):
    rows=list(map(json.loads,path.read_bytes().splitlines()))
    assert len(rows)==len(PLAN)==67
    labels=set()
    samples=[]
    metrics=[]
    for i,(v,(kind,args)) in enumerate(zip(rows,PLAN,strict=True),1):
        try:
            L=v['label'].encode()
            assert re.fullmatch(b'[0-9A-F]{8}',L) and L not in labels
            labels.add(L)
            assert v['kind']==kind
            if kind=='chain':
                assert chain(v)==L
                continue
            if kind=='refusal':
                refusal(v,L,*args)
                continue
            x=Check(v,L)
            if kind=='save':samples.append(x.save(*args))
            elif kind=='withdraw':x.withdraw(*args)
            elif kind=='changed':x.changed(*args)
            elif kind=='stop':
                metric=x.control(*args)
                if metric:metrics.append((*args,*metric))
            elif kind=='shift':
                x.shift(*args)
                assert v['selected']==START[args[0]]
            else:
                assert kind=='rewind'
                x.rewind()
            assert x.i==len(v['boots']) and next(x.events,None) is None
        except Exception:
            print('failed',i,kind,args,file=sys.stderr)
            raise
    boots=[b for row in rows for b in row['boots']]
    assert len(boots)==167
    print('67 cases; 167 boots',dict(Counter(b['side'] for b in boots)),sum(len(x['events']) for x in rows),'observations')
    for active in (False,True):
        for pos in (1,2,3):
            group=[s for s in samples if s[:3]==(active,'f10',pos)]
            print('checked' if active else 'original',pos,'overlap',sum(s[4] for s in group),'of',len(group),
                  'final sectors / post-input writes',[(s[3],s[5]) for s in group])
    print('save cancellations then approved repairs',sum(s[3]<4 for s in samples),
          'repair writes',sum(4-s[3] for s in samples))
    print('ordinary task overlap and post-sample launches',[(a,b,d,e) for a,b,c,d,e,f in metrics if b=='normal'])
    print('8 readback cuts; 3 withdrawals; 6 media refusals; 4 changed reviews; 9 timer expiries; 2 lost replies recovered; joint restore repeats')
    return labels,samples,metrics

if __name__=='__main__':
    assert len(sys.argv)==2
    audit(Path(sys.argv[1]))
