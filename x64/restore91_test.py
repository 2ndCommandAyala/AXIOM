"""One ordinary guest image; only the three review-cut producers use a drill build."""
from pathlib import Path
from time import sleep
from tempfile import TemporaryDirectory
from struct import unpack_from
import secrets,sys
import device90 as r
import preview90_test as view
from arrival80_test import encode
from bundle91 import PIN,SOURCE,store,restore,damage,sha
from matrix91 import matrix
from replace79_test import NEW

assert __debug__ and PIN==r.PIN
C='compat'
ORDER='4387010020091109301020102010011030110'


def read_halted(g):
    assert g.terminal
    r.media(g,g.deck.bodies,g.total)
    parts=tuple(p.read_bytes() for p in g.deck.files)
    assert parts==(r.IMAGE,)+g.deck.bodies
    return parts


def work(g,name,k,resume=0,model=''):
    r.grant(g,name,model,k,resume)
    d=r.check(g,r.files(g.deck.tag,name,model,k)[1])
    offset=0xc00+96*(k-1)
    vec,err,ip,cs,flags,sp,ss,val,code,stack,ticks,job,pos,arg,ok,late,arm=unpack_from('<10QHBBIBB2xI',d,offset)
    assert (err,cs,ss,sp)==(0,51,59,0x113000)
    assert 0x110000<=ip<0x111000 and flags&0x3000==0
    assert code&~0x60==0x110005 and stack&~0x60==(1<<63)|0x112007
    assert d[0x23d]==4*(k-resume)
    r.emit('grant',name=name,resume=resume,k=k,frame=[pos,job,arg,vec,val,ok,late,arm,ticks],
           state=d[0x2a0:0x348].hex(),display=g.screen()[16:21],writes=d[0x23d])


def intake(g,name):
    row,raw,_=r.CASES[name]
    text=row+'0'+encode(raw.split())
    if name==C:assert text==ORDER
    r.key(g,'d','Enter header')
    g.type(text)
    g.wait(lambda scr:scr[14]=='Input: '+text)
    r.saved(g,g.deck.bodies,r.NONE)


def settle(g,bodies,state):
    sleep(.06)
    d=r.check(g,state)
    assert not d[0x218] and not r.u32(d,0x234) and not d[0x23d]
    r.saved(g,bodies,r.NONE)


