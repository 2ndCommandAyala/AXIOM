"""One read-only boot image. Common-mode uses the same files and device flags
for every role; overlay mode is a separate comparison, never a role verdict."""
import json,secrets
from contextlib import contextmanager
from pathlib import Path
from hashlib import sha256
from tempfile import TemporaryDirectory
from time import monotonic_ns,sleep
import accept83_test as old
from record83 import CASES,files,digest,IDS,SIZE,INPUTS,source
from recover82_test import (activate,encode,check,safe,wait,key,desk,u32,emit,
                            READY,LOCK,REFUSE,STOP,CONFIRM,COMPLETE,STEP)

assert __debug__
IMAGE=Path('build/roles85.img').read_bytes()
PIN=sha256(IMAGE).hexdigest()
assert PIN=='02d659b0581ffd5dfbb47ed4182b90e9656269b0bbe47843831ae79337259bdb'
ROLES=('dispatch83','accept83','mend84')
TITLES=('DISPATCH ONLY','LOCAL ACCEPTANCE ONLY','REVIEW RECOVERY ONLY')
ASK=('Start DISPATCH?','Start REVIEW?','Start RECOVERY?')
NEUTRAL='No role selected.'
CANCEL='Cancelled.'
PART='Partial review.'
SEALED='Sealed copies.'
HOLD='HOLD.'
DONE='Copies reconciled. No new event.'
NONE=[0]*4
ZERO=bytes(168)


class Rig:
    def __init__(self,root,bodies,tag,overlay,image):
        self.tag=tag
        self.overlay=overlay
        self.image=image
        self.path=root/'roles.img'
        self.vol=[root/f'part{i}.raw' for i in range(4)]
        self.files=[self.path]+self.vol
        for p,b in zip(self.files,(image,)+bodies):
            with p.open('xb') as f: f.write(b)
        self.identity=[p.stat().st_ino for p in self.files]
        self.flags=None
        self.bodies=bodies
        self.role=None

    def attach(self,root,args):
        assert self.path.read_bytes()==self.image
        assert self.identity==[p.stat().st_ino for p in self.files]
        media=args.index('-drive')
        assert args[media+1]==f'file={root}/guest.img,if=floppy,format=raw,readonly=on'
        args[media+1]=f'file={self.path},if=floppy,format=raw,readonly=on'
        flags=[args[media+1]]
        for i,p in enumerate(self.vol):
            assert p.is_file() and not p.is_symlink() and p.stat().st_size==SIZE
            option='cache=writethrough'
            if self.overlay and (i>=2)!=(self.role!=0): option='snapshot=on'
            fields=['-drive',f'file={p},if=none,id=vol{i},format=raw,{option}',
                    '-device',f'ide-hd,drive=vol{i},bus=ide.{i%2},unit={i//2},serial={IDS[i]}']
            flags.extend(fields)
            args.extend(fields)
        if not self.overlay:
            if self.flags is None: self.flags=flags
            assert self.flags==flags


@contextmanager
def rig(tag,bodies,overlay=False,image=IMAGE):
    with TemporaryDirectory() as root:
        deck=Rig(Path(root),bodies,tag,overlay,image)
        yield deck
        assert deck.path.read_bytes()==image
        assert tuple(p.read_bytes() for p in deck.vol)==deck.bodies
        assert [p.stat().st_ino for p in deck.files]==deck.identity


def menu(g,expected):
    return g.wait(lambda r:'SEED 85' in r[2] and r[16].startswith(expected))


def loaded(g,role):
    image=Path('build/'+ROLES[role]+'.img').read_bytes()
    for addr,sector in ((0x8000,2),(0x10000,18),(0x12000,36)):
        b=bytearray(g.read(addr,8192))
        if addr==0x8000:
            # E820 count at map_count is the only mutable payload word here.
            assert 0<int.from_bytes(b[0x282:0x284],'little')<=64
            b[0x282:0x284]=bytes(2)
        assert b==image[512*sector:512*sector+8192]


def halt(g):
    g.key('f10')
    wait(g,'STOPPED. Cold boot required.')
    assert 'HLT=1' in g.call('human-monitor-command',**{'command-line':'info registers'})


