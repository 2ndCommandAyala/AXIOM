"""Reconstruct the five-boot interruption from the transcript, not the emulator driver."""
from pathlib import Path
import sys,json,re
sys.path.insert(0,str(Path(__file__).resolve().parent))
from audit104 import screen,snap,model

assert __debug__
IMAGE='ddf38b2ce11309e2a18e415425e5226b1c9e23ccaab117b6490f923d5c8a5739'
HALTED=['STOPPED   /   A save may be complete. Reboot and inspect before retrying.','F10 stop.']

def chain(x):
    L=x['label'].encode()
    assert re.fullmatch(b'[A-Z0-9]{8}',L)
    assert x['kind']=='chain' and len(x['boots'])==5 and len(x['events'])==28 and len(x['windows'])==4
    seq=iter(x['events'])
    for i,b in enumerate(x['boots']):
        assert b['image']==IMAGE and b['side']=='ordinary' and b['book'] is True and b['skip'] is None
        assert b['before']==snap(L,i,0,0) and b['after']==snap(L,min(4,i+1),0,0)
        assert b['tx']=='' and b['probes']==4
        assert 0<b['choice']<b['elapsed']-b['ready'] and b['ready']>0
        if i==4:
            assert b['keys']=='f8 y f7 f10'.split() and b['writes']==[0,0,0]
            end=['no-pending','halt']
        else:
            prefix='f8 y f7 y' if i else 'f8 y b 0 0 c'
            assert b['keys']==(prefix+' f10 f8 y f7 y').split()
            step=[1-i%2,i%2]
            left,right,written,receipt=x['windows'][i]
            assert b['writes']==step+[0] and left==right==written==step
            assert len(receipt)==10 and receipt[:5]==[0]*5 and receipt[6:]==[0,1,0,0]
            byte=receipt[5]
            if i<3:
                assert 0<byte<=65535 and byte&0xe1ff==0x0144
            else:
                # After the last seal: an ordinary prompt stop, not overlap.
                assert byte==0
            end=(['pending'] if i else [])+['halt','later']
        for op in ['inspect','f8','original']+end:
            j,k,w,s,t=next(seq)
            assert (i,op)==(j,k)
            done=k in ('halt','later')
            assert w==(b['writes'] if done else [0,0,0]) and s==b['after' if done else 'before']
            if k in ('inspect','f8'):
                assert t[-1]=='No task or rule selected. No automatic retry.'
                screen(L,i,0,t[:-1]+['No compiler. No selected rule. No automatic retry.'])
            elif k=='original':
                assert t==model(i)
            elif k=='pending':
                assert len(t)==3 and t[0].split()=='Job B Cycle/run: 0/0'.split() and t[1]=='CRITICAL'
                assert t[2].split()==f'Verified writes out of 4: {i}'.split()
            elif k=='no-pending':
                assert len(t)==3 and t[0]=='ORIGINAL POLICY   /   Local only'
                assert t[1].split()=='Decision: OPEN Events: 1 Proposals: 1'.split()
                assert t[2]=='Key in: job A/B, cycle digit, run digit, signal. Esc clears.'
            else:
                assert t==HALTED
    assert next(seq,None) is None
    return L

if __name__=='__main__':
    row,=Path(sys.argv[1]).read_bytes().splitlines()
    chain(json.loads(row))
    print('5 boots; 28 observations; 3 pending stops; 1 sealed event; no traffic')
