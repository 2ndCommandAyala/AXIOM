"""Recount the fixed offline shift from evidence alone; no guest imports."""
import json,re,sys
from pathlib import Path
from statistics import median
from hashlib import sha256

assert __debug__
EVENTS=[(1,0,2,19),(0,9,1,11),(1,9,3,18),(0,10,2,20),(1,10,3,18),(0,11,0,5)]
NOTICES=[(1,0,3),(0,9,3),(0,10,4),(0,11,5)]
ACTIONS='open open hold escalate replay refuse hold recover'.split()
PINS={'shift':'c52f7bd2ec3acdae73cfe8141d51cb9d4ab45dff5990561f816225a2f0f464f1',
      'peer':'232e6edaa6e1828b30e8506ffe1e397a3ccf53d100f6e76b200b4883f86f55fe',
      'rescue':'8a0250cc80baf044f9f2269d6db5955b94617a422bbeb5e893f0363ff826f69e'}


def checksum(label,name,body):
    header=('AXIOM76-'+name+'-0000001 DISPOSABLE QEMU ONLY 76').encode()
    return sha256((header.ljust(504,b'\0')+label+body).ljust(1<<20,b'\0')).hexdigest()


def encode(rows):
    return bytes(x+1 for r in rows for x in r)


def sealed(body):
    return body+bytes(x^255 for x in body)


def history(label,n,archive=False):
    out=[]
    for name,role in ([('SAFE',b'SAFE')] if archive else [('BASE',b'EVNT'),('KEEP',b'KEEP')]):
        b=b''
        for i in ([n] if archive else range(1,n+1)):
            block=b'AX76'+role+bytes([i])+encode(EVENTS[:i])
            b+=sealed(block.ljust(480,b'\0')+label+bytes(23)+b'\x76')
        out.append(checksum(label,name,b))
    return out[0] if archive else out


def mailbox(label,n):
    b=b''
    for rank in range(1,5):
        for stage in (b'SEND',b'TAKE',b'RCPT'):
            block=b'AX76'+stage+label+bytes([rank])+encode(NOTICES[:rank])
            b+=sealed(block.ljust(511,b'\0')+b'\x76')
    return checksum(label,'MAIL',b[:512*n])


def reply(label,i):
    return (b'AX76'+label+bytes([i,*NOTICES[i-1]])).hex()


def audit(path):
    rows=iter(json.loads(line) for line in path.read_text().splitlines())
    seen=set()
    total=[0]*3
    def check(kind,reuse=None,**expected):
        row=next(rows)
        assert row['kind']==kind and expected.items()<=row.items(),(kind,expected)
        label=row['label'].encode()
        assert re.fullmatch(b'[A-Z0-9]{8}',label)
        assert label==reuse if reuse else label not in seen
        seen.add(label)
        return row,label
    def boots(k,counts):
        b=next(rows)
        assert b['kind']=='boots' and b['boots']==counts and b['group']==k
        if 'images' in b:
            assert b['images']==PINS
        for i,x in enumerate(counts):
            total[i]+=x
    times=[[],[],[],[],[],[]]
    for active,loss in ((True,False),(False,False),(True,True),(False,True)):
        r,L=check('trial',checked=active,loss=loss)
        assert len(r['boots'])==1+loss
        for pair in r['boots']:
            for i,v in enumerate(pair):
                assert v>0
                times[i].append(v)
        assert [a[:2] for a in r['inputs']]==[[x,0 if x in ('refuse','replay') else 4] for x in ACTIONS]
        for _,_,v in r['inputs']:
            assert v>0
            times[2].append(v)
        seq=[(1,6,4,2),(2,12,8,4)]
        seq+=([(3,16,10,6),(3,18,2,0),(4,24,6,2)] if loss else [(3,18,12,6),(4,24,16,8)])
        assert len(r['records'])==len(seq)
        for (i,raw,a,b,c,pos,s,t),item in zip(r['records'],seq):
            assert (i,pos,s,t)==item and reply(L,i)==raw
            assert (a==0)==(loss and pos==18) and (c==0)==(pos==16) and b>0
            for j,x in enumerate([a,b,c]):
                assert x>=0
                if x:
                    times[3+j].append(x)
        assert r['disks']==history(L,6)+[mailbox(L,24)]
    boots('trials',[6,6,0])
    for p in range(1,7):
        for i in range(1,5):
            r,L=check('cut',phase=p,rank=i)
            assert r['cut']==mailbox(L,6*(i-1)+p) and r['final']==mailbox(L,6*i)
            rx=sum(j in (3,4) for j in range(p+1,7))
            assert r['remaining']==[6-p-rx,rx]
        boots('m'+str(p),[4,8,0] if p in (3,4) else [8,4,0])
    for p in range(1,5):
        for i in range(1,7):
            r,L=check('incident',event=i,phase=p,remaining=[(4-p)//2,(5-p)//2])
            assert r['disks']==history(L,i)
        boots('e'+str(p),[12,0,0])
    for stage in ('OFFER','ACCEPT','RECEIPT','REPLY ONLY'):
        check('withdraw',stage=stage,side='shift' if stage in ('OFFER','RECEIPT') else 'peer',writes=0)
    check('rollback',writes=0)
    check('reply-refusal',bad=8,without_acceptance=1,writes=0)
    boots('withdraw',[8,6,0])
    check('media',sender=12,recipient=7,writes=0)
    boots('media',[12,7,0])
    L=None
    for n in (3,6):
        r,L=check('restore',L,events=n,refused=n==3,sectors=16 if n==3 else 18)
        assert r['archive']==history(L,n,True) and r['disks']==history(L,n)
    check('counterexample',L,repeated=reply(L,3),acceptance_writes=2)
    boots('restore',[3,2,4])
    assert not list(rows) and sum(total)==174
    for k,samples in zip(('sender','recipient','input','offer','answer','receipt'),times):
        print(k,len(samples),'median/max ms',round(median(samples)/1e6,2),round(max(samples)/1e6,2))
    print('boots',total,'total',sum(total),'32 decisions, 16 acceptances, 16 receipts, 2 lost replies, 48 cuts, 1 rollback counterexample')


if __name__=='__main__':
    audit(Path(sys.argv[1]))
