"""Read-only QEMU guest. Only keyboard events enter; inspect returns, not proposals."""
from pathlib import Path
from hashlib import sha256
from struct import unpack_from
from time import monotonic_ns
from itertools import product
import json,secrets,sys
import desk_test as desk

assert __debug__
IMAGE=Path('build/work78.img').read_bytes()
PIN=sha256(IMAGE).hexdigest()
assert PIN=='9754cf09a256cad70c3319bc69ec910fcae34dfed194007a2575e9430eb1c3ba'
EMPTY=bytes(1024)
LEARNED=bytes(int(a+b+2<=x and b<=y<a+b) for a,b,x,y in
              product(range(1,5),range(1,5),range(1,9),range(1,9)))
assert sha256(LEARNED).hexdigest()=='0089089b959dec6291bbd8ccce128bc11d459a03efdb80d0f8ebc03a8a70bd0e'
ROWS=('2161','1262','4488','4487')
assert [sum(map(int,r))%2 for r in ROWS]==[0,1,0,1]
ASK='All 4096 checks passed.'
READY='Baseline ready.'
ENTRY='Type 10 digits'
STOP='STOPPED.'
CANCEL='Cancelled.'
PHASES=('original','approved','rejected','restored')


def emit(kind,**d):
    print(json.dumps(dict(kind=kind,**d),sort_keys=True,separators=(',',':')),flush=True)


def draw():
    # Called after activation. Random data, not an unseen cost/deadline domain.
    return ['%02d%02d'%tuple(secrets.SystemRandom().sample(range(100),2)) for _ in range(24)]


def u32(b,i):
    return int.from_bytes(b[i:i+4],'little')


def safe(g):
    pt=unpack_from('<2048Q',g.read(0x1000,16384))
    assert not any(x&4 for x in pt) and not pt[1536+272] and not pt[1536+274]
    assert not any(g.read(0x110000,4096)) and not any(g.read(0x112000,4096))


class Shift:
    def __init__(self,g):
        self.g=g
        self.active=False
        self.models=self.arms=self.jobs=0
        self.read(READY)
        safe(g)

    def read(self,s,mode=0):
        rows=self.g.wait(lambda r:r[3].startswith(s) and 'Finish A B' in r[20])
        data=self.g.read(0x100000,4096)
        assert data[0x211]==mode and data[0x218]==int(self.active)
        assert data[0x400:0x800]==(LEARNED if self.active else EMPTY)
        assert data[0x800:0xc00]==(LEARNED if mode==1 else EMPTY)
        assert rows[5]=='Policy: '+('learned' if self.active else 'original')
        assert u32(data,0x228)==self.models and u32(data,0x234)==self.arms
        assert u32(data,0x21c)==self.jobs
        return data,rows

    def key(self,k,s,mode=0):
        if k in ('v','c','t'):
            self.models+=1
            self.arms+=1
        if k=='y':
            self.active=True
        if k in ('f4','f10'):
            self.active=False
        self.g.key(k)
        data,rows=self.read(s,mode)
        if k in ('v','c','t'):
            assert u32(data,256)==(40 if k=='t' else 32)
            if k=='c':
                assert u32(data,0x220)==1023
        return data

    def activate(self):
        self.key('v',ASK,1)
        self.key('y','Learned policy active.')
        safe(self.g)

    def enter(self,s):
        self.key('d',ENTRY,3)
        self.g.type(s)
        self.g.wait(lambda r:r[16].startswith('Entry: '+s) and 'Finish A B' in r[20])

    def run(self,s,phase):
        a,b,x,y,ea,eb=map(int,s[:6])
        inputs=[int(s[6:8]),int(s[8:])]
        ix=256*(a-1)+64*(b-1)+8*(x-1)+y-1
        first=LEARNED[ix] if self.active else 0
        self.enter(s)
        before=self.arms
        start=monotonic_ns()
        self.g.key('ret')
        fail=max(ea,eb)>1
        message='INCOMPLETE. Policy' if fail else 'Both jobs complete.'
        self.g.wait(lambda r:r[3].startswith(message) and 'Finish A B' in r[20])
        ns=monotonic_ns()-start
        # Compute expected values only after guest completion or withdrawal.
        attempts=[]
        counts=[0,0]
        finish=[0,0]
        sums=[0,0]
        completed=''
        reason=0
        for j in [first,1-first]:
            cost,extra=[a,b][j],[ea,eb][j]
            for step in range(cost+extra):
                if step>cost:
                    reason=1
                    break
                base=inputs[j]+64*step
                value=sum(k*k for k in range(base,base+64))
                attempts.append((j,step,base+65536*extra,value))
                if extra>=3:
                    reason=extra-1
                    break
                counts[j]+=1
                sums[j]+=value
            if reason:
                break
            finish[j]=sum(counts)
            completed+='AB'[j]
        assert bool(reason)==fail
        if fail:
            self.active=False
        self.arms+=len(attempts)
        self.jobs+=len(completed)
        data,r=self.read(message,4 if fail else 0)
        assert u32(data,0x22c)==ix and data[0x280:0x28a]==bytes(map(int,s))
        assert list(data[0x260:0x264])==counts+finish
        assert list(unpack_from('<2I',data,0x264))==sums
        assert data[0x26c:0x270]==bytes([1 if fail else 2,len(attempts),sum(counts),reason])
        assert data[0x214:0x218]==completed.encode().ljust(4,b'\0')
        assert r[7].split(':')[-1].strip()==completed
        assert r[16].endswith('Last submission: '+s)
        assert r[18].split()[-2:]==['%08X'%v for v in sums]
        assert r[20].split()[-3:]==['%X'%v for v in finish+[reason]]
        safe(self.g)
        records=[]
        for i,(j,step,arg,value) in enumerate(attempts):
            fields=unpack_from('<10QHBBIBB2xI',data,0xc00+96*i)
            vec,err,rip,cs,flags,sp,ss,answer,code,stack,ticks,role,index,word,ok,late,arm=fields
            assert cs==51 and ss==59 and sp==0x113000 and 0x110000<=rip<0x111000
            assert not (flags&0x3000) and err==0
            assert code&~0x60==0x110005 and stack&~0x60==(1<<63)|0x112007
            assert (role,index,word,arm)==(j,step,arg,before+i+1)
            condition=arg>>16
            assert vec=={4:6,5:40}.get(condition,32)
            assert answer==(0 if condition>=4 else value+int(condition==3))
            assert ok==int(condition<3)
            if condition<5:
                assert late==0 and 0<ticks<=59659
            records.append([role,index,arm,vec,answer,ok,ticks])
        assert not any(data[0xc00+96*len(records):])
        emit('run',phase=phase,digits=s,records=records,finish=finish,sums=sums,reason=reason,
             jobs=self.jobs,models=self.models,order=completed,wall_ns=ns)
        if fail:
            for key in ('d','y','f4','v'):
                self.g.key(key)
                if key!='d':
                    # Synchronize with another command that cannot trigger work.
                    self.g.wait(lambda r:r[3].startswith('INCOMPLETE. Blocked'))
                held,_=self.read('INCOMPLETE. Blocked',4)
                assert held[0x260:0x28a]==data[0x260:0x28a] and held[0xc00:]==data[0xc00:]
            ack=self.key('n','Acknowledged.')
            assert ack[0x260:0x28a]==data[0x260:0x28a] and ack[0xc00:]==data[0xc00:]
        return data


