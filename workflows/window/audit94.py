"""Independent review: reconstruct order, state and sectors from the test plan and SQLite."""
import sys,json,re
from collections import Counter
from hashlib import sha256
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from audit93 import (expected,digest,ACTIONS,PINS,READY,COMPLETE,OFFER,KNOWN,REFUSE,
                     NONE,FULL,IDLE,FAIL,WORK,INTENT,LOCK,PART,SEAL)
from reference80 import observe,monitor

assert __debug__
PIN='1ba13d1acdac24cf8bc07254248243833c548dd39c6cf205dbded58d2aa1a189'
# This is a separately specified expected trace, not the keyboard driver's cases.
# 1-based worker positions. P pause, C pause + cancellation, W re-propose,
# M manual, R renewed, B original baseline, X cold return.
PLAN=[
 ('plain','312',''),
 ('learned','123',''),
 ('plain-pause','312','1CB'),
 ('renew','123','1PWR'),
 ('withdraw','132','1CM'),
 ('restart-manual','132','1PXM'),
 ('restart-renew','123','1PXWR'),
 ('unwritten','123','1PMXWR'),
 ('twice','123','1PWR2PM'),
 ('veto','12','1CWR'),
 ('conflict','14523','1CM2CM3CXM'),
]
CASES=('stop','stop-model','stop-manual','stop-resume','change-work','change-review',
       'change-point','change-model','change-after')
SOURCES={'timing':('1251','B00C B01V A09F'),'veto':('1141','A09C B00C'),
         'conflict':('2371','B00C B00C B00F A09F A10V')}
PROMPTS={'proposal':'All 4096 checks passed.', 'activate':'Learned policy active.',
         'challenge':'PAUSED.', 'pause':'PAUSED.', 'ask-manual':'AB remainder may delay review.',
         'ask-renew':'Resume this checked order?', 'ask-plain':'Resume this checked order?',
         'resume':'Resume confirmed.', 'boot':'Baseline ready.', 'grant':'Step verified.'}


def mirror(buf):
    assert len(buf)<=256
    raw=bytes(buf).ljust(256,bytes(1))
    return raw+bytes(v^255 for v in raw)


