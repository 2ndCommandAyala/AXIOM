"""Check exact role transcripts without running either guest or importing its driver."""
from functools import lru_cache
from hashlib import sha256
from pathlib import Path
from statistics import median
import sys, json, re
sys.path.insert(0,str(Path(__file__).resolve().parent))
from audit76 import history, NOTICES, ACTIONS, reply, mailbox

assert __debug__
SENDER='cfa4c3a585f0350fb7eb2c59278e3986af5f037a5dc6930f09ea5a0044bc79b9'
PEER='cb2fde2bc85bad511cc96245cd1ca2ae7ce52ec83e0b7122a2964468e0636d1e'
CUTS="""028f0cf1510fbde690ea009764a080a29346c460554b92e878e0e3d36cfa9535
5e6913fa20536d2b2116cf330b0961711706a90fa76d2a2e6c4329fe433e81b9
4e170c476ae9f2cbd31c464d4e40f1cdab159d0f5caccf2cbb7d52d8e6ff31bf
c5c4d8fa8cca5792a4e55e5e773c7dc97538f79f914952672eab42981e0540fa
b395b504839f30f090b902027ae55b0cdbcf7e280112b25acd3b8c678c20101c
9884b16ad866d8d36e7de11ec010421f0e11463e01a8134f7b11925c80cfefb3
b29d295363025a101b24d6a6e3a32ab43c05d0bcc71d741429df727c5f2e9b13
97bdfd8bea68cd17f9a4aaed140d967ab3a93514acf702ace760112085486aaf""".split()
INTAKE=list('b00ca09fb09da10cya10ca10vb10dya11v')
CHECKED='f3 f6 y f9 y f5 y'.split()
REFUSE='Mailbox refused. Preserve all drives.'
CANCEL='Cancelled. Nothing armed.'
HALT='Session ended.'
CUT='Handoff unresolved. Reconcile first.'
BAD='No matching reply. No receipt written.'
EARLY='No current request. No reply.'
TAKE='Accepted locally. Reply on request.'
OFFER='Offer committed. No receipt yet.'
REPLY='Reply emitted. Not a sender receipt.'
CLOSE='Receipt committed against acceptance.'
HINT='Nothing armed.'
MEDIA='lost unmarked empty behind ahead conflict rewound label old format sender-old sender-conflict'.split()

