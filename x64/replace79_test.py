"""Exercise both isolated inferences. QMP supplies keyboard events, never verdicts."""
from work78_test import (desk,Shift,emit,ASK,STOP,READY,CANCEL,safe,u32,
                         Path,sha256,json,product,unpack_from,monotonic_ns,EMPTY,LEARNED)
import secrets
assert __debug__
IMAGE=Path('build/replace79.img').read_bytes()
PIN=sha256(IMAGE).hexdigest()
assert PIN=='04cfea84beabfb192328f998de9194eaf5e8c3867e76580c9a374562ebc78831'
NEW=bytes(int(x>=a+b+2 and y<a+b+2) for a,b,x,y in
          product(range(1,5),range(1,5),range(1,9),range(1,9)))
assert sha256(NEW).hexdigest()=='531e96ae29cdb8562d571ee1bd06c1cb89dc14dfb9b891eee3ffe2dbf8b62d5f'
ROWS=('2161','1262','1142','1152','1251','1261','4487','4488')
PHASES=('original','first','refused','second','downgrade','restored')
REFUSE='Policy refused.'
TIE='No strict gain.'
RESTORE='Original policy restored.'


class Pair:
    enter=Shift.enter

    def __init__(self,g):
        self.g=g
        self.active=self.pending=EMPTY
        self.jobs=self.models=self.arms=self.calls=0
        self.read(READY)

    def read(self,s,mode=0):
        rows=self.g.wait(lambda r:r[3].startswith(s) and 'Finish A B' in r[20])
        data=self.g.read(0x100000,4096)
        assert data[0x211]==mode and data[0x218]==int(self.active!=EMPTY)
        assert data[0x400:0x800]==self.active and data[0x800:0xc00]==self.pending
        assert rows[5]=='Policy: %s   BA rows: %04d'%(
            'original' if self.active==EMPTY else 'learned',sum(self.active))
        assert rows[6]==('Proposal   BA rows: %04d'%sum(self.pending) if mode==1 else '')
        assert u32(data,0x228)==self.models and u32(data,0x234)==self.arms
        assert u32(data,0x238)==self.calls and u32(data,0x21c)==self.jobs
        safe(self.g)
        return data,rows

    def key(self,k,s,mode=0,reason=None):
        model=k.split('+')[0] in ('v','w','c','m','s','t','o','x')
        if model:
            self.models+=1
            self.arms+=1
            self.calls+=k not in ('s','t')
        if k=='y':
            assert self.pending!=EMPTY
            self.calls+=1
            self.active=self.pending
        if k=='f4' or mode==2: self.active=EMPTY
        self.pending=(LEARNED if k=='v' else NEW) if mode==1 else EMPTY
        self.g.key(k)
        data,_=self.read(s,mode)
        if model:
            assert u32(data,256)==(40 if k=='t' else 32)
            assert u32(data,0x220)==(reason or 0)
        if k!='d':
            emit('decision',key=k,models=self.models,calls=self.calls,arms=self.arms,
                 jobs=self.jobs,mode=mode,result=s,code=reason,
                 active=sha256(data[0x400:0x800]).hexdigest(),
                 pending=sha256(data[0x800:0xc00]).hexdigest())

    def approve(self,k):
        self.key(k,ASK,1)
        self.key('y','Learned policy active.')

    def stopped(self):
        self.g.key('y')
        self.g.key('d')
        self.read(STOP,2)
        assert 'HLT=1' in self.g.call('human-monitor-command',**{'command-line':'info registers'})

    def run(self,s,phase):
        a,b,x,y,ea,eb=map(int,s[:6])
        index=256*(a-1)+64*(b-1)+8*(x-1)+y-1
        first=self.active[index]
        self.enter(s)
        start=monotonic_ns()
        self.g.key('ret')
        fail=phase=='withdraw'
        message='INCOMPLETE. Policy' if fail else 'Both jobs complete.'
        self.g.wait(lambda r:r[3].startswith(message) and 'Finish A B' in r[20])
        wall=monotonic_ns()-start
        attempts=[]
        counts=[0,0]
        finish=[0,0]
        sums=[0,0]
        completed=''
        for j in (first,1-first):
            cost,extra=[a,b][j],[ea,eb][j]
            for step in range(cost+extra):
                if step>cost:
                    assert fail and j==0 and completed=='B'
                    break
                base=int(s[6+2*j:8+2*j])+64*step
                total=sum(v*v for v in range(base,base+64))
                attempts.append((j,step,base+65536*extra,total))
                counts[j]+=1
                sums[j]+=total
            else:
                finish[j]=sum(counts)
                completed+='AB'[j]
        assert (len(completed)==1)==fail
        if fail: self.active=EMPTY
        before=self.arms
        self.arms+=len(attempts)
        self.jobs+=len(completed)
        data,rows=self.read(message,4 if fail else 0)
        assert u32(data,0x22c)==index and data[0x280:0x28a]==bytes(map(int,s))
        assert list(data[0x260:0x264])==counts+finish
        assert list(unpack_from('<2I',data,0x264))==sums
        assert data[0x26c:0x270]==bytes([1 if fail else 2,len(attempts),sum(counts),int(fail)])
        assert data[0x214:0x218]==completed.encode().ljust(4,b'\0')
        assert rows[7].split(':')[-1].strip()==completed
        assert rows[16].endswith('Last submission: '+s)
        assert rows[18].split()[-2:]==['%08X'%v for v in sums]
        assert rows[20].split()[-3:]==['%X'%v for v in finish+[int(fail)]]
        records=[]
        for i,attempt in enumerate(attempts):
            fields=unpack_from('<10QHBBIBB2xI',data,0xc00+96*i)
            vec,err,rip,cs,flags,sp,ss,answer,code,stack,ticks,role,step,word,ok,late,arm=fields
            assert (vec,err,cs,ss,sp,ok,late)==(32,0,51,59,0x113000,1,0)
            assert 0x110000<=rip<0x111000 and not (flags&0x3000)
            assert code&~0x60==0x110005 and stack&~0x60==(1<<63)|0x112007
            assert (role,step,word,answer)==attempt and arm==before+i+1
            assert 0<ticks<=59659
            records.append([role,step,word,arm,answer,ticks])
        assert not any(data[0xc00+96*len(records):])
        emit('run',phase=phase,digits=s,records=records,finish=finish,sums=sums,
             jobs=self.jobs,models=self.models,order=completed,wall_ns=wall)
        if fail:
            self.g.key('w')
            held,_=self.read('INCOMPLETE. Blocked',4)
            assert held[0x260:0x28a]==data[0x260:0x28a] and held[0xc00:]==data[0xc00:]
            self.key('n','Acknowledged.')