class Shift:
    def __init__(self,t,case,order):
        self.t,self.case=t,case
        self.request=not case.startswith('plain')
        row,raw=SOURCES.get(case,SOURCES['timing'])
        self.row=bytes(map(int,row))
        self.events=raw.split()
        self.n=len(self.events)
        self.order=[int(x)-1 for x in order]
        assert sorted(self.order)==list(range(self.n))
        self.job=['AB'.index(e[0]) for e in self.events]
        self.actions,self.proposals,_,_=observe(monitor.load_policy(),self.events)
        if case=='conflict':
            assert self.actions[1:3]==('replay','refuse')
        self.veto=case=='veto'
        self.empty=expected(t,k=0)[0]
        self.body=self.empty
        self.text=bytes(168)
        self.rows=['']*5
        self.k=self.switch=0
        self.reset()

    def reset(self):
        self.start=self.k
        self.arms=self.models=self.checks=self.active=self.paused=0
        self.manual=int(bool(self.switch))

    def grant(self):
        pending=[i for i in range(self.n) if i not in self.order[:self.k]]
        first=int(self.request and not self.veto and not self.manual)
        assert self.order[self.k]==min(pending,key=lambda j:self.job[j]!=first)
        if self.manual and not self.switch:self.switch=self.k+1
        self.arms+=1
        self.k+=1
        n=self.k
        pos=self.order[n-1]
        assert self.text==bytes(168) or self.text[4]==n-1
        sectors=[]
        for done in (n-1,n):
            past=self.order[:done]
            front=next((i for i in range(self.n) if i not in past),self.n)
            state=bytearray(168)
            state[:8]=bytes([1+int(done==self.n),0,self.n,front,done,done,pos,int(self.request and not self.veto)])
            state[10:12]=bytes([3,3])
            state[12:14]=bytes(self.job.count(j) for j in (0,1))
            state[18:22]=self.row
            state[24:26]=bytes([self.veto,self.request])
            lines=['']*10
            for i,e in enumerate(self.events):
                job=self.job[i]
                seq=int(e[1:3])
                signal='VFCD'.index(e[3])
                off=32+8*i
                state[off:off+3]=bytes([job,seq,signal])
                if i not in past:continue
                unit=past.index(i)+1
                visible=0 if i>=front else max(past.index(j)+1 for j in range(i+1))
                action=ACTIONS.index(self.actions[i])
                admitted=int(self.actions[i] not in ('replay','refuse'))
                state[14+job]+=1
                if state[14+job]==state[12+job]:state[16+job]=unit
                if admitted:
                    state[8+job]=seq+1
                    if signal!=3:state[10+job]=signal
                state[off+3:off+8]=bytes([1+action,unit,visible,admitted,state[10+job]])
                if visible:lines[i]=e+' '+self.actions[i]+' @%X'%visible
            for i,(letter,num,action) in self.proposals:
                if i>=front:continue
                offset=128+state[23]*4
                state[offset:offset+4]=bytes(['AB'.index(letter),num,ACTIONS.index(action),state[37+i*8]])
                state[23]+=1
            # Sector zero is the marker; each grant appends two sectors.
            physical=1+2*(n-1)+len(sectors)
            assert physical==n+done
            header=b'AX83LOG1'+bytes([physical,self.switch,pos,done])
            prefix=bytes(v+1 for v in self.order[:n])
            sectors.append(mirror((header+prefix).ljust(24,b'\0')+state+self.t.encode()))
        self.text=bytes(state)
        self.rows=[(a.ljust(40)+b).strip() for a,b in zip(lines[:5],lines[5:])]
        addr=(2*n-1)*512
        self.body=tuple(b[:addr]+b''.join(sectors)+b[addr+1024:] for b in self.body[:2])+self.body[2:]
        return pos

    def accepted(self):
        assert self.k==self.n and self.switch==2
        suffix=self.t.encode()+self.text+bytes([2])+bytes(i+1 for i in self.order)
        logs=mirror(b'AX83ASK1'+suffix)+mirror(b'AX83ACK1'+suffix)
        return self.body[:2]+tuple(p[:512]+logs+p[1536:] for p in self.body[2:4])+(
            self.body[4][:512]+mirror(b'AX92USE1'+suffix)+self.body[4][1024:],)

    def writes(self):
        return [2*(self.k-self.start)]*2+[0,0,0]


