"""Read actual guest slots before any acknowledgment. No host verdict enters the guest."""
from arrival80_test import (Shift80,encode,workload,monitor,observe,ACTIONS,LEVELS,
                            STEP,DONE,HELD,desk,emit,STOP,safe,u32,Path,sha256,json,
                            unpack_from,monotonic_ns,EMPTY,REFUSE,RESTORE,PHASES,secrets)
from domain81 import simulation
assert __debug__
IMAGE=Path('build/review81.img').read_bytes()
PIN=sha256(IMAGE).hexdigest()
assert PIN=='c7f8180216a6bb8e1ceb62d76903c083c4d4c3cd3afd51a1b3eecb58e90fb983'
MIXED=['A01F','B02C','B03F','B04V','A02V']


class Review(Shift80):
    def batch(self,phase,row,events,lab=0,stop=False):
        a,b,x,y=map(int,row)
        index=256*(a-1)+64*(b-1)+8*(x-1)+y-1
        ask=self.active[index]
        roles=['AB'.index(e[0]) for e in events]
        orig,alt=[simulation(roles,k,(x,y))[0] for k in (0,1)]
        veto=next((i for i,(u,v) in enumerate(zip(orig,alt),1) if ask and v>u),0)
        first=0 if veto else ask
        expected='Last shift: '+('BA declined. AB protects report (hex) %X'%veto if veto else
                                'BA passed the review check.' if first else 'AB requested and selected.')
        ids=sorted(range(len(events)),key=lambda i:roles[i]^first)
        actions,proposals,final,admitted=observe(monitor.load_policy(),events)
        text=row+str(lab)+encode(events)
        self.enter(text)
        times=[]
        seen=[[],[]]
        counts=[0,0]
        finish=[0,0]
        checked={}
        visible=0
        verified=attempts=0
        completed=''
        for step,i in enumerate(ids):
            j=roles[i]
            over=counts[j]>(a,b)[j]
            f=(lab-1)%3+1 if lab and step==(lab-1)//3 else 0
            reason=1 if over else (0,2,4,3)[f]
            target=HELD if reason else DONE if step+1==len(ids) else STEP
            start=monotonic_ns()
            self.g.key('spc' if step else 'ret')
            want=verified+int(not reason)
            self.g.wait(lambda r:r[3].startswith(target) and
                        r[15].partition(': ')[2].split()[:1]==['%X'%want])
            ns=monotonic_ns()-start
            if not over:
                self.arms+=1
                attempts+=1
            if reason:
                self.active=EMPTY
            else:
                verified+=1
                checked[i]=verified
                counts[j]+=1
                while visible in checked: visible+=1
                if counts[j]==roles.count(j):
                    finish[j]=verified
                    self.jobs+=1
                    completed+='AB'[j]
            d,r=self.read(target,4 if reason else 5 if target==STEP else 0)
            assert r[8]==expected and r[14]=='Input: '+text and r[7].partition(':')[2].strip()==completed
            assert u32(d,0x22c)==index and d[0x2a7]==first and d[0x2b8:0x2ba]==bytes([veto,ask])
            assert d[0x2a0:0x2a6]==bytes([3 if reason else 2 if target==DONE else 1,
                                        reason,len(ids),visible,verified,attempts])
            assert list(d[0x2ae:0x2b2])==counts+finish
            slots=[list(d[z:z+8]) for z in range(0x2c0,0x2c0+8*len(ids),8)]
            num=d[0x2b7]
            notices=[list(d[z:z+4]) for z in range(0x320,0x320+4*num,4)]
            assert not any(d[0x2c0+8*len(ids):0x310]+d[0x320+4*num:0x348])
            lines=['']*10
            for k,entry in enumerate(slots):
                assert entry[:3]==[roles[k],int(events[k][1:3]),'VFCD'.index(events[k][3])]
                if k not in checked:
                    assert not any(entry[3:])
                    continue
                assert entry[3:5]==[ACTIONS.index(actions[k])+1,checked[k]]
                assert entry[6]==int(actions[k] not in ('replay','refuse'))
                if k<visible:
                    assert entry[5]==max(checked[t] for t in range(k+1))
                    lines[k]=events[k]+' '+actions[k]+' @%X'%entry[5]
                else: assert entry[5]==0
            assert r[16:21]==[(lines[k].ljust(40)+lines[k+5]).strip() for k in range(5)]
            assert r[15].partition(': ')[2].split()==['%X'%v for v in [verified,visible,num,*finish,reason]]
            assert notices==[['AB'.index(job),run,ACTIONS.index(action),slots[pos][5]]
                             for pos,(job,run,action) in proposals if pos<visible]
            frame=[]
            if not over:
                assert d[0x2a6]==i
                assert d[0x350:0x358]==b''.join(seen[j]).ljust(8,bytes(1))
                fields=unpack_from('<10QHBBIBB2xI',d,0xc00+96*(attempts-1))
                vec,err,rip,cs,flags,sp,ss,val,code,stack,ticks,role,pos,arg,ok,late,arm=fields
                assert (err,cs,ss,sp)==(0,51,59,0x113000)
                assert 0x110000<=rip<0x111000 and not flags&0x3000
                assert code&~0x60==0x110005 and stack&~0x60==(1<<63)|0x112007
                run,signal=slots[i][1:3]
                assert (role,pos,arg,arm)==(j,i,run+1+256*signal+65536*f,self.arms)
                result=ACTIONS.index(actions[i])
                assert (vec,ok,val)==((32,32,40,6)[f],int(not f),(result,result^1,0,0)[f])
                if f!=2: assert not late and 0<ticks<=59659
                if slots[i][6]: seen[j].append(bytes([run+1,signal]))
                frame=[pos,vec,val,arm,ticks]
            assert not any(d[0xc00+96*attempts:])
            times.append([frame,d[0x2a3],num,ns])
            if reason or stop: break
        levels=list(d[0x2aa:0x2ac])
        last=list(d[0x2a8:0x2aa])
        if not reason and not stop:
            assert visible==len(events) and len(completed)==2
            assert sum(map(len,seen))==admitted
            assert {k:[a-1,LEVELS[b]] for k,a,b in zip('AB',last,levels)}==final
        emit('shift',phase=phase,row=row,events=events,lab=lab,request=d[0x2b9],
             veto=d[0x2b8],selected=d[0x2a7],steps=times,slots=slots,notices=notices,
             finish=finish,reason=reason,order=completed,levels=levels,last=last,
             jobs=self.jobs,arms=self.arms,models=self.models)
        if stop:
            assert verified==1 and not visible
            self.key('f10',STOP,2)
            self.stopped()
            assert self.g.read(0x1002a0,176)==d[0x2a0:0x350]
        elif reason:
            self.g.key('spc')
            held,_=self.read('INCOMPLETE. Blocked',4)
            assert held[0x2a0:0x350]==d[0x2a0:0x350] and held[0xc00:]==d[0xc00:]
            self.key('n','Acknowledged.')


