"""Independent wire oracle: incident inputs and grant count -> complete pair."""
from hashlib import sha256
from itertools import product

assert __debug__
IDS=('AXIOM82-BASE-0000001','AXIOM82-KEEP-0000001')
SIZE=1<<20
MARKERS=tuple((k+' DISPOSABLE QEMU ONLY 82').encode().ljust(512,bytes(1)) for k in IDS)
ZERO=tuple(m.ljust(SIZE,bytes(1)) for m in MARKERS)
TRACE='B00C A09F B09D A10C A10C A10V B10D A11V'
CASES={
 'gap':('1141','A09F B00C','v'),
 'timing':('1251','B00C B01V A09F','w'),
 'fallback':('1141','A09F B00C B01V','v'),
 'mixed':('2373','A01F B02C B03F B04V A02V','w'),
 'compat':('4387',TRACE,''),
 'stale':('4487','A01V B02D A03C B03C A02F B04F A04V B05V',''),
 'full':('4488','A00F B01C A02C B01C A00V B02D A03V B03F A04D B99V',''),
 'early':('1141','B00C A09F','v'),
}
ACTIONS=('quiet','replay','hold','open','escalate','recover','update','refuse')
INPUTS={**CASES,'over-a':('1142','A01F A02C A03V B01F',''),
                'over-b':('1142','B01F B02C B03V A01F','w')}


def digest(bodies):
    return [sha256(b).hexdigest() if b is not None else None for b in bodies]