def shifts(take,visit,score):
    def event(action,mode=0):
        x=take('event')
        frame=None
        if action=='grant':
            pos=s.grant()
            e=s.events[pos]
            ticks=x['frame'][4]
            assert 0<ticks<=59659
            frame=[pos,s.job[pos],int(e[1:3])+1+256*'VFCD'.index(e[-1]),
                   ACTIONS.index(s.actions[pos]),ticks,s.arms]
            mode=6 if s.k==s.n else 5
        prefix=PROMPTS['resume' if action.startswith('resume-') else action]
        if action=='boot' and s.k:prefix='LOCKED.'
        if action=='grant' and s.k==s.n:prefix=COMPLETE
        assert x['status'].startswith(prefix)
        truth=dict(kind='event',action=action,k=s.k,mode=mode,active=s.active,paused=s.paused,
                   manual=s.manual,models=s.models,arms=s.arms,checks=s.checks,writes=s.writes(),
                   status=x['status'],frame=frame,display=s.rows,state=s.text.hex(),media=digest(s.body))
        assert x==truth,(s.case,s.k,action,[k for k in truth if truth[k]!=x.get(k)])
        score[action]+=1

    def propose(approve=True):
        s.models+=1
        s.arms+=1
        s.checks+=1
        event('proposal',1)
        if approve:
            s.active=1
            s.checks+=1
            event('activate')

    def halt(key='f10',note=WORK):
        assert take('halt')==dict(kind='halt',key=key,receipt=[32,s.arms,sum(s.writes()),note,s.active,0])

    def action(letter):
        if letter in 'PC':
            s.active=0
            s.paused=1
            event('pause' if letter=='P' else 'challenge')
        elif letter=='W':propose()
        elif letter=='X':
            halt()
            s.reset()
            event('boot')
        else:
            name={'B':'plain','R':'renew','M':'manual'}[letter]
            event('ask-'+name,8 if letter=='M' else 7)
            s.manual=int(letter=='M')
            s.active=int(letter=='R')
            s.paused=0
            event('resume-'+name,5)

    for case,order,script in PLAN:
        row=take('shift',True)
        assert row['case']==case
        t=row['tag']
        s=Shift(t,case,order)
        event('boot')
        if s.request:propose()
        for step in script:
            if step.isdigit():
                while s.k<int(step):event('grant')
            else:action(step)
        while s.k<s.n:event('grant')
        halt()
        if case!='withdraw':continue
        assert list(s.text[37:54:8])==[1,3,3]
        body=s.body
        end=s.accepted()
        for j,job in enumerate('AB'):
            rec=take('demand')
            b=(bytes([1,1,0,9]),bytes([2,2,1,1]))[j]
            assert 0<rec['ticks']<=59659
            assert rec==dict(kind='demand',job=j,arm=j+1,count=b[0],ticks=rec['ticks'],
                value=int.from_bytes(b,'little'),answer='Detail (hex) job reports notices critical last: '+
                job+' '+b.hex(' ').upper()+' demand')
        visit(t,'summary',0,'Checked detail.',body,arms=2)
        visit(t,'review',1,'Accepted locally.',body,end,FULL,note=SEAL)
        visit(t,'sealed',1,KNOWN,end)
        for i in range(3):visit(t,'rollback-review',i,REFUSE,body[:4]+end[4:],note=FAIL)
        visit(t,'rollback-all',1,'Accepted locally.',body,end,FULL,note=SEAL)

    for case in CASES:
        row=take('negative',True)
        assert row['case']==case
        s=Shift(row['tag'],case,'123')
        event('boot')
        propose()
        event('grant')
        action('P')
        if case=='stop':halt()
        elif case=='stop-model':
            propose(False)
            halt('y+f10')
        elif case=='stop-resume':
            propose()
            event('ask-renew',7)
            halt('y+f10')
        elif case=='stop-manual':
            event('ask-manual',8)
            halt('f10+y')
        else:
            if case=='change-after':action('M')
            elif case!='change-model':event('ask-manual',8)
            j={'change-work':1,'change-review':2}.get(case,4)
            key={'change-after':'spc','change-model':'w'}.get(case,'y')
            changed=list(s.body)
            media=bytearray(changed[j])
            media[512]^=1
            changed[j]=bytes(media)
            assert take('refuse')==dict(kind='refuse',unit=j,key=key,media=digest(changed),writes=[2,2,0,0,0])
            halt(note=FAIL)


