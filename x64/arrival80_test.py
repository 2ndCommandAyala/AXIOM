"""Drive only console keys. Inspect each verified grant, screen and private prefix."""
from replace79_test import (desk,Pair,emit,ASK,STOP,READY,CANCEL,safe,u32,
                            Path,sha256,json,product,unpack_from,monotonic_ns,
                            EMPTY,LEARNED,NEW,REFUSE,RESTORE,secrets,PHASES)
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'workflows/window'))
from reference80 import TRACE,monitor,observe

assert __debug__
IMAGE=Path('build/arrival80.img').read_bytes()
PIN=sha256(IMAGE).hexdigest()
assert PIN=='6a044c2b925e9ee40ec895a7a615d827c5dd6c79123eb85aa3e040246c5c5411'
STEP='Step verified.'
DONE='Shift complete.'
HELD='INCOMPLETE. Policy'
ENTRY='Enter header'
ACTIONS=monitor.ACTIONS+('refuse',)
LEVELS=monitor.SIGNALS[:3]+('unknown',)


def encode(events):
    return ''.join(str('AB'.index(e[0]))+e[1:3]+str('VFCD'.index(e[3])) for e in events)


def workload(a,b):
    cases=[]
    for row,ea,eb,rev in product(('1141','1142','1121'),range(2),range(2),range(2)):
        aa=['A%02dF'%a,'A%02dC'%(a+1)][:1+ea]
        bb=['B%02dC'%b,'B%02dV'%(b+1)][:1+eb]
        cases.append([row,bb+aa if rev else aa+bb])
    cases.extend([['1251',['A09F','B00C','B01F']],['1251',['B00C','B01F','A09F']],
                  ['4387',list(TRACE)],
                  ['4487',['A01V','B02D','A03C','B03C','A02F','B04F','A04V','B05V']]])
    return cases