@lru_cache(maxsize=256)
def disk(L,n,role,mode=''):
    head=('AXIOM03-'+role+'-0000001 DISPOSABLE QEMU ONLY 76').encode()
    if mode=='old':
        return mailbox(L,n)
    if mode=='unmarked':
        return sha256(bytes(1048576)).hexdigest()
    if mode=='label':
        L=b'Z'+L[1:]
    buf=bytearray(1048576)
    buf[:len(head)]=head
    buf[504:512]=L
    rows=[(1,1,3) if j==0 and mode=='conflict' else v for j,v in enumerate(NOTICES)]
    pieces=('SEEN',) if role=='SEEN' else ('SEND','TAKE','RCPT')
    for offset in range(n):
        rank,which=divmod(offset//2,len(pieces))
        at=512+offset*512
        sector=bytearray(512)
        sector[:8]=('AX76' if mode=='format' else 'A103').encode()+pieces[which].encode()
        sector[8:16]=L
        sector[16]=rank+1
        for j,entry in enumerate(rows[:rank+1]):
            for k,value in enumerate(entry):
                sector[17+j*3+k]=value+1
        sector[-1]=118 if mode=='format' else 103
        buf[at:at+512]=bytes(255-x for x in sector) if offset&1 else sector
    return sha256(buf).hexdigest()

def state(L,u,k):
    return [u,k,disk(L,u,'MAIL'),disk(L,k,'SEEN')]

def refusal(r,L):
    name=r['case']
    s=name.startswith('sender-')
    u,k=dict(empty=(4,0),behind=(10,2),ahead=(2,4),conflict=(2,2),rewound=(0,2)).get(name,(4,2))
    mail=name.removeprefix('sender-') if s or name in ('old','format') else ''
    seen=name if name in ('label','unmarked','conflict') else ''
    z=[u,k,disk(L,u,'MAIL',mail),disk(L,k,'SEEN',seen)]
    b,=r['boots']
    assert b['initial']==b['final']==z and b['writes']==[0,0] and b['tx']==''
    assert b['missing']==(name=='lost') and not b['connected'] and b['ready']>0
    assert b['image']==(SENDER if s else PEER) and b['keys']==(['f8'] if s else [])
    assert b['side']==('shift' if s else 'peer')
    if s:
        assert b['history']==history(L,6) and b['journal']==[0,0]
    (i,op,t,a,w,msg),=r['events']
    assert (i,op,a,w,msg)==(0,'refused',z,[0,0],[REFUSE]) and t>0

class Replay:
    """Issue an independent, fixed sequence of expected observations."""
    def __init__(self,row,L):
        self.r,self.L=row,L
        self.it=iter(row['events'])
        self.index=0
        self.yes=[]
    def start(self,u,k,phase=0,initial=False):
        self.u,self.k=u,k
        self.tx=[b'',b'']
        self.w=[[0,0],[0,0]]
        self.ticket=0
        self.confirmed=False
        self.pair=self.r['boots'][self.index:self.index+2]
        s,p=self.pair
        assert [s['side'],p['side']]==['shift','peer']
        pins=[SENDER,PEER]
        if phase:
            pins[int(3<=phase<=6)]=CUTS[phase-1]
        assert [s['image'],p['image']]==pins
        for b in self.pair:
            assert b['ready']>0 and not b['missing'] and b['initial']==state(self.L,u,k)
            assert b['connected'] is (not (self.r.get('case')=='absent' and self.index==0))
        assert s['journal']==([12,12] if initial else [0,0]) and s['history']==history(self.L,6)
        self.keys=[(CHECKED if initial and self.r['checked'] else ['f8'])+(INTAKE if initial else []),[]]
        self.step(0,'outbox')
        if self.r['kind']!='shift':
            self.step(1,'start')
    def end(self):
        for j,b in enumerate(self.pair):
            assert b['tx']==self.tx[j].hex() and b['keys']==self.keys[j],(b['tx'],self.tx[j].hex(),b['keys'],self.keys[j])
            assert b['writes']==self.w[j] and b['final']==state(self.L,self.u,self.k)
        self.index+=2
    def finish(self):
        assert next(self.it,None) is None and len(self.r['boots'])==self.index
    def frame(self,j):
        n=self.u//6+1
        assert self.u%6 in (4,5) and self.k==2*n and self.ticket
        self.tx[j]+=bytes([b'QR'[j],103,self.ticket,0])+self.L+bytes([n,*NOTICES[n-1]])
    def step(self,j,op,msg=HINT,shared=0,private=0):
        i,key,t,z,w,screen=next(self.it)
        assert (i,key)==(j+self.index,op) and t>0,(i,key,op)
        if op!='start':
            self.keys[j].append({'outbox':'f2','refresh':'spc','OFFER':'t','y':'y','esc':'esc','f10':'f10'}.get(op,'r'))
        if op=='RECEIPT':
            self.ticket+=1
            self.frame(0)
            self.confirmed=False
        if msg==REPLY:
            self.frame(1)
            self.confirmed=True
        if op=='esc':
            self.confirmed=False
        if op=='y':
            self.yes.append(t)
        if shared and not j and self.u%6 in (4,5):
            assert self.confirmed
            self.confirmed=False
        self.u+=shared
        self.k+=private
        self.w[j][0]+=shared
        self.w[j][1]+=private
        u,k=self.u,self.k
        assert z==state(self.L,u,k) and w==self.w[j]
        if msg in (CUT,HALT):
            assert screen==[msg]
            return
        title,counts,local,notice,reason,prompt=screen
        assert counts.split()==f'Offers: {(u+4)//6} Accepted: {(u+2)//6} Receipts: {u//6}'.split()
        want=f'Private seals: {k//2}'+(' Intent only. Review to finish.' if k%2 else '') if j else ''
        assert local.split()==want.split(),local
        rank=u//6
        if rank<4 and (not j or u%6):
            job,seq,act=NOTICES[rank]
            expected=f"Job {'AB'[job]} Cycle/run: {seq//10}/{seq%10} {('OPEN','ESCALATE','RECOVER')[act-3]} Notice: {rank+1}"
            assert notice.split()==expected.split(),notice
        else:
            assert not notice
        if op in ('start','outbox','refresh','y','esc'):
            assert title.split('/')[0].strip()==('RECIPIENT' if j else 'OUTBOX') and reason==msg
            if u%6 in (2,3) and j:
                assert prompt.split()[1]==('Review','Finish','Publish')[k-2*rank]
            if u%6 in (4,5):
                assert ('Already accepted.' if j else 'Acceptance exists.') in prompt
        else:
            assert title.split('/')[0].strip()==op and not reason
            assert prompt=='Y confirms this item only. Esc cancels. F10 stops.'
    def offer(self):
        self.step(0,'OFFER')
        self.step(0,'y',OFFER,2-self.u%2)
        self.step(1,'refresh')
    def accept(self):
        left=2*(1+self.u//6)-self.k
        self.step(1,('PUBLISH','FINISH','ACCEPT')[left])
        self.step(1,'y',TAKE,2-self.u%2,left)
        self.step(0,'refresh')
    def ask(self):
        self.step(0,'RECEIPT')
        self.step(1,'REPLY ONLY')
        self.step(1,'y',REPLY)
    def close(self):
        self.step(0,'y',CLOSE,2-self.u%2)
        self.step(1,'refresh')


def verify(r):
    L=r['label'].encode()
    assert re.fullmatch(b'[A-F0-9]{8}',L)
    kind=r['kind']
    if kind=='refusal':
        return refusal(r,L)
    x=Replay(r,L)
    if kind=='shift':
        assert [a[:2] for a in r['inputs']]==[[a,0 if a in ('replay','refuse') else 4] for a in ACTIONS]
        assert all(t>0 for _,_,t in r['inputs'])
        x.start(0,0,initial=True)
        for n in range(1,5):
            x.offer()
            x.accept()
            x.ask()
            if n==3 and r['loss']:
                x.end()
                x.start(16,6)
                x.ask()
            x.close()
        assert (x.u,x.k)==(24,8)
    elif kind=='cut':
        n=r['phase']
        u,k=6*(r['rank']-1),2*(r['rank']-1)
        x.start(u,k,n)
        if n<3:
            x.step(0,'OFFER')
            x.step(0,'y',CUT,n)
        else:
            x.offer()
            if n<7:
                x.step(1,'ACCEPT')
                x.step(1,'y',CUT,max(0,n-4),min(n-2,2))
            else:
                x.accept()
                x.ask()
                x.step(0,'y',CUT,n-6)
        x.end()
        assert r['cut']==state(L,x.u,x.k)
        assert (x.u-u)+(x.k-k)==n
        x.start(x.u,x.k)
        if n==1:
            x.offer()
        if n<6:
            x.accept()
        if n!=8:
            x.ask()
            x.close()
        assert (x.u,x.k)==(u+6,k+2)
        assert sum(sum(w) for w in x.w)==8-n
    elif kind=='wire':
        name=r['case']
        x.start(0,0)
        x.offer()
        x.accept()
        if name=='early':
            x.step(1,'REPLY ONLY')
            x.step(1,'y',EARLY)
        else:
            if name=='stale':
                x.ask()
                x.step(0,'esc',CANCEL)
                x.step(0,'RECEIPT')
                x.step(0,'y',BAD)
            elif name=='absent':
                x.step(0,'RECEIPT')
                x.step(1,'REPLY ONLY')
                x.step(1,'y',EARLY)
                x.step(0,'y',BAD)
            x.end()
            x.start(4,2)
        x.ask()
        x.close()
    elif kind=='rewind':
        for i,k in enumerate((0,2,0)):
            x.start(0 if i==0 else 2,k)
            if not i:
                x.offer()
            if i==1:
                x.step(1,'PUBLISH')
                x.step(1,'esc',CANCEL)
            x.accept()
            x.ask()
            x.close()
            assert x.w[1]==[2,0 if i==1 else 2]
            if i<2:
                x.end()
    else:
        assert kind=='control'
        op=r['target']
        x.start(0,0)
        if op!='OFFER':
            x.offer()
            if op!='ACCEPT':
                x.accept()
        j=int(op in ('ACCEPT','REPLY ONLY'))
        x.step(j,op)
        x.step(j,'esc',CANCEL)
        x.step(j,op)
        x.step(j,'f10',HALT)
    x.end()
    x.finish()
    return x.yes

def audit(path):
    rows=[json.loads(line) for line in path.read_text().splitlines()]
    assert len(rows)==len({r['label'] for r in rows})==57
    assert [(r['kind'],r['checked'],r['loss']) for r in rows[:4]]==[('shift',a,b) for b in (False,True) for a in (True,False)]
    assert [r['case'] for r in rows[4:8]]==['absent','early','stale','restart']
    assert [r['target'] for r in rows[8:12]]==['OFFER','ACCEPT','REPLY ONLY','RECEIPT']
    assert rows[12]['kind']=='rewind' and [r['case'] for r in rows[13:25]]==MEDIA
    assert [(r['rank'],r['phase']) for r in rows[25:]]==[(i,j) for i in range(1,5) for j in range(1,9)]
    assert [r['kind'] for r in rows[4:]]==['wire']*4+['control']*4+['rewind']+['refusal']*12+['cut']*32
    waits=[]
    for i,r in enumerate(rows):
        try:
            waits.append(verify(r))
        except Exception:
            print('failed record',i+1,file=sys.stderr)
            raise
    old=(Path(__file__).resolve().parents[2]/'evidence/rehearsal/shift76.jsonl').read_text().splitlines()
    for row,elapsed,prior in zip(rows[:4],waits,map(json.loads,old[:4])):
        L=prior['label'].encode()
        lost=row['loss']
        assert prior['loss']==lost and prior['checked']==row['checked']
        assert prior['disks']==history(L,6)+[mailbox(L,24)]
        assert len(prior['records'])==4+lost
        for i,frame,*_ in prior['records']:
            assert reply(L,i)==frame
        # Historical relay: T Y, refresh, R Y, refresh, R Y, refresh.
        # On loss skip receipt review and its trailing refresh, then
        # re-request the reply and refresh the sender on the next boot.
        oldkeys=4*9+3*lost
        oldwaits=[t for rec in prior['records'] for t in rec[2:5] if t]
        assert len(oldwaits)==12+lost
        keys=sum(len(b['keys']) for b in row['boots'])
        overhead=len(CHECKED if row['checked'] else ['f8'])+len(INTAKE)+1+2*lost
        tx=sum(len(b['tx'])//2 for b in row['boots'])
        assert (len(elapsed),keys-overhead,tx)==(16+lost,44+3*lost,128+32*lost)
        print('checked',row['checked'],'loss',lost,'boots',len(row['boots']),'keys',keys,
              'handoff keys relay(derived)/direct',oldkeys,keys-overhead,
              'guest TX',16*len(prior['records']),tx,
              'Y waits ms (sum)',round(sum(oldwaits)/1e6,2),round(sum(elapsed)/1e6,2),
              '(median)',round(median(oldwaits)/1e6,2),round(median(elapsed)/1e6,2))
    boots=[b for r in rows for b in r['boots']]
    print(len(rows),'records,',len(boots),'boots,',sum(len(r['events']) for r in rows),'screens,',
          sum(len(b['tx'])//2 for b in boots),'guest TX bytes; 32 cut recoveries, 12 media refusals; joint rewind repeated acceptance')

if __name__=='__main__':
    assert len(sys.argv)==2
    audit(Path(sys.argv[1]))