def record(name,sections,manual=0,lab=0):
    """sections counts intent/result pairs of sectors on EACH drive.
    manual is the first grant under explicit operator AB, 1-based."""
    row,events,model=INPUTS[name]
    a,b,x,y=map(int,row)
    jobs=events.split()
    roles=['AB'.index(e[0]) for e in jobs]
    slots=[[j,int(e[1:3]),'VFCD'.index(e[3]),0,0,0,0,0] for j,e in zip(roles,jobs)]
    n=len(slots)
    assert 0<=sections<=2*n and (not manual or 2<=manual<=n)
    request=int(x>=a+b+2 and (model=='v' and b<=y<a+b or model=='w' and y<a+b+2))
    def loss(first):
        available=set()
        times=[]
        for tick,pos in enumerate(sorted(range(n),key=lambda k:roles[k]^first),1):
            available.add(pos)
            while len(times) in available:
                j=roles[len(times)]
                times.append(max(0,tick-(x,y)[j]))
        return times
    veto=next((k for k,(orig,alt) in enumerate(zip(loss(0),loss(1)),1) if request and alt>orig),0)
    first=request if not veto else 0
    state=bytearray(168)
    state[:2]=bytes([1,0])
    state[2]=n
    state[7]=first
    state[10:14]=bytes([3,3,roles.count(0),roles.count(1)])
    state[18:26]=bytes([a,b,x,y,lab,0,veto,request])
    seen=[{},{}]
    indices=[]
    notices=[]
    wire=b''
    for i in range(1,sections+1):
        step=(i+1)//2
        change=manual if manual and step>=manual else 0
        if i%2:
            priority=0 if change else first
            pos=min((k for k in range(n) if k not in indices),key=lambda k:roles[k]!=priority)
            indices.append(pos)
            state[6]=pos
        else:
            assert not lab or step!=(lab-1)//3+1
            j,run,sig=slots[pos][:3]
            old=state[10+j]
            if run in seen[j]: action=1 if seen[j][run]==sig else 7
            elif run<max(seen[j],default=-1): action=1
            else:
                seen[j][run]=sig
                state[8+j]=run+1
                action=((0,3,3,2),(5,0,4,2),(5,6,0,2),(0,3,3,2))[old][sig]
                if sig!=3: state[10+j]=sig
            slots[pos][3:]=[action+1,step,0,int(action not in (1,7)),state[10+j]]
            state[14+j]+=1
            if state[14+j]==roles.count(j): state[16+j]=step
            state[4]=state[5]=step
            if step==n: state[0]=2
            for p in range(state[3],n):
                v=slots[p]
                if not v[3]: break
                state[3]+=1
                v[5]=max(s[4] for s in slots[:p+1])
                if v[3] in (4,5,6,7): notices.append([v[0],v[1],v[3]-1,v[5]])
            state[23]=len(notices)
        state[32:112]=bytes(sum(slots,[])).ljust(80,bytes(1))
        state[128:]=bytes(sum(notices,[])).ljust(40,bytes(1))
        sector=(b'AX82LOG1'+bytes([i,change,pos,i//2])+bytes(k+1 for k in indices)).ljust(24,bytes(1))
        sector=(sector+state).ljust(256,bytes(1))
        wire+=sector+bytes(255-v for v in sector)
    return tuple((m+wire).ljust(SIZE,bytes(1)) for m in MARKERS),bytes(state)


def cuts():
    """Recount the cost of *silent* AB resumption without using a guest."""
    counts=[0]*5
    for n in range(2,11):
        for roles in product((0,1),repeat=n):
            a,b=roles.count(0),roles.count(1)
            if not (1<=a<=5 and 1<=b<=5): continue
            ab=sorted(range(n),key=roles.__getitem__)
            ba=ab[a:]+ab[:a]
            for u,v in product((a,a-1),(b,b-1)):
                if not (1<=u<=4 and 1<=v<=4): continue
                for x,y in product(range(u+v+2,9),range(1,u+v+2)):
                    def assess(order):
                        done=[0,0]
                        review=[]
                        for pos,j in enumerate(roles):
                            done[j]=order.index(pos)+1
                            review.append(max(0,max(done)-(x,y)[j]))
                        return [max(0,done[0]-x),max(0,done[1]-y)],review
                    orig=assess(ab)
                    keep=assess(ba)
                    if any(p>q for p,q in zip(keep[1],orig[1])): continue
                    counts[0]+=1
                    for k in range(1,n):
                        counts[1]+=1
                        counts[2]+=int(set(ba[:k])!=set(range(k)))
                        new=assess(ba[:k]+[r for r in ab if r not in ba[:k]])
                        for index in range(2):
                            assert all(p<=q for p,q in zip(new[index],orig[index]))
                            counts[3+index]+=int(any(p>q for p,q in zip(new[index],keep[index])))
    assert counts==[6116,31080,18955,9412,6946]
    print('host only: schedules, cuts, hidden, worse job and review vs continuation',counts)


if __name__=='__main__': cuts()

def invalid():
    """Two otherwise matching journals can still describe impossible work."""
    pair=record('gap',2)[0]
    other=record('early',2)[0]
    for i in range(2):
        for label,value in (('absent',None),('stale',ZERO[i]),('different',other[i]),
                            ('marker',bytes(512)+pair[i][512:])):
            yield label+str(i),tuple(value if j==i else p for j,p in enumerate(pair)),IDS
    yield 'swapped',pair[::-1],IDS
    yield 'serial',pair,IDS[::-1]
    for label,lba,field in (
        ('magic',1,0),('sequence',1,8),('switch',1,9),('chosen',1,10),
        ('order',2,12),('ineligible',1,24+20),('request',1,24+25),
        ('guard',2,24+24),('bad-role',1,24+32),('action',2,24+43),
        ('front',2,24+3),('false-review',2,24+45),('count',2,24+23),
        ('summary',2,24+10),('false-notice',2,24+128),('padding',2,252)):
        def flip(b):
            x=bytearray(b)
            mask={'bad-role':2,'ineligible':7}.get(label,1)
            for off in (0,256): x[512*lba+field+off]^=mask
            return bytes(x)
        yield label,tuple(map(flip,pair)),IDS
    yield 'tear',tuple(p[:1357]+bytes(SIZE-1357) for p in pair),IDS
    yield 'hole',tuple(p[:512]+bytes(512)+p[1024:] for p in pair),IDS
    full=record('gap',4)[0]
    yield 'excess',tuple(p[:2560]+p[512:1024]+p[3072:] for p in full),IDS
