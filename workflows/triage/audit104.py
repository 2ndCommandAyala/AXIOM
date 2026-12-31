"""Rebuild the fixed recovery transcripts from evidence only. No driver imports."""
from pathlib import Path
from functools import lru_cache
from hashlib import sha256
from statistics import median
from collections import Counter
import json,re,sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from audit76 import EVENTS, NOTICES, ACTIONS, encode, sealed
from audit103 import (state, disk, CUTS, SENDER, PEER, CHECKED, INTAKE,
                      HALT, CUT, TAKE, REPLY, OFFER, CLOSE)

assert __debug__
REC='8c945d1ee5c4572ec2b4a75f3ead5bedcd71b0c6d0353996783edf27b3c8ad69'
FAULT="""fb8c266e45c940d67960bb04a715629ef50bdcb4ded461171497339c696b822c
8f40188b2bfc2b19e3dac8be31bc0deb31634fa9485e247206989cbe37344405
850dd8aae912e85b0c49c0215b1ce9bb60583a5b9c538596d3db6a3f74770152
92370a0f2c06e798590fde76c48da18686483143b90bca0ace879a327e7b4ada""".split()
SIGNALS=['VERIFIED','FAILED','CRITICAL','FINISHED (unverified)']
PHASE=['Unsent proposal.', 'Incomplete offer.', 'Offer sealed. Await peer.',
       'Incomplete peer publication.', 'Acceptance visible. Need fresh reply.',
       'Incomplete receipt. Need fresh reply.']
STOP='Save unresolved. Reboot and check history.'
CHANGE='Review changed. Reconcile first.'

