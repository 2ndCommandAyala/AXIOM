"""Independent schedule, return, journal, role and screen reconstruction."""
from pathlib import Path
import json,re,sys
from collections import Counter
from hashlib import sha256
sys.path.insert(0,str(Path(__file__).resolve().parent))
from audit94 import Shift,mirror,ACTIONS,SOURCES,expected,digest
from audit97 import field,combine
from audit98 import screen
assert __debug__
PIN='b2c28caeabb2317940a76715079b1a0d96258084e36811af8c7c8422ee7daa0b'
SOURCES['plain']=SOURCES['timing']
SOURCES['plainten99']=SOURCES['plainten98']
SOURCES['plainstill99']=('1111','A00V B00V')
# The ten-report and no-swap cases use original order, with or without an incumbent.
PLANS=[
 (('timing','123','Www'),('timing','123','Ggg')),
 (('timing','123','WWw'),('timing','123','GWw')),
 (('timing','132','WMM'),('plain','312','OOO')),
 (('veto','12','Ww'),('veto','12','Gg')),
 (('plainstill99','12','Ww'),('plainstill99','12','Gg')),
 (('plainten99','135792468A','O'*10),('plainten99','135792468A','G'+'g'*9)),
 (('timing','123','WWw'),('timing','123','WGg')),
 (('plain','312','OOO'),('plainstill99','12','OO'))]
POLICIES={'W':(16,133,'learned','f6b589e9e9f630ac739780f89b6d2015215c1d4208bc2f2c2f2443f66ab9f93d'),
          'G':(8,207,'direct','e7e660d65a753f86751051824524c58589986dda718412acc0a838a14667b202')}
TABLE='531e96ae29cdb8562d571ee1bd06c1cb89dc14dfb9b891eee3ffe2dbf8b62d5f'
SYMBOL=dict(W=1,G=2,O=3,M=4,w=5,g=6)
def word(s):
    return sum(SYMBOL[c]<<(3*i) for i,c in enumerate(reversed(s))).to_bytes(4,'little')


class History(Shift):
    def __init__(self,t,name,order,path):
        assert name in SOURCES
        super().__init__(t,name,[int(c,16) for c in order])
        self.path=path
        assert len(path)==self.n
    def grant(self):
        pos=super().grant()
        index=2*self.k-1
        self.body=tuple(v[:512*index]+b''.join(mirror(b'AX99LOG1'+v[j+8:j+50]+word(self.path[:self.k])+v[j+54:j+256])
             for j in (512*index,512*index+512))+v[512*(index+2):] for v in self.body[:2])+self.body[2:]
        return pos
    def sealed(self):
        assert self.k==self.n
        payload=(self.t.encode()+self.text+bytes([self.switch])+bytes(1+i for i in self.order).ljust(10,b'\0')+word(self.path))
        logs=mirror(b'AX99ASK1'+payload)+mirror(b'AX99ACK1'+payload)
        return self.body[:2]+tuple(v[:512]+logs+v[1536:] for v in self.body[2:4])+(self.body[4][:512]+mirror(b'AX99USE1'+payload)+self.body[4][1024:],)
    def stamp(self):return b'A991'+word(self.path)+field(self)[8:]


def view(a,b):
    z,value=screen(a,b)
    z[1]=z[1].replace('SEED 98','SEED 99')
    if value!='ineligible':
        z[10]='Source by grant: '+a.path
        z[14]='Source by grant: '+b.path
        z[16]='W learned / G direct: fresh. w/g continued. O original. M manual.'
    return z,value