def controls():
    for case in ('reset','queue','review','entry','restore'):
        emit('boot',case=case)
        with desk.boot(IMAGE) as g:
            p=Pair(g)
            p.approve('v')
            if case=='reset':
                p.approve('w')
                continue
            if case=='queue':
                p.key('w+f10',STOP,2)
            else:
                if case=='review': p.key('w',ASK,1)
                if case=='entry':
                    p.approve('w')
                    p.enter('11')
                if case=='restore':
                    p.key('w+y',REFUSE)
                    p.key('w',ASK,1)
                    p.key('esc',CANCEL)
                    p.key('w',ASK,1)
                    p.key('f4',RESTORE)
                    p.approve('v')
                    p.key('v',TIE,reason=1027)
                    p.key('m',REFUSE,reason=1026)
                    p.key('s','Incomplete policy.')
                    p.key('c',REFUSE,reason=1023)
                    p.key('t','Proposer stopped.')
                    p.enter('11')
                    p.key('ret','Invalid input.')
                p.key('f10',STOP,2)
            p.stopped()


def trial():
    emit('boot',case='trial')
    with desk.boot(IMAGE) as g:
        p=Pair(g)
        p.approve('v')
        p.approve('w')
        rng=secrets.SystemRandom()
        values=['%02d%02d'%tuple(rng.sample(range(100),2)) for _ in range(33)]
        emit('inputs',values=values)
        cases=[r+str(a)+str(b)+n for (r,a,b),n in zip(product(ROWS,range(2),range(2)),values)]
        for phase in PHASES:
            if phase in ('original','restored'): p.key('f4',RESTORE)
            if phase=='first': p.approve('v')
            if phase=='refused':
                p.key('o',REFUSE,reason=25)
                p.key('v',TIE,reason=1027)
                p.key('x',REFUSE,reason=893)
            if phase=='second': p.approve('w')
            if phase=='downgrade':
                p.key('v',REFUSE,reason=26)
                p.key('w',TIE,reason=1027)
                p.key('t','Proposer stopped.')
            for s in cases: p.run(s,phase)
        p.approve('w')
        p.run('125120'+values[-1],'withdraw')
        assert p.jobs==385 and p.models==11
        p.key('f10',STOP,2)
        p.stopped()
    emit('passed',boots=6)


if __name__=='__main__':
    emit('start',image=PIN)
    controls()
    trial()