def counters(n):
    return ((n+1)//2,n//2)

@lru_cache(maxsize=256)
def journal(L,i,n,bad=False):
    name,tag=[('BASE',b'EVNT'),('KEEP',b'KEEP')][i]
    head=('AXIOM76-'+name+'-0000001 DISPOSABLE QEMU ONLY 76').encode()
    stream=b''
    for k in range(1,7):
        raw=b'AX76'+tag+bytes([k])+encode(EVENTS[:k])
        stream+=sealed(raw.ljust(480,b'\0')+L+bytes(23)+b'\x76')
    vol=(head.ljust(504,b'\0')+L+stream[:512*counters(n)[i]]).ljust(1<<20,b'\0')
    if bad:
        vol=vol[:800]+b'\x03'+vol[801:]
    return sha256(vol).hexdigest()

def snap(L,n,u,k):
    return [n,journal(L,0,n),journal(L,1,n),*state(L,u,k)]

def job(i,j):
    return ['Job','AB'[i],'Cycle/run:',f'{j//10}/{j%10}']

def model(n,checked=False):
    data=[0,3,0,3,0,0,7,32]
    for j,seq,s,a in EVENTS[:n//4]:
        index=4*data[2*j+1]+s
        data[2*j:2*j+2]=[seq+1,a//8]
        data[4]+=1
        data[5]+=int(a%8>=3)
        data[6:]=[a%8,index]
    return ([1,32] if checked else [0,0])+data

def counts(u):
    return f'Offers: {(u+4)//6} Accepted: {(u+2)//6} Receipts: {u//6}'.split()

def notice(i):
    j,seq,action=NOTICES[i]
    return job(j,seq)+[('OPEN','ESCALATE','RECOVER')[action-3],'Notice:',str(i+1)]

def screen(L,n,u,r):
    m=model(n)[7]
    assert len(r)==14 and r[0].split()==['Shift:',L.decode()]
    assert r[1].split()==f'Complete events: {n//4} Proposals: {m} Pending sectors: {n%4}'.split()
    if n%4:
        j,k,s,_=EVENTS[n//4]
        assert r[3]=='Pending input. Not committed. F7 after selection to review.'
        assert r[4].split()==job(j,k)+SIGNALS[s].split()
    else:
        assert r[3]=='No pending input.' and not r[4]
    assert r[6].split()==counts(u)
    assert r[8]==('No outstanding proposal.' if u==m*6 else PHASE[u%6])
    assert r[9].split()==(notice(u//6) if u<m*6 else [])
    assert r[11]=='Peer private progress unknown. Counts do not prove freshness.'
    assert r[13]=='No compiler. No selected rule. No automatic retry.'

def inspection(row,L,mode,n,u):
    assert row['kind']=='inspection' and row['mode']==mode and (row['n'],row['u'])==(n,u)
    assert row['image']==REC and row['elapsed']>0 and row['writes']==0
    mail=disk(L,u,'MAIL',mode if mode in ('conflict','wrong') else '') if mode!='wrong' else disk(b'Z'+L[1:],u,'MAIL')
    files=[journal(L,0,6 if mode=='gap' else n),journal(L,1,n,mode=='damaged'),mail]
    if mode.startswith('missing'):
        files[int(mode[-1])]=None
    assert files==row['drives']
    if mode in ('original','inspect','review'):
        screen(L,n,u,row['screen'])
    else:
        assert row['screen']==['Recovery refused. Preserve all drives.']

class Replay:
    def __init__(self,r,L):
        self.r,self.L=r,L
        self.i=0
        self.events=iter(r['events'])
    def begin(self,n,u,k,side='recovery',image=None,peer=False,peer_image=PEER):
        self.n,self.u,self.k=n,u,k
        self.boots=[]
        self.keys=[[],[]]
        self.frames=[b'',b'']
        self.w=[[0,0,0],[0,0]]
        self.ticket=0
        self.echo=False
        self.offset=self.i
        self.only=side=='peer'
        if not self.only:
            b=self.r['boots'][self.i]
            self.i+=1
            assert b['side']==side and b['image']==(image or (REC if side=='recovery' else SENDER))
            assert b['before']==snap(self.L,n,u,k) and b['elapsed']>=b['ready']>0
            self.boots.append((0,b))
        if peer or self.only:
            b=self.r['boots'][self.i]
            self.i+=1
            assert b['side']=='peer' and b['image']==peer_image and b['ready']>0
            assert b['connected']==(not self.only) and not b['missing']
            assert b['initial']==state(self.L,u,k)
            self.boots.append((1,b))
        if side=='recovery':
            self.step('inspect')
    def end(self):
        for j,b in self.boots:
            assert b['keys']==self.keys[j] and b['writes']==self.w[j],(b['keys'],self.keys[j],self.w[j])
            assert b['tx']==self.frames[j].hex()
            if j:
                assert b['final']==state(self.L,self.u,self.k)
            else:
                assert b['after']==snap(self.L,self.n,self.u,self.k)
    def frame(self,j):
        rank=self.u//6+1
        assert self.u%6 in (4,5) and self.k==rank*2 and self.ticket>0
        self.frames[j]+=bytes([b'QR'[j],103,self.ticket,0])+self.L+bytes([rank,*NOTICES[rank-1]])
    def step(self,op,keys='',j=0,add=0,keep=0,events=0,msg=None):
        e=next(self.events)
        assert e[:2]==[self.offset+j-int(self.only),op],(e[:2],op)
        self.keys[j]+=keys.split() if isinstance(keys,str) else keys
        if op=='RECEIPT':
            self.ticket+=1
            self.frame(0)
        if msg==REPLY:
            self.frame(1)
            self.echo=True
        if add:
            assert (self.u%6 in (2,3))==bool(j)
            if self.u%6 in (4,5):
                assert self.echo
                self.echo=False
        if j:
            self.w[1][0]+=add
            self.w[1][1]+=keep
        else:
            assert keep==0
            for z in range(self.n,self.n+events):
                self.w[0][z%2]+=1
            self.w[0][2]+=add
        self.n+=events
        self.u+=add
        self.k+=keep
        n,u,k=self.n,self.u,self.k
        r=e[-1]
        if j:
            assert e[2]>0 and e[3]==state(self.L,u,k) and e[4]==self.w[1]
            if msg==CUT:
                assert r==[CUT]
                return
            assert r[1].split()==counts(u) and r[2].split()[:3]==['Private','seals:',str(k//2)]
            assert ('Intent only.' in r[2])==bool(k%2)
            assert r[3].split()==(notice(u//6) if u%6 else [])
            if msg:
                assert r[4]==msg
            if op not in ('y','refresh'):
                assert r[0].split('/')[0].strip()==op and r[5].startswith('Y confirms')
        else:
            assert e[2]==self.w[0] and e[3]==snap(self.L,n,u,k)
            if op in ('inspect','review','withdraw'):
                screen(self.L,n,u,r)
            elif op in ('checked','original','intake','esc','y'):
                assert r==model(n,op in ('checked','intake')),(r,model(n))
            elif op=='halt':
                assert r==[msg]
            elif op=='pending':
                who,seq,sig,_=EVENTS[n//4]
                assert r[0].split()==job(who,seq) and r[1]==SIGNALS[sig] and r[2].split()[-1]==str(n%4)
            elif op=='disconnect':
                assert r==['RECEIPT   /   Request sent. Obtain reply, then Y.']
            else:
                assert r[0].split()==counts(u)
                assert r[1].split()==(notice(u//6) if u<6*model(n)[7] else [])
                if msg:
                    assert r[2]==msg
    def select(self):
        self.step('review','f8')
        self.step('original','y')
    def stop(self):
        self.step('halt','f10',msg=HALT)
    def offer(self):
        self.step('OFFER','t')
        self.step('commit','y',add=2-self.u%2,msg=OFFER)
        self.step('refresh','spc',1)
    def take(self,refresh=True):
        missing=2*(self.u//6+1)-self.k
        self.step(('PUBLISH','FINISH','ACCEPT')[missing],'r',1)
        self.step('y','y',1,2-self.u%2,missing,msg=TAKE)
        if refresh:
            self.step('refresh','spc')
    def close(self,drop=False,cut=0):
        self.step('RECEIPT','r')
        self.step('REPLY ONLY','r',1)
        self.step('y','y',1,msg=REPLY)
        if drop:
            self.step('disconnect')
        elif cut:
            self.step('halt','y',add=cut,msg=CUT)
        else:
            self.step('commit','y',add=2-self.u%2,msg=CLOSE)
            self.step('refresh','spc',1)

def verify(r,L):
    x=Replay(r,L)
    step=x.step
    kind=r['kind']
    if kind=='incident':
        i,n=r['event']-1,r['phase']
        who,seq,sig,_=EVENTS[i]
        keys=list(f"{'ab'[who]}{seq:02d}{'vfcd'[sig]}")+(['y'] if seq==10 else [])
        x.begin(i*4,0,0,image=FAULT[n-1])
        x.select()
        step('halt',keys,events=n,msg=STOP)
        x.end()
        x.begin(i*4+n,0,0)
        x.select()
        if n<4:
            step('pending','f7')
            step('esc','esc')
            step('pending','f7')
            step('y','y',events=4-n)
        x.stop()
        x.end()
        assert x.n==4*(i+1)
    elif kind=='handoff':
        n=r['phase']
        if n<3:
            x.begin(24,12,4,'shift',CUTS[n-1])
            step('original','f8')
            step('outbox','f2')
            step('OFFER','t')
            step('halt','y',add=n,msg=CUT)
        elif n<7:
            x.begin(24,14,4,'peer',peer_image=CUTS[n-1])
            step('ACCEPT','r',1)
            step('y','y',1,max(n-4,0),min(n-2,2),msg=CUT)
        else:
            x.begin(24,16,6,'shift',CUTS[n-1],True)
            step('original','f8')
            step('outbox','f2')
            x.close(cut=n-6)
        x.end()
        assert r['cut']==snap(L,24,x.u,x.k) and x.u+x.k==16+n
        x.begin(24,x.u,x.k,peer=True)
        x.select()
        step('outbox','f2')
        if n==1:
            x.offer()
        if n<6:
            x.take()
        if n<8:
            x.close()
        x.stop()
        x.end()
        assert (x.u,x.k)==(18,6) and sum(sum(w) for w in x.w)==8-n
    elif kind=='changed':
        x.begin(24,14,4,peer=True)
        if r['at']=='y':
            step('review','f8')
        x.take(False)
        step('halt',r['at'],msg=CHANGE)
        x.end()
        x.begin(24,16,6)
        x.stop()
        x.end()
    elif kind=='rewind':
        for k in (4,6,4):
            x.begin(24,14,k,peer=True)
            x.select()
            step('outbox','f2')
            x.take()
            x.close()
            x.stop()
            x.end()
            assert (x.u,x.k)==(18,6) and x.w[1]==[2,6-k]
    else:
        assert kind=='rejoin'
        assert [(a,n) for a,n,t in r['inputs']]==[(a,0 if a in ('refuse','replay') else 4) for a in ACTIONS]
        assert all(t>0 for a,n,t in r['inputs'])
        x.begin(0,0,0,'shift',peer=True)
        step('checked',CHECKED)
        step('intake',INTAKE,events=24)
        step('outbox','f2')
        for i in (1,2,3):
            x.offer()
            x.take()
            x.close(drop=i==3)
        x.end()
        assert (x.n,x.u,x.k)==(24,16,6)
        x.begin(24,16,6)
        step('review','f8')
        step('withdraw','esc')
        step('review','f8')
        x.stop()
        x.end()
        x.begin(24,16,6,peer=True)
        x.select()
        step('outbox','f2')
        x.close()
        x.stop()
        x.end()
        assert x.w==[[0,0,2],[0,0]]
        x.begin(24,18,6,'shift',peer=True)
        step('original','f8')
        step('outbox','f2')
        x.offer()
        x.take()
        x.close()
        x.stop()
        x.end()
        assert (x.n,x.u,x.k)==(24,24,8)
    assert x.i==len(r['boots']) and next(x.events,None) is None

def audit(first,second):
    cold,rows=([json.loads(line) for line in p.read_text().splitlines()] for p in (first,second))
    labels=[r['label'].encode() for r in cold+rows]
    assert all(re.fullmatch(b'[A-F0-9]{8}',L) for L in labels)
    assert len(labels)==len(set(labels))==62
    plan=[('inspect',n,12) for n in range(8,13)]+[('review',24,u) for u in range(12,19)]
    plan+=[('original',n,12) for n in range(8,13)]+[('original',24,16)]
    plan+=[(m,24,16) for m in 'missing0 missing1 missing2 wrong conflict damaged gap'.split()]+[('ahead',8,13)]
    for r,expected in zip(cold,plan,strict=True):
        inspection(r,r['label'].encode(),*expected)
    assert [r['kind'] for r in rows]==['rejoin','changed','changed','rewind']+['handoff']*8+['incident']*24
    assert [r['at'] for r in rows[1:3]]==['f8','y']
    assert [r['phase'] for r in rows[4:12]]==list(range(1,9))
    assert [(r['event'],r['phase']) for r in rows[12:]]==[(i,j) for i in range(1,7) for j in range(1,5)]
    for i,r in enumerate(rows):
        try:
            verify(r,r['label'].encode())
        except Exception:
            print('failed recovery record',i+1,file=sys.stderr)
            raise
    allboots=[b for r in rows for b in r['boots']]
    counts_by_role=Counter(b['side'] for b in allboots)
    print('cold',len(cold),'continuation',len(allboots),'total',len(cold)+len(allboots),'events',sum(len(r['events']) for r in rows))
    print('all cold boots read-only; 8 refused; 2 stale confirmations stopped; 24 incident and 8 handoff cuts recovered')
    print('continuation boots',dict(counts_by_role),'operator keys',sum(len(b['keys']) for b in allboots))
    for side in ('shift','recovery','peer'):
        print(side,'median ready ms',round(median(b['ready'] for b in allboots if b['side']==side)/1e6,2))
    boots=rows[0]['boots']
    print('rejoin: boots',len(boots),'keys',sum(len(b['keys']) for b in boots),
          'tx',sum(len(b['tx'])//2 for b in boots),'sector writes',sum(sum(b['writes']) for b in boots))
    print('private writes after rollback: mailbox only 0, both 2 (repeat)')

if __name__=='__main__':
    assert len(sys.argv)==3
    audit(*map(Path,sys.argv[1:]))