def controls():
    emit('boot',case='stop')
    with desk.boot(IMAGE) as g:
        p=Review(g)
        p.approve('v')
        p.batch('stop','1141',['A09F','B00C'],stop=True)
    emit('boot',case='failures')
    with desk.boot(IMAGE) as g:
        p=Review(g)
        assert not any(g.read(0x1002a0,176))
        for text in ('1','0141000911002','1141000912002','1141000911004','2141000911002'):
            p.enter(text)
            p.key('ret','Invalid shift.')
        for lab in range(1,7):
            p.approve('w')
            p.batch('failure','1142',['A09F','B00C'] if lab<=4 else ['B00C','A09F'],lab)
        for head in ('A','B'):
            p.approve('w')
            p.batch('overrun','1142',[head+'01F',head+'02C',head+'03V',('B' if head=='A' else 'A')+'01F'])
        p.key('f10',STOP,2)
        p.stopped()
    emit('boot',case='mixed')
    with desk.boot(IMAGE) as g:
        p=Review(g)
        p.batch('base','2373',MIXED)
        p.approve('v')
        p.batch('fallback','2373',MIXED)
        p.batch('next','1141',['B00C','A09F'])
        p.approve('w')
        p.batch('fallback','2373',MIXED)
        p.batch('withdraw','2373',MIXED,4)
        p.key('f10',STOP,2)
        p.stopped()


def trial(source,saved=None):
    emit('boot',case=source)
    with desk.boot(IMAGE) as g:
        p=Review(g)
        p.approve('v')
        p.approve('w')
        if saved:
            raw=Path('evidence/rehearsal/'+source+'80.jsonl').read_bytes()
            assert sha256(raw).hexdigest()==saved
            rec,=[v for line in raw.splitlines() if (v:=json.loads(line))['kind']=='inputs']
            a,b=rec['a'],rec['b']
        else:
            a,b=secrets.SystemRandom().sample(range(99),2)
        emit('inputs',a=a,b=b)
        for phase in PHASES:
            if phase in ('original','restored'): p.key('f4',RESTORE)
            if phase=='first': p.approve('v')
            if phase=='refused': p.key('x',REFUSE,reason=893)
            if phase=='second': p.approve('w')
            if phase=='downgrade': p.key('v',REFUSE,reason=26)
            for row,events in workload(a,b): p.batch(phase,row,events)
        p.key('f10',STOP,2)
        p.stopped()


if __name__=='__main__':
    emit('start',image=PIN)
    controls()
    trial('replay','6acc6d989fcc2b2d16d23ebfa0b497cef28fcdff4aaf16fd5eb0498920c0bc38')
    trial('review','44d7ef1c75ff90d07d132a7da1690926612cdfb8afd8ee20b7d819b226153f89')
    trial('fresh')
    emit('passed',boots=6)