def pair(rows,i,plan,tags,score):
    x=next(rows)
    t=x['tag']
    assert re.fullmatch('[0-9A-F]{8}',t) and t not in tags and x==dict(kind='pair',id=i,tag=t)
    tags.add(t)
    total=[0]*5
    resets=0
    first=stamp=None
    def event(name,status,mode=0):
        x=next(rows)
        frame=None
        if name=='grant':
            pos=s.grant()
            e=s.events[pos]
            ticks=x['frame'][4]
            assert 0<ticks<=59659
            frame=[pos,s.job[pos],int(e[1:3])+1+256*'VFCD'.index(e[-1]),ACTIONS.index(s.actions[pos]),ticks,s.arms]
        assert x['status'].startswith(status),(name,x['status'])
        truth=dict(kind='event',action=name,active=s.active,arms=s.arms,checks=s.checks,k=s.k,
               frame=frame,manual=s.manual,mode=mode,models=s.models,paused=s.paused,
               display=s.rows,state=s.text.hex(),media=digest(combine(first,stamp,s.body)),writes=s.writes(),status=x['status'])
        assert x==truth,(i,lane,name,[k for k in truth if x.get(k)!=truth[k]])
        score[name]+=1
    def activate(key):
        code,offset,label,pin=POLICIES[key]
        s.models+=1
        s.arms+=1
        s.active=1
        s.checks+=2
        assert next(rows)==dict(kind='active',program=pin,code=code,offset=offset,checks=s.checks,
            table=TABLE,status='Policy: '+label+'   BA rows: 0161')
        score[key]+=1
    def change(name,role,writes,body,status):
        nonlocal resets,total
        assert next(rows)==dict(kind='area',index=lane)
        x=next(rows)
        resets+=1
        total=[u+v for u,v in zip(total,writes,strict=True)]
        assert x['status'].startswith(status)
        assert x==dict(kind='switch',case=name,tag=t,role=role,arms=s.arms if not role else 0,debits=0,offer=0,
              media=digest(body),returns=resets,writes=writes,total=total,status=x['status'])
        score['reset']+=1
        score['sectors']+=sum(writes)
    for lane,entry in enumerate(plan):
        s=History(t,*entry)
        event('boot','Baseline ready.')
        if not i and not lane:
            s.arms=s.models=s.checks=1
            event('cancel','Cancelled.')
        if s.path[0]!='O':activate(s.path[0])
        if not i and not lane:
            s.arms+=1
            s.models+=1
            s.checks+=1
            event('refused','Policy refused. Incumbent retained.')
        event('grant','Step verified.',5)
        if i in (1,6) or (i==2 and not lane):
            if i==6:
                change('prefix',0,s.writes(),combine(first,stamp,s.body),'Step verified.')
                s.reset()
                event('boot','LOCKED.')
            else:
                s.active=0
                s.paused=1
                event('pause','PAUSED.')
            manual=s.path[1]=='M'
            if not manual:activate(s.path[1])
            event('ask','AB remainder' if manual else 'Resume this checked order?',8 if manual else 7)
            s.manual=int(manual)
            s.paused=0
            event('resume','Resume confirmed.',5)
        while s.k<s.n:
            last=s.k+1==s.n
            event('grant','Complete journal.' if last else 'Step verified.',6 if last else 5)
        change('work',0,s.writes(),combine(first,stamp,s.body),'Complete journal.')
        body=combine(first,stamp,s.sealed())
        change('accepted',1,[0,0,2,2,1],body,'Accepted locally.')
        score['accepted']+=1
        if not lane:first,stamp,a=body,s.stamp(),s
    z,result=view(a,s)
    score[result]+=1
    assert next(rows)==dict(kind='view',screen=z,media=digest(body),total=total)
    change('compared',1,[0]*5,body,z[3])
    assert next(rows)==dict(kind='halted',total=total,returns=resets,media=digest(body))


def audit(path):
    assert sha256(Path('build/source99.img').read_bytes()).hexdigest()==PIN
    rows=iter(map(json.loads,Path(path).read_text().splitlines()))
    assert next(rows)==dict(kind='begin',pin=PIN)
    tags=set()
    score=Counter()
    for i,plan in enumerate(PLANS):pair(rows,i,plan,tags,score)
    assert next(rows)==dict(kind='end') and next(rows,None) is None
    print(json.dumps(dict(score),sort_keys=True))

if __name__=='__main__':audit(sys.argv[1])
