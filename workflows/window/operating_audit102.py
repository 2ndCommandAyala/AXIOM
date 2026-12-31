"""Offline. No imports from the driver, media generator or guest."""
import sys,re,json
from pathlib import Path
from itertools import product
from hashlib import sha256
from collections import Counter
sys.path.insert(0,str(Path('lisp').resolve()))
from bootstrap import tree,emit,B
from audit import as_source
from equiv89 import direct
from sources_audit99 import History,ACTIONS,SOURCES,digest,combine,view
from audit94 import mirror
assert __debug__
PIN='9cc4d03712777ae19b230167aa0d986cfdaff7e9309480d12408b43696d19bef'
def sha(b):return sha256(b).hexdigest()
program=Path('workflows/window/direct101.lisp').read_bytes()
other=program.replace(b'(+ 3 (g 0))',b'(+ 2 (g 0))',1)
assert len(program)==len(other)==194 and sum(x!=y for x,y in zip(program,other))==1
src=dict(l=program,h=other,f1=b'2\n',f2=b'(r x)\n',f5=program)
domain=list(product(range(1,5),range(1,5),range(1,9),range(1,9)))
tables={'l':bytes(direct(*r) for r in domain),
        'h':bytes(a+b+1<=x and y<a+b+2 for a,b,x,y in domain)}
assert [sum(t) for t in tables.values()]==[161,248]
assert next(i+1 for i,(u,v) in enumerate(zip(*tables.values())) if v>u)==17
assert domain[16]==(1,1,3,1)
compiler=emit(tree(B))
assert compiler==as_source(B,B)
zero=[0]*5
runs=Counter()
tags=set()
times=[]
stop_times=dict(f9=[],f10=[])
def take(kind):
    x=rows.popleft()
    assert x.pop('kind')==kind,(kind,list(x))
    runs[kind]+=1
    return x
def tag(kind,**args):
    x=take(kind)
    t=x.pop('tag')
    assert x==args and re.fullmatch('[A-F0-9]{8}',t) and t not in tags
    tags.add(t)
    return t
def cost(x,steps):
    ticks,peak,us=[x.pop(k) for k in ('ticks','peak','us')]
    assert 0<peak<=59659 and steps<=ticks<=steps*peak and us>0
    return ticks,peak,us

class Countercheck:
    def __init__(self,body):
        self.body=body
        self.arms=self.active=self.checks=self.models=self.origin=0
    def receipt(self,reason,index=None):
        x=take('receipt')
        code,step,count,total,peak,vec,raw,late=x['fields']
        title={1:'Compiled',2:'Table complete',3:'Cancelled',4:'Menu requested',6:'Invalid result',
               7:'Timer delivered',10:'Source selected',11:'Gate refused',12:'Gate passed',13:'Activated'}[reason]
        assert code==reason
        if reason==10:
            assert x==dict(fields=[10]+[0]*7,screen=[title,''])
            self.previous=None
            return
        assert count==self.arms and step==index and 0<=step<133
        if reason in (3,11,12,13):assert x['fields'][1:]==self.previous[1:]
        assert 0<peak<=59659 and peak<=total<=peak*(step+1)
        assert late in (0,1) and 0<=raw<65536
        if reason==7:assert vec==40 and total<=peak*step
        else:assert vec==32 and not late and 0<raw<=peak
        tail='build call '+str(step+1) if step<5 else 'rows %d-%d'%(8*step-39,8*step-32)
        check=[f'{title} / last {tail} / total launches {count}',f'Timed ticks {total} / peak {peak} / last latch {raw}']
        assert x==dict(fields=x['fields'],screen=check)
        self.previous=x['fields']
        return x
    def build(self,key='l',slot=0):
        self.receipt(10)
        self.arms+=5
        self.receipt(1,4)
        x=take('build')
        self.models+=1
        text=src[key]
        if key in ('f1','f2'):
            val='2' if key=='f1' else '(r x)'
            text=f'(? (= x {slot}) {val} 1)\n'.encode()
        code=emit(tree(text))
        assert code==as_source(B,text)
        line=cost(x,5)
        assert line[1]<=line[0] and list(line[:2])==self.previous[3:5]
        assert x==dict(slot=slot,source=key,code=code.hex(),compiler=compiler.hex(),sha=sha(text),
                       arms=self.arms,active=self.active,checks=self.checks)
        return line
    def evaluate(self,key='l'):
        a=self.build(key)
        self.arms+=128
        self.receipt(2,132)
        x=take('table')
        b=cost(x,128)
        assert [a[0]+b[0],b[1]]==self.previous[3:5]
        assert b[1]>=a[1]
        assert x==dict(source=key,values=tables[key].hex(),arms=self.arms,
                       active=self.active,checks=self.checks)
        times.append((a,b))
    def accept(self,stale=False):
        self.evaluate()
        self.checks+=1
        self.receipt(12,132)
        assert take('checked')==dict(stale=stale,checks=self.checks,arms=self.arms,
            status='All 4096 checks passed. Y activates. Esc cancels.')
        self.checks+=1
        self.active,self.origin=1,8
        self.result('activate','Lisp policy active.')
        self.receipt(13,132)
    def result(self,action,status,error=0):
        x=take('result')
        assert x==dict(action=action,active=self.active,arms=self.arms,models=self.models,
                       checks=self.checks,origin=self.origin,error=error,writes=zero,
                       status=status,media=digest(self.body)),(action,x)
    def invalid(self,key,slot=0):
        if key=='f3':
            self.receipt(10)
            self.arms+=4
            self.models+=1
        else:
            self.build(key,slot)
            calls=(3,65,128)[slot] if key=='f5' else 1
            self.arms+=calls
            self.receipt(7 if key=='f5' else 6,4+calls)
        self.result(key,('Lisp time expired.' if key=='f5' else 'Lisp result refused.')+' Proposal erased.')
        if key=='f3':self.receipt(6,3)