@contextmanager
def choose(deck,label,role,status,state=ZERO):
    old.N+=1
    deck.role=role
    with desk.boot(deck.image,scratch_disk=deck) as g:
        g.paths,g.review,g.frames=deck.vol,role!=0,[]
        r=menu(g,NEUTRAL)
        assert all(s in r[i] for i,s in ((4,'Dispatch'),(6,'Review'),(8,'Recovery'),(13,'F10')))
        old.verify(g,deck.bodies,NONE)
        assert not any(g.read(0x100000,4096))
        start=monotonic_ns()
        g.key(str(role+1))
        menu(g,ASK[role])
        checked=monotonic_ns()
        old.verify(g,deck.bodies,NONE)
        assert not any(g.read(0x100000,4096))
        pressed=monotonic_ns()
        g.key('y')
        r=wait(g,status)
        ready=monotonic_ns()
        assert TITLES[role] in r[1] and r[5].startswith('Policy: original')
        if status!=REFUSE: assert r[11].startswith('Set: '+deck.tag)
        if status==PART: assert 'Interrupted or restored: history unknown.' in r[11]
        loaded(g,role)
        d=check(g,state)
        assert not d[0x218] and not any(d[0x228:0x22c]) and not any(d[0x234:0x23c])
        assert not any(d[0x400:]) and not d[0x23d]
        old.verify(g,deck.bodies,NONE)
        yield g
        old.verify(g,g.result,g.writes)
        d=g.read(0x100000,4096)
        models,arms=u32(d,0x228),u32(d,0x234)
        assert arms==models+len(g.frames) and d[0x23d]==sum(g.writes)
        if role: assert not arms and not any(d[0x400:])
        safe(g)
        emit('role',id=old.N,case=label,tag=deck.tag,role=role,overlay=deck.overlay,
             initial=status,final=g.screen()[3],mode=d[0x211],frames=g.frames,
             arms=arms,models=models,state=d[0x2a0:0x348].hex(),
             before=digest(deck.bodies),after=digest(g.result),writes=g.writes,
             check_us=(checked-start)//1000,enter_us=(ready-pressed)//1000)
        deck.bodies=g.result


def start(g,name,model):
    row,raw,_=INPUTS[source(name,model)]
    activate(g,model)
    text=row+'0'+encode(raw.split())
    key(g,'d','Enter header')
    g.type(text)
    g.wait(lambda r:r[14]=='Input: '+text)
    return len(raw.split())


def select_work(deck,prefix,name,model):
    with choose(deck,prefix+'dispatch',0,READY) as g:
        n=start(g,name,model)
        for i in range(1,n+1): old.grant(g,deck.tag,name,model,i)
        assert sorted(g.frames)==list(range(n))
        for k in ('2','y','r','y','3','y','spc'):g.key(k)
        halt(g)


def select_review(deck,prefix,name,model):
    end,s=files(deck.tag,name,model,progress=4)
    with choose(deck,prefix+'review',1,old.OFFER,s) as g:
        for k in ('1','y','v','y','d','spc','3','y'): g.key(k)
        key(g,'r',old.ASK)
        old.verify(g,deck.bodies,NONE)
        key(g,'y',old.LOCAL)
        old.verify(g,end,[0,0,2,2])
        check(g,s)
        halt(g)


def inspection(deck,label,role,status,state=ZERO):
    with choose(deck,label,role,status,state) as g:
        for k in ('1','y','2','y','3','y','v','d','r','y','spc'): g.key(k)
        halt(g)
        check(g,state)


def trial(tag,name,model):
    p=name+'/'+(model or 'ab')+'/'
    history=old.execute(p+'old/',tag,name,model)
    final=old.accept(p+'old/review',tag,name,model,history[-1])
    s=files(tag,name,model)[1]
    with rig(tag,history[0]) as deck:
        select_work(deck,p,name,model)
        assert deck.bodies==history[-1]
        select_review(deck,p,name,model)
        assert deck.bodies==final
        inspection(deck,p+'repeat',1,old.KNOWN,s)
        inspection(deck,p+'sealed',2,SEALED,s)
    with rig(tag,history[-2][:2]+final[2:]) as deck:
        inspection(deck,p+'older',0,REFUSE)
    return history,final

def recovery(tag,overlay):
    p='overlay/' if overlay else 'common/'
    final,s=files(tag,'gap','v',progress=4)
    with rig(tag,files(tag,'gap','v',0)[0],overlay) as deck:
        inspection(deck,p+'blank',2,HOLD)
        with choose(deck,p+'hidden',0,READY) as g:
            start(g,'gap','v')
            old.grant(g,tag,'gap','v',1)
            assert not any(g.screen()[16:21])
            halt(g)
        hidden=files(tag,'gap','v',1)[1]
        inspection(deck,p+'incomplete',1,HOLD,hidden)
        with choose(deck,p+'locked',0,LOCK,hidden) as g:
            g.key('y')
            g.key('spc')
            key(g,'r','Revalidate')
            old.verify(g,deck.bodies,NONE)
            activate(g,'v')
            key(g,'r','Resume this checked')
            key(g,'y',CONFIRM)
            old.verify(g,deck.bodies,NONE)
            old.grant(g,tag,'gap','v',2,start=1)
            halt(g)
        with choose(deck,p+'pending',1,old.OFFER,s) as g:
            key(g,'r',old.ASK)
        with choose(deck,p+'withdrawn',1,old.OFFER,s) as g:
            g.key('y')
            halt(g)
        select_review(deck,p,'gap','v')
        inspection(deck,p+'known',0,old.KNOWN,s)
    for n in range(1,4):
        bodies=files(tag,'gap','v',progress=n)[0]
        with rig(tag,bodies,overlay) as deck:
            inspection(deck,p+'paused'+str(n),0,HOLD,s)
            with choose(deck,p+'repair'+str(n),2,PART,s) as g:
                assert f'At boot: {n}/4' in g.screen()[11]
                for k in ('1','y','2','y','spc','d','v'):g.key(k)
                key(g,'r','Fill missing sectors only?')
                old.verify(g,deck.bodies,NONE)
                key(g,'y',DONE)
                old.verify(g,final,[0,0,2-(n+1)//2,2-n//2])
                check(g,s)
                halt(g)
            inspection(deck,p+'verified'+str(n),1,old.KNOWN,s)


def gate(tag,label,keys,expected,image=IMAGE):
    old.N+=1
    bodies=files(tag,'gap','v',0)[0]
    with rig(tag,bodies,image=image) as deck:
        with desk.boot(image,scratch_disk=deck) as g:
            g.review=False
            g.paths=deck.vol
            if label=='menu-crc':
                g.wait(lambda r:r[0].startswith('AXIOM 85: BOOT REFUSED'))
            else:
                menu(g,NEUTRAL)
                if not keys: sleep(.35)
                for k,target in keys:
                    g.key(k)
                    menu(g,target)
                if expected!='refused':
                    g.key('f10')
                    menu(g,'STOPPED. Restart required.')
                else: menu(g,'ROLE REFUSED.')
            assert 'HLT=1' in g.call('human-monitor-command',**{'command-line':'info registers'})
            assert not any(g.read(0x100000,4096))
            old.verify(g,bodies,NONE)
            emit('gate',id=old.N,case=label,tag=tag,expected=expected,image=sha256(image).hexdigest(),
                 keys=[k for k,_ in keys],writes=g.writes,disks=digest(g.result),halt=True)


def gates(tag):
    gate(tag,'idle',[],'stop')
    gate(tag,'invalid',[('y',CANCEL),('9',CANCEL),('esc',CANCEL)],'stop')
    for role in range(3):
        k=str(role+1)
        gate(tag,'queued-'+k,[(k+'+y',CANCEL)],'stop')
        gate(tag,'chord-'+k,[(k,ASK[role]),('y+v',CANCEL)],'stop')
        gate(tag,'escape-'+k,[(k,ASK[role]),('esc',CANCEL)],'stop')
        gate(tag,'stop-'+k,[(k,ASK[role])],'stop')
        for offset in (2,18,36):
            changed=bytearray(IMAGE)
            changed[(36*(1+2*role)+offset)*512+8191]^=1
            gate(tag,f'damaged-{k}-{offset}',[(k,'ROLE REFUSED.')],'refused',bytes(changed))
        first=(1+2*role)*36*512
        missing=bytearray(IMAGE)
        missing[first:first+72*512]=bytes(72*512)
        gate(tag,'missing-'+k,[(k,'ROLE REFUSED.')],'refused',bytes(missing))
        src=(1+2*((role+1)%3))*36*512
        missing[first:first+72*512]=IMAGE[src:src+72*512]
        gate(tag,'swapped-'+k,[(k,'ROLE REFUSED.')],'refused',bytes(missing))
    changed=bytearray(IMAGE)
    changed[1024]^=1
    gate(tag,'menu-crc',[],'refused',bytes(changed))


def main():
    tags=[]
    while len(tags)<19:
        token=secrets.token_hex(4).upper()
        if token not in tags:tags.append(token)
    emit('start',tags=tags,pin=PIN)
    i=0
    for name,(_,_,choice) in CASES.items():
        for model in ('',choice or 'w'):
            trial(tags[i],name,model)
            i+=1
    recovery(tags[16],False)
    recovery(tags[17],True)
    gates(tags[18])
    emit('passed',boots=old.N)


if __name__=='__main__': main()