def stop_tests():
    for pending in ['entry','proposal','held','boot']:
        with desk.boot(IMAGE) as g:
            sh=Shift(g)
            sh.activate()
            if pending=='boot':
                continue
            if pending=='entry':
                sh.enter('1141')
            elif pending=='proposal':
                sh.key('v',ASK,1)
            else:
                sh.run('1141021534','stop-control')
                sh.activate()
                sh.enter('1141021534')
                g.key('ret')
                g.wait(lambda r:r[3].startswith('INCOMPLETE. Policy'))
                sh.active=False
                sh.arms+=2
            before=g.read(0x100260,48)
            sh.key('f10',STOP,2)
            g.key('y')
            sh.read(STOP,2)
            assert 'HLT=1' in g.call('human-monitor-command',**{'command-line':'info registers'})
            assert before==g.read(0x100260,48)
            safe(g)
    with desk.boot(IMAGE) as g:
        sh=Shift(g)
        assert not any(g.read(0x100260,48))
        sh.key('v',ASK,1)
        sh.key('esc',CANCEL)
        sh.activate()
        sh.enter('11')
        sh.key('ret','Invalid input.')
        for value in ('0','15','110','1149','11416','11410000111'):
            sh.key('d',ENTRY,3)
            g.type(value)
            sh.read('Invalid input.')
        sh.enter('1141001534')
        sh.key('esc',CANCEL)
        sh.key('t','Proposer stopped.')
        sh.run('1141001534','lost-model')
        sh.key('f10',STOP,2)
    emit('controls',boots=5,invalid=7,stops=4)


def trial(draws):
    emit('start',image=PIN)
    with desk.boot(IMAGE) as g:
        sh=Shift(g)
        sh.activate()
        draws=draws or draw()
        assert len(draws)==24 and all(len(n)==4 and n.isascii() and n.isdigit() for n in draws)
        emit('inputs',values=draws)
        cases=[r+str(a)+str(b)+n for (r,a,b),n in zip(product(ROWS,range(2),range(2)),draws)]
        for phase in PHASES:
            if phase in ('original','restored'):
                sh.key('f4','Original policy restored.')
            elif phase=='approved':
                sh.activate()
            else:
                sh.key('c','Policy refused.')
            for s in cases:
                sh.run(s,phase)
        for i,(fault,who) in enumerate(product(range(2,6),range(2))):
            sh.activate()
            # The learned row runs B first. Apply each error at both positions.
            sh.run('1141'+(str(fault)+'0' if who else '0'+str(fault))+draws[16+i],
                   'second' if who else 'first')
        sh.key('f10',STOP,2)
    emit('passed',boots=1)


if __name__=='__main__':
    if sys.argv[1:]==['--controls']:
        stop_tests()
    else:
        assert len(sys.argv) in (1,2)
        stop_tests()
        trial(None if len(sys.argv)==1 else json.loads(Path(sys.argv[1]).read_text()))