def switch(t,n,role,name,body,status,total,writes=zero,arms=0,lane=None):
    if lane is not None:assert take('area')==dict(index=lane)
    total[:]=[a+b for a,b in zip(total,writes,strict=True)]
    x=take('switch')
    assert x['status'].startswith(status)
    assert x==dict(tag=t,role=role,arms=arms,case=name,debits=0,offer=0,returns=n,status=x['status'],
                   media=digest(body),writes=writes,total=total),name

def empty(t):return History(t,'plain','312','OOO').empty
def controls():
    t=tag('controls')
    c=Countercheck(empty(t))
    c.build()
    c.result('abandon-build','Cancelled. No change.')
    c.receipt(3,4)
    c.evaluate()
    c.checks+=1
    c.result('abandon-check','Cancelled. No change.')
    c.receipt(3,132)
    c.accept(True)
    c.evaluate('h')
    c.checks+=1
    c.result('unsafe','Row 17 refused. Incumbent retained.',17)
    c.receipt(11,132)
    for key in ('f1','f2','f5'):
        for slot in range(3 if key=='f5' else 8):c.invalid(key,slot)
    c.active=0
    c.result('withdraw','Original policy restored.')
    assert c.previous[0]==7 and c.previous[1]==132
    d=c.previous
    assert take('withdrawn')==dict(fields=[14]+d[1:],screen=[
        f'Withdrawn / last rows 1017-1024 / total launches {c.arms}',f'Timed ticks {d[3]} / peak {d[4]} / last latch {d[6]}'])
    c.invalid('f3')
    switch(t,1,0,'blank',c.body,'Lisp result refused.',zero.copy(),arms=c.arms)
    assert take('neutral')==dict(returns=1,total=zero)
    for key in ('f9','f10')*3:
        t=tag('interrupt',key=key)
        c=Countercheck(empty(t))
        c.build()
        text='Proposal erased. F9 again for menu. Incumbent retained.'
        if key=='f9':
            c.arms=rows[0]['arms']
            c.result('leave',text)
            detail=c.receipt(4,c.arms-1)
        x=take('boundary')
        a,b,n=x['before'],x['after'],x['arms']
        assert 64<=a<=b<=n<=b+1 and n<133
        us=x.pop('us')
        assert us>0
        stop_times[key].append(us)
        screen=x.pop('screen')
        if key=='f9':assert screen==detail['screen']
        else:
            assert screen[0]=='Operator stop / last rows %d-%d / total launches %d'%(8*n-47,8*n-40,n)
            values=re.fullmatch(r'Timed ticks (\d+) / peak (\d+) / last latch (\d+)',screen[1])
            ticks,peak,last=map(int,values.groups())
            assert last<=65535 and 0<peak<=59659 and peak<=ticks<=n*peak
        note=[32,n,0,'No new writes. Prior state retained. Reinspect on restart.',0,0]
        assert x==dict(key=key,before=a,after=b,arms=n,receipt=note if key=='f10' else None)
        if key=='f9':
            assert n==c.arms
            switch(t,1,0,'left',c.body,text,zero.copy(),arms=n)

def media(body,header=b'AXA2'):
    out=[]
    for disk in body:
        parts=[disk[:512]]
        for j in range(512,20992,512):
            record=disk[j:j+256]
            if any(record):
                assert record.startswith(b'AX99')
                part=header+record[4:200]
                if j>=10752:
                    assert record[200:204]==b'A991'
                    part+=b'A102'+record[204:]
                parts.append(mirror(part))
            else:parts.append(bytes(512))
        out.append(b''.join(parts)+bytes(1048576-20992))
    return tuple(out)