def audit(path,development=False):
    for name,pin in {**PINS,'build/pause94.img':PIN}.items():
        assert sha256(Path(name).read_bytes()).hexdigest()==pin
    rows=list(map(json.loads,Path(path).read_text().splitlines()))
    stream=iter(rows)
    tags=set()
    score=Counter()
    def take(kind,new=False):
        x=next(stream)
        assert x['kind']==kind,x
        if new:
            t=x['tag']
            assert re.fullmatch('[0-9A-F]{8}',t) and t not in tags
            tags.add(t)
        score[kind]+=1
        return x
    def visit(t,case,role,screen,body,after=None,writes=NONE,arms=0,note=IDLE,active=0):
        row=take('visit')
        assert row['screen'].startswith(screen),row
        assert row==dict(kind='visit',case=case,tag=t,role=role,screen=row['screen'],
            before=digest(body),after=digest(after or body),writes=writes,
            receipt=[32 if arms else 0,arms,sum(writes),note,active,0]),row
    def interval(x):
        a,b,c=x['observed_us']
        assert 0<a<=b<=c
    assert take('start')==dict(kind='start',pin=PIN)

    shifts(take,visit,score)
    if development:
        assert next(stream,None) is None
        print(dict(score))
        return
    assert take('controls')==dict(kind='controls')
    for _ in range(2):
        for role,key in enumerate(['ret','y','y','y','a']):
            for keys in ('f10+'+key,key+'+f10'):
                row=take('queued',True)
                t=row['tag']
                body=expected(t,k=0 if role in (0,3) else None,step=2 if role==2 else 0)[0]
                active=int(role==3)
                assert row==dict(kind='queued',tag=t,role=role,keys=keys,media=digest(body),
                    receipt=[32*active,active,0,IDLE,0,0])
                visit(t,'cold',role if role<3 else 0,(READY,OFFER,'Partial review.',READY,COMPLETE)[role],body)
    for _ in range(2):
        for role,limit in ((1,5),(2,3)):
            for threshold in range(1,limit):
                x=take('timed',True)
                interval(x)
                t=x['tag']
                a,b,c=x['counts']
                assert threshold<=a<=b<=c<=limit
                if b<limit:
                    assert c-b<=1
                    score['review' if role==1 else 'repair']+=1
                    score['additional']+=c-b
                else:score['late']+=1
                level=5-limit+c
                start=expected(t,step=5-limit)[0]
                result=expected(t,step=level)[0]
                # Recount changed sectors independently of the counter.
                writes=[sum(v[i:i+512]!=w[i:i+512] for i in range(0,len(v),512))
                        for v,w in zip(start,result,strict=True)]
                note=LOCK if level==1 else PART if level<5 else SEAL
                assert sum(writes)==c
                assert x==dict(kind='timed',tag=t,role=role,threshold=threshold,
                    observed_us=x['observed_us'],counts=[a,b,c],writes=writes,
                    before=digest(start),after=digest(result),receipt=[0,0,c,note,0,0]),x
                if level==1:
                    score['orphans']+=1
                    for i in range(3):visit(t,'orphan',i,REFUSE,result,note=FAIL)
                    continue
                closed=expected(t,step=5)[0]
                if level<5:
                    visit(t,'hold',1,'HOLD.',result)
                    todo=[a-b for a,b in zip(FULL,[0,0,level//2,(level-1)//2,1])]
                    visit(t,'mend',2,'Copies reconciled.',result,closed,todo,note=SEAL)
                    score['mended']+=1
                    score['filled']+=sum(todo)
                visit(t,'closed',1,KNOWN,closed)
    for interrupt in (True,True,False):
        x=take('worker',True)
        interval(x)
        t=x['tag']
        assert len(x['in_user'])==2 and all(type(k) is bool for k in x['in_user'])
        overlap=interrupt and all(x['in_user'])
        score['worker_overlap']+=int(overlap)
        disposition=x['receipt'][-1]
        assert disposition in ((0,) if overlap else (4,) if not interrupt else (0,4))
        # Independent derivation: only lab byte and complement change
        # in the two intent sectors of an ordinary first grant.
        start=expected(t,k=0)[0]
        one=expected(t,k=1)[0]
        result=[]
        for old,new in zip(start[:2],one[:2],strict=True):
            p=bytearray(new[:1024]+old[1024:])
            assert p[558]==0 and p[814]==255
            p[558]=2
            p[814]=253
            result.append(bytes(p))
        result=tuple(result)+start[2:]
        assert x==dict(kind='worker',tag=t,interrupt=interrupt,counts=[[1,2],[1,2]],
            in_user=x['in_user'],observed_us=x['observed_us'],receipt=[40,1,2,INTENT,0,disposition],
            writes=[1,1,0,0,0],before=digest(start),after=digest(result)),x
        visit(t,'uncertain',0,'UNCERTAIN grant.',result)
    assert take('end')==dict(kind='end') and next(stream,None) is None
    score['boots']=sum(score[k] for k in ('queued','timed','worker','visit','halt'))
    print(json.dumps(dict(sorted(score.items()))))
    assert score['review'] and score['repair'],'inconclusive write timing'
    if not score['worker_overlap']:print('No verified live-worker overlap. Unqualified.')


if __name__=='__main__':
    assert len(sys.argv)==2
    audit(sys.argv[1])