def collect(tag,save):
    blank=r.files(tag,C,'',0)[0]
    clean,s=r.files(tag,C,'')
    with r.machine(tag,blank) as g:
        with r.visit(g,'unbroken',0,r.READY):
            intake(g,C)
            for k in range(1,9):work(g,C,k)
        with r.visit(g,'local',1,r.old.OFFER,s,'stop'):r.accept(g,C,'')
        save('seal4',read_halted(g))
    for n in range(9):
        with r.machine(tag,blank) as g:
            with r.visit(g,'produce'+str(n),0,r.READY,action='stop'):
                if n:
                    intake(g,C)
                    for k in range(1,n+1):work(g,C,k)
                else:settle(g,blank,r.ZERO)
            save('work'+str(n),read_halted(g))
    for n in range(1,4):
        # Read actual bytes while parked, not the fixture helper's expected result.
        with r.old.boot('produce-cut'+str(n),tag,'review',clean,r.old.OFFER,s,n) as g:
            r.key(g,'r',r.old.ASK)
            r.old.verify(g,clean,r.NONE)
            g.key('y')
            g.wait(lambda _:g.read(0x10023e,1)==b'\x01')
            assert 'HLT=1' in g.call('human-monitor-command',**{'command-line':'info registers'})
            actual=tuple(p.read_bytes() for p in g.paths)
            assert actual==r.files(tag,C,'',progress=n)[0]
            r.old.verify(g,actual,[0,0,(n+1)//2,n//2])
            r.check(g,s)
        save('seal'+str(n),(r.IMAGE,)+actual)



def resume_all(tag,shots):
    clean,s=r.files(tag,C,'')
    sealed=shots['seal4']
    assert clean==shots['work8']
    for n in range(9):
        before=shots['work'+str(n)]
        state=r.files(tag,C,'',n)[1]
        with r.machine(tag,before) as g:
            if n<8:
                with r.visit(g,'resume'+str(n),0,r.LOCK if n else r.READY,state):
                    if n:
                        for key in ('y','spc'):g.key(key)
                        settle(g,before,state)
                        r.key(g,'r','Resume this checked')
                        r.key(g,'esc',r.LOCK)
                        g.key('spc')
                        settle(g,before,state)
                        r.key(g,'r','Resume this checked')
                        r.key(g,'y',r.CONFIRM)
                        settle(g,before,state)
                    else:intake(g,C)
                    for k in range(n+1,9):work(g,C,k,n)
                assert g.deck.bodies==clean
            else:
                with r.visit(g,'inspect',0,r.COMPLETE,s):
                    for j in (0,1):
                        if j:view.rollback(g,s)
                        r.key(g,'d',view.READY)
                        view.check(g,s,4)
                        frame,line=view.request(g,s,j,[],None,g.preview)
                        r.emit('demand',job=j,frame=frame,answer=line)
                with r.visit(g,'abandon',1,r.old.OFFER,s):
                    r.key(g,'r',r.old.ASK)
                    settle(g,clean,s)
            with r.visit(g,'accept'+str(n),1,r.old.OFFER,s,'stop'):
                g.key('y')
                settle(g,clean,s)
                r.key(g,'r',r.old.ASK)
                r.key(g,'esc',r.old.OFFER)
                settle(g,clean,s)
                r.accept(g,C,'')
            assert read_halted(g)==(r.IMAGE,)+sealed
    for n in range(1,4):
        before=shots['seal'+str(n)]
        with r.machine(tag,before) as g:
            with r.visit(g,'hold'+str(n),1,r.HOLD,s):
                g.key('r')
                g.key('y')
                settle(g,before,s)
            with r.visit(g,'repair'+str(n),2,r.PART,s):
                assert f'At boot: {n}/4' in g.screen()[11]
                assert 'history unknown' in g.screen()[11]
                g.key('y')
                settle(g,before,s)
                r.key(g,'r','Fill missing sectors only?')
                r.key(g,'esc',r.PART)
                settle(g,before,s)
                r.key(g,'r','Fill missing sectors only?')
                settle(g,before,s)
                r.key(g,'y',r.DONE)
                r.saved(g,sealed,[0,0,2-(n+1)//2,2-n//2])
            with r.visit(g,'closed'+str(n),1,r.old.KNOWN,s,'stop'):
                g.key('y')
                settle(g,sealed,s)
            assert read_halted(g)==(r.IMAGE,)+sealed
    with r.machine(tag,sealed) as g:
        for role in (0,1,2):
            with r.visit(g,'sealed'+str(role),role,r.SEALED if role==2 else r.old.KNOWN,
                         s,'stop' if role==2 else 'f8'):
                for k in ('w','r','y','d','spc'):g.key(k)
                settle(g,sealed,s)


def mismatches(tag,shots):
    sealed=shots['seal4']
    blank=shots['work0']
    short=shots['work7']
    cases={}
    for i in range(4):
        old=blank if i>=2 else short
        cases['stale'+str(i)]=sealed[:i]+(old[i],)+sealed[i+1:]
    cases.update(oldpair=short[:2]+sealed[2:],gap=sealed[:2]+(blank[2],shots['seal2'][3]),
                 swap=sealed[1::-1]+sealed[2:],other=sealed[:3]+(r.files(
                     '00000000' if tag!='00000000' else 'FFFFFFFF',C,'',progress=4)[0][3],))
    for label,media in cases.items():
        with r.machine(tag,media) as g:
            for role in (0,1,2):
                with r.visit(g,label+'/'+str(role),role,r.REFUSE,action='stop' if role==2 else 'f8'):
                    for k in ('w','y','d','spc','r','y'):g.key(k)
                    settle(g,media,r.ZERO)
    # A separate negative experiment, not a supported operator restore.
    restored=sealed[:2]+blank[2:]
    assert restored==shots['work8'] and restored!=sealed
    state=r.files(tag,C,'')[1]
    with r.machine(tag,restored) as g:
        with r.visit(g,'lost-review',1,r.old.OFFER,state,'stop'):
            settle(g,restored,state)
            r.accept(g,C,'')
        assert read_halted(g)==(r.IMAGE,)+sealed


def policy(tag,name,raw,veto):
    r.CASES[name]='1141',raw,'w'
    a=r.files(tag,name,'w',0)[0]
    c,s=r.files(tag,name,'w')
    assert (s[7],s[24],s[25])==(1-veto,veto,1)
    with r.machine(tag,a) as g:
        with r.visit(g,name,0,r.READY):
            r.key(g,'w',r.POLICY)
            assert g.read(0x100800,1024)==NEW
            r.key(g,'y','Learned policy active.')
            assert g.read(0x100400,1024)==NEW
            intake(g,name)
            for k in (1,2):work(g,name,k,model='w')
            assert g.frames==[1-veto,veto]
        with r.visit(g,name+'-reopen',0,r.COMPLETE,s):
            settle(g,c,s)
        with r.visit(g,name+'-review',1,r.old.OFFER,s,'stop'):
            g.key('y')
            settle(g,c,s)
        assert read_halted(g)==(r.IMAGE,)+c


def trial(root,tags):
    tag=tags[0]
    receipts={}
    def save(label,parts):
        receipts[label]=store(root,label,tag,parts)
        assert restore(root,label,tag,receipts[label])==parts[1:]
        r.emit('package',label=label,receipt=receipts[label],disks=r.digest(parts[1:]))
    collect(tag,save)
    def load():
        return {name:restore(root,name,tag,receipt) for name,receipt in receipts.items()}
    shots=load()
    failures=damage(root,tag,receipts)
    r.emit('host',dispositions=matrix(shots),refused=failures)
    resume_all(tag,shots)
    mismatches(tag,shots)
    policy(tags[1],'allow','A09F B00C',0)
    policy(tags[2],'veto','A09C B00C',1)
    assert load()==shots
    r.emit('intact',count=len(shots))
    return shots


if __name__=='__main__':
    tags=[secrets.token_hex(4).upper() for _ in range(3)]
    assert len(set(tags))==3
    r.emit('start',tags=tags,pin=PIN,source=SOURCE)
    if len(sys.argv)==2:
        root=Path(sys.argv[1])
        root.mkdir(mode=0o700)
        trial(root,tags)
    else:
        assert len(sys.argv)==1
        with TemporaryDirectory() as tmp:trial(Path(tmp),tags)
    r.emit('passed',visits=r.N)