CASES=[('gain101','B00F A00V B01F','213','132',0),
       ('prefix101','A00V B00F B01F','123','123',2),('critical101','A09C B00C','12','12',1)]
def pair(name,raw,normal,chosen,veto):
    t=tag('pair',name=name)
    first=stamp=None
    turns=0
    total=zero.copy()
    for lane in range(2):
        key=name if lane else 'plain'+name
        SOURCES[key]='1141',raw
        path='O'*len(normal) if not lane else ('LLl' if not veto else 'L'+'l'*(len(chosen)-1))
        s=History(t,key,chosen if lane else normal,path.replace('L','G').replace('l','g'))
        s.veto=lane*veto
        def current():return media(combine(first,stamp,s.body))
        def event(action,status,mode=0):
            frame=None
            if action=='grant':
                c.arms+=1
                pos=s.grant()
                e=s.events[pos]
            x=take('event')
            if action=='grant':
                tick=x['frame'][4]
                assert 0<tick<=59659
                frame=[pos,s.job[pos],int(e[1:3])+1+256*'VFCD'.index(e[3]),ACTIONS.index(s.actions[pos]),tick,c.arms]
            assert x['status'].startswith(status)
            assert x==dict(status=x['status'],active=c.active,action=action,arms=c.arms,checks=c.checks,
                    frame=frame,display=s.rows,k=s.k,manual=0,media=digest(current()),mode=mode,models=c.models,
                    paused=0,state=s.text.hex(),writes=s.writes()),(name,lane,action)
        c=Countercheck(current())
        event('boot','Baseline ready.')
        if lane:c.accept()
        elif name=='gain101':c.invalid('f3')
        for k in range(1,s.n+1):
            if path=='LLl' and k==2:
                turns+=1
                switch(t,turns,0,'prefix',current(),'Step verified.',total,s.writes(),c.arms,lane)
                s.reset()
                c=Countercheck(current())
                event('boot','LOCKED.')
                c.accept()
                event('ask','Resume this checked',7)
                event('resume','Resume confirmed.',5)
            event('grant','Complete journal.' if k==s.n else 'Step verified.',6 if k==s.n else 5)
        assert list(s.text[131:128+4*len(s.proposals):4])==([1,2] if veto==1 else [1 if lane and not veto else 2])
        turns+=1
        switch(t,turns,0,'work',current(),'Complete journal.',total,s.writes(),c.arms,lane)
        x=take('accepted')
        assert x.pop('us')>0 and x==dict(path=path)
        turns+=1
        final=combine(first,stamp,s.sealed())
        switch(t,turns,1,'accepted',media(final),'Accepted locally.',total,[0,0,2,2,1],lane=lane)
        if not lane:a,first,stamp=s,final,s.stamp()
    z,value=view(a,s)
    assert value==('equal' if veto else 'lower')
    z[1]=z[1].replace('  SEED 99',' SEED 102')
    z[14]='Source by grant: '+path
    z[16]='W learned / L Lisp  : fresh. w/l continued. O original. M manual.'
    assert take('view')==dict(screen=z,media=digest(media(final)),total=total)
    print(name,value,a.text[131],s.text[131],veto)

def recovery():
    t=tag('recovery')
    def full(path):
        h=History(t,'gain101','132',path)
        for _ in range(3):h.grant()
        return h.sealed()
    base=full('Ggg')
    body=media(base)
    for step in (2,3,4):
        switch(t,1,2,'repair'+str(step),body,'Copies reconciled.',zero.copy(),[0,0,2-step//2,2-(step-1)//2,0])
    for case,vols in [('old',media(base,b'AXA1')),('withdrawn',body[:2]+empty(t)[2:4]+body[4:]),
                      ('other',media(full('Www'))[:2]+body[2:])]:
        text='MEDIA REFUSED. No release or retry. F10 stops.'
        for role in (0,1):switch(t,1+role,role,case,vols,text,zero.copy())
        assert take('refused')==dict(case=case,status=text,media=digest(vols),writes=zero)

if __name__=='__main__':
    from collections import deque
    rows=deque(map(json.loads,Path(sys.argv[1]).read_bytes().splitlines()))
    assert take('begin')==dict(pin=PIN)
    controls()
    for case in CASES:pair(*case)
    recovery()
    assert take('end')=={} and not rows
    assert runs['table']==7 and runs['event']==25
    print(dict(runs))
    print('Stop maxima us', {k:max(v) for k,v in stop_times.items()})
    for label,items in zip(('build','evaluate'),zip(*times)):
        print(label,'PIT total, peak, microseconds',*[ (min(v),max(v)) for v in zip(*items)])