class Shift80(Pair):
    def read(self,s,mode=0):
        rows=self.g.wait(lambda r:r[3].startswith(s) and 'No delivery' in r[23])
        data=self.g.read(0x100000,4096)
        assert data[0x211]==mode and data[0x218]==int(self.active!=EMPTY)
        assert data[0x400:0x800]==self.active and data[0x800:0xc00]==self.pending
        assert rows[5]=='Policy: %s   BA rows: %04d'%(
            'original' if self.active==EMPTY else 'learned',sum(self.active))
        assert rows[6]==('Proposal   BA rows: %04d'%sum(self.pending) if mode==1 else '')
        assert u32(data,0x228)==self.models and u32(data,0x234)==self.arms
        assert u32(data,0x238)==self.calls and u32(data,0x21c)==self.jobs
        safe(self.g)
        assert all(int.from_bytes(self.g.read(0x4000+i*8,8),'little')&~0x60==i*4096+1
                   for i in (16,17))
        return data,rows

    def enter(self,text):
        self.key('d',ENTRY,3)
        self.g.type(text)
        self.g.wait(lambda r:r[14]=='Input: '+text and r[3].startswith(ENTRY))

    def shift(self,row,events,phase,lab=0,stop=False):
        costs=list(map(int,row[:2]))
        index=256*(costs[0]-1)+64*(costs[1]-1)+8*(int(row[2])-1)+int(row[3])-1
        first=self.active[index]
        jobs=['AB'.index(e[0]) for e in events]
        ids=sorted(range(len(events)),key=lambda i:jobs[i]!=first)
        # Independent host transaction per arrival; answers do not enter guest.
        answers,proposed,state,n=observe(monitor.load_policy(),events)
        text=row+str(lab)+encode(events)
        self.enter(text)
        steps=[]
        own=[[],[]]
        last=[0,0]
        levels=[3,3]
        counts=[0,0]
        finish=[0,0]
        slots=[[j,int(e[1:3]),'VFCD'.index(e[3]),0,0,0,0,0] for j,e in zip(jobs,events)]
        units=attempts=front=0
        output=[]
        complete=''
        for step,i in enumerate(ids):
            j=jobs[i]
            fault=(lab-1)%3+1 if lab and step==(lab-1)//3 else 0
            over=counts[j]>costs[j]
            reason=1 if over else (0,2,4,3)[fault]
            action=ACTIONS.index(answers[i])
            target=HELD if reason else DONE if step==len(ids)-1 else STEP
            mode=4 if reason else 0 if target==DONE else 5
            start=monotonic_ns()
            self.g.key('ret' if not step else 'spc')
            want=units+int(not reason)
            self.g.wait(lambda r:r[3].startswith(target) and
                        r[15].partition(': ')[2].split()[:1]==['%X'%want])
            ns=monotonic_ns()-start
            history=b''.join(bytes(x) for x in own[j]).ljust(8,b'\0')
            _,run,signal=slots[i][:3]
            if not over:
                attempts+=1
                self.arms+=1
            if reason:
                self.active=EMPTY
            else:
                units+=1
                counts[j]+=1
                admitted=int(action not in (1,7))
                if admitted:
                    own[j].append((run+1,signal))
                    last[j]=run+1
                    if signal!=3: levels[j]=signal
                slots[i][3:]=[action+1,units,0,admitted,levels[j]]
                while front<len(slots) and slots[front][3]:
                    item=slots[front]
                    item[5]=units
                    if 4<=item[3]<=7: output.append([item[0],item[1],item[3]-1,units])
                    front+=1
                if counts[j]==jobs.count(j):
                    self.jobs+=1
                    finish[j]=units
                    complete+='AB'[j]
            d,r=self.read(target,mode)
            assert u32(d,0x22c)==index and r[14]=='Input: '+text
            assert r[7].partition(':')[2].strip()==complete
            assert d[0x2a0:0x2a6]==bytes([3 if reason else 2 if not mode else 1,reason,len(ids),front,units,attempts])
            assert d[0x2a7]==first and list(d[0x2a8:0x2ac])==last+levels
            assert list(d[0x2ae:0x2b2])==counts+finish
            assert d[0x2b7]==len(output)
            assert d[0x2c0:0x310]==bytes(sum(slots,[])).ljust(80,b'\0')
            assert d[0x320:0x348]==bytes(sum(output,[])).ljust(40,b'\0')
            assert r[15].partition(': ')[2].split()==['%X'%v for v in [units,front,len(output),*finish,reason]]
            lines=[events[k]+' '+answers[k]+' @%X'%slots[k][5] for k in range(front)]+['']*10
            assert r[16:21]==[(lines[k].ljust(40)+lines[k+5]).strip() for k in range(5)]
            record=[]
            if not over:
                assert d[0x2a6]==i and d[0x350:0x358]==history
                fields=unpack_from('<10QHBBIBB2xI',d,0xc00+96*(attempts-1))
                vec,err,rip,cs,flags,sp,ss,val,code,stack,ticks,role,pos,arg,ok,late,arm=fields
                assert (err,cs,ss,sp)==(0,51,59,0x113000)
                assert 0x110000<=rip<0x111000 and not (flags&0x3000)
                assert code&~0x60==0x110005 and stack&~0x60==(1<<63)|0x112007
                assert (role,pos,arg,arm)==(j,i,run+1+256*signal+65536*fault,self.arms)
                assert vec==(32,32,40,6)[fault] and ok==int(not fault)
                assert val==(action,action^1,0,0)[fault]
                if fault!=2: assert not late and 0<ticks<=59659
                record=[pos,vec,val,arm,ticks]
            assert not any(d[0xc00+96*attempts:])
            steps.append([record,front,len(output),ns])
            if stop:
                assert step==0 and not front
                self.key('f10',STOP,2)
                self.stopped()
                assert self.g.read(0x1002a0,176)==d[0x2a0:0x350]
                break
            if reason:
                self.g.key('spc')
                held,_=self.read('INCOMPLETE. Blocked',4)
                assert held[0x2a0:0x350]==d[0x2a0:0x350] and held[0xc00:]==d[0xc00:]
                self.key('n','Acknowledged.')
                break
        if not reason and not stop:
            assert len(complete)==2 and front==len(ids)
            assert {k:[a-1,LEVELS[b]] for k,a,b in zip('AB',last,levels)}==state
            assert sum(map(len,own))==n
            assert [('AB'[j],k,ACTIONS[a]) for j,k,a,t in output]==[v for _,v in proposed]
        emit('shift',phase=phase,row=row,events=events,steps=steps,finish=finish,
             lab=lab,reason=reason,order=complete,slots=slots,notices=output,models=self.models,
             jobs=self.jobs,arms=self.arms,levels=levels,last=last)


def controls():
    emit('boot',case='stop')
    with desk.boot(IMAGE) as g:
        p=Shift80(g)
        p.approve('v')
        p.shift('1141',['A09F','B00C'],'stop',stop=True)
    emit('boot',case='failures')
    with desk.boot(IMAGE) as g:
        p=Shift80(g)
        assert not any(g.read(0x1002a0,176))
        for text in ('1','0141000911002','1141000912002','1141000911004','2141000911002'):
            p.enter(text)
            p.key('ret','Invalid shift.')
        for lab in range(1,7):
            p.approve('w')
            p.shift('1142',['A09F','B00C'] if lab<=3 or lab==4 else ['B00C','A09F'],'failure',lab)
        for head in ('A','B'):
            p.approve('w')
            p.shift('1142',[head+'01F',head+'02C',head+'03V',('B' if head=='A' else 'A')+'01F'],'overrun')
        p.key('f10',STOP,2)
        p.stopped()


def trial():
    emit('boot',case='trial')
    with desk.boot(IMAGE) as g:
        p=Shift80(g)
        p.approve('v')
        p.approve('w')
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
    emit('start',image=PIN)
    controls()
    trial()
