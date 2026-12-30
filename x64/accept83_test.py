"""Offline two-role QEMU exercise. Input events only; no host verdicts."""
from contextlib import contextmanager
from hashlib import sha256
from pathlib import Path
from time import monotonic,sleep
import secrets
from recover82_test import (desk,check,safe,wait,key,u32,activate,encode,emit,
                            READY,LOCK,REFUSE,STOP,CONFIRM,COMPLETE,STEP)
from record83 import IDS,SIZE,INPUTS,CASES,files,digest,source,notice_list,invalid,changes

assert __debug__
IMAGES={
    'dispatch83.img':'e8da55c6a29887f31333710f5f5cf3c004b0f51b49f7c0cef82986a0d5eda946',
    'accept83.img':'6e213a810c378735f467cde94a422e433102fc2e8f2db0a2eb21e49edb3cf159',
    'park83_1.img':'fe690022e5f556b6ee495f3553f634f8a01530d3f75dab2a88df3f687143cc4c',
    'park83_2.img':'df14f09b337bd224e7684d0888003baf654ac63c68f8774b45c502b51140a951',
    'park83_3.img':'05ae6c9ed58a2eb23dfe4ef4af1ea01864ae7e9698bdd7683a95a6518acae30b',
    'park83_4.img':'0b52eb35c3081c6bab24536368c2fae661b8f50fc8bd59d80746190700ac9043',
}
for filename,pin in IMAGES.items():
    assert sha256((Path('build')/filename).read_bytes()).hexdigest()==pin

OFFER='Verified shift.'
ASK='Accept this complete set'
LOCAL='Accepted locally.'
KNOWN='Already accepted.'
HOLD='HOLD.'
N=0
NONE=[0]*4
ZERO=bytes(168)

class Volumes:
    def __init__(self,bodies,role):
        self.bodies=bodies
        self.review=role=='review'

    def attach(self,root,args):
        self.vol=[]
        for i,b in enumerate(self.bodies):
            path=root/f'part{i}.raw'
            self.vol.append(path)
            if b is None: continue
            assert len(b)==SIZE
            with path.open('xb') as f: f.write(b)
            assert path.is_file() and not path.is_symlink()
            owner=self.review==(i>=2)
            fmt='cache=writethrough' if owner else 'snapshot=on'
            args.extend(['-drive',f'file={path},if=none,id=vol{i},format=raw,{fmt}',
                         '-device',f'ide-hd,drive=vol{i},bus=ide.{i%2},unit={i//2},serial={IDS[i]}'])


def verify(g,bodies,writes):
    stats={q['device']:q['stats'] for q in g.call('query-blockstats') if q.get('device')}
    assert stats['floppy0']['wr_operations']==0
    assert writes[:2]==[0,0] if g.review else writes[2:]==[0,0]
    for i,b in enumerate(bodies):
        dev=f'vol{i}'
        if b is None:
            assert dev not in stats
            continue
        assert g.paths[i].read_bytes()==b,i
        assert (stats[dev]['wr_operations'],stats[dev]['wr_bytes'])==(writes[i],512*writes[i])
    g.result=tuple(p.read_bytes() if p.exists() else None for p in g.paths)
    g.writes=writes


@contextmanager
def boot(label,tag,role,bodies,status,state=ZERO,park=0):
    global N
    N+=1
    media=Volumes(bodies,role)
    image=('accept83' if media.review else 'dispatch83')+'.img'
    if park: image=f'park83_{park}.img'
    with desk.boot((Path('build')/image).read_bytes(),scratch_disk=media) as g:
        g.paths,g.review,g.frames=media.vol,media.review,[]
        screen=wait(g,status)
        assert ('LOCAL ACCEPTANCE ONLY' if g.review else 'DISPATCH ONLY') in screen[1]
        assert 'SEED 83' in screen[1] and screen[5].startswith('Policy: original')
        if status!=REFUSE: assert screen[11]=='Set: '+tag
        d=check(g,state)
        assert not any(d[0x400:]) and not any(d[0x234:0x23c]) and not u32(d,0x228)
        assert not d[0x218] and not d[0x23d]
        verify(g,bodies,NONE)
        yield g
        verify(g,g.result,g.writes)
        d=g.read(0x100000,4096)
        arms,models=u32(d,0x234),u32(d,0x228)
        assert arms==models+len(g.frames)
        assert d[0x23d]==sum(g.writes)
        if g.review: assert not arms and not any(d[0x400:])
        safe(g)
        emit('boot',id=N,case=label,tag=tag,role=role,initial=status,final=g.screen()[3],
             before=digest(bodies),after=digest(g.result),writes=g.writes,frames=g.frames,
             models=models,arms=arms,mode=d[0x211],state=d[0x2a0:0x348].hex(),park=park)


def stop(g):
    key(g,'f10',STOP)
    assert 'HLT=1' in g.call('human-monitor-command',**{'command-line':'info registers'})


def blocked(label,tag,role,bodies,status=REFUSE,state=ZERO):
    with boot(label,tag,role,bodies,status,state) as g:
        for k in ('v','y','d','ret','spc','r','y','f4','y'): g.key(k)
        stop(g)
        assert not any(g.read(0x100234,4))
        check(g,state)


def grant(g,tag,name,model,k,start=0):
    want,state=files(tag,name,model,k)
    key(g,'ret' if k==1 else 'spc',COMPLETE if state[0]==2 else STEP,k)
    d=check(g,state)
    off=0xc00+96*(k-1)
    pos=d[off+83]
    assert pos==state[6] and d[off+82]==state[32+8*pos]
    assert u32(d,off)==32 and u32(d,off+56)+1==state[35+8*pos]
    assert u32(d,off+92)==k-start+int(bool(model))==u32(d,0x234)
    assert d[off+88:off+90]==bytes([1,0]) and 0<int.from_bytes(d[off+80:off+82],'little')<=59659
    assert not any(d[0xc00:0xc00+96*start])
    g.frames.append(pos)
    verify(g,want,[2*(k-start)]*2+[0,0])
    return g.result


def execute(prefix,tag,name,model):
    row,raw,_=INPUTS[source(name,model)]
    n=len(raw.split())
    snapshots=[files(tag,name,model,0)[0]]
    with boot(prefix+'work',tag,'work',snapshots[0],READY) as g:
        activate(g,model)
        text=row+'0'+encode(raw.split())
        key(g,'d','Enter header')
        g.type(text)
        g.wait(lambda r:r[14]=='Input: '+text)
        for k in range(1,n+1):
            snapshots.append(grant(g,tag,name,model,k))
        assert sorted(g.frames)==list(range(n))
        for k in ('r','y','spc'): g.key(k)
        stop(g)
    return snapshots


def accept(prefix,tag,name,model,bodies,park=0):
    target,state=files(tag,name,model,progress=park or 4)
    with boot(prefix,tag,'review',bodies,OFFER,state,park) as g:
        key(g,'r',ASK)
        verify(g,bodies,NONE)
        if park:
            g.key('y')
            limit=monotonic()+6
            while not g.read(0x10023e,1)[0]:
                assert monotonic()<limit
                sleep(.01)
            assert 'HLT=1' in g.call('human-monitor-command',**{'command-line':'info registers'})
            assert g.screen()[3].startswith(ASK)
        else:
            key(g,'y',LOCAL)
            for k in ('r','y','v','spc','y'): g.key(k)
            stop(g)
        count=park or 4
        verify(g,target,[0,0,(count+1)//2,count//2])
        check(g,state)
        return g.result


def trial(prefix,tag,name,model):
    snapshots=execute(prefix,tag,name,model)
    accepted=accept(prefix+'accept',tag,name,model,snapshots[-1])
    state=files(tag,name,model)[1]
    for role in ('work','review'):
        blocked(prefix+'again-'+role,tag,role,accepted,KNOWN,state)
    for k,past in enumerate(snapshots[:-1]):
        blocked(prefix+f'old-{k}',tag,'work',past[:2]+accepted[2:])
    variant,changed=files(tag,name,model,variant=True)
    assert changed!=state and notice_list(changed)==notice_list(state)
    blocked(prefix+'other',tag,'review',variant[:2]+accepted[2:])
    return snapshots,accepted

def controls(tag,cut_tags):
    b,s=files(tag,'gap','v')
    short,prior=files(tag,'gap','v',1)
    blocked('hidden',tag,'review',short,HOLD,prior)
    blocked('empty',tag,'review',files(tag,'gap','v',0)[0],HOLD)
    for case in ('queued','cancel','pending','reboot','stop'):
        with boot(case,tag,'review',b,OFFER,s) as g:
            if case=='queued': g.key('r+y')
            elif case=='reboot':
                for k in ('y','v','y','f4','y','spc'): g.key(k)
            else:
                key(g,'r',ASK)
                if case=='cancel':
                    key(g,'esc',OFFER)
                    g.key('y')
            if case!='pending': stop(g)
            check(g,s)
    for cut,t in enumerate(cut_tags,1):
        fresh,s=files(t,'gap','v')
        parked=accept(f'cut-{cut}',t,'gap','v',fresh,cut)
        for role in ('work','review'):
            blocked(f'restart-{cut}-{role}',t,role,parked,KNOWN if cut==4 else HOLD,s)
    for label,body in invalid(tag):
        blocked('reject-'+label,tag,'review',body)
    for label,before,after in changes(tag):
        dispatch=label=='before-grant'
        with boot(label,tag,'work' if dispatch else 'review',before,
                  LOCK if dispatch else OFFER,prior if dispatch else s) as g:
            if dispatch:
                activate(g,'v')
                key(g,'r','Resume this checked')
                key(g,'y',CONFIRM)
            else: key(g,'r',ASK)
            assert before!=after
            for i,(a,z) in enumerate(zip(before,after)):
                if a!=z:
                    with g.paths[i].open('r+b') as f:
                        for offset in range(0,SIZE,512):
                            block=z[offset:offset+512]
                            if a[offset:offset+512]!=block:
                                f.seek(offset)
                                assert f.write(block)==512
            verify(g,after,NONE)
            key(g,'spc' if dispatch else 'y',REFUSE)
            verify(g,after,NONE)
            check(g,ZERO)


def rollback(tag,snapshots,accepted):
    # Deliberate counterexamples. The original trial already accepted this set.
    prior,state=files(tag,'gap','v',1)
    assert prior==snapshots[1]
    with boot('joint-work',tag,'work',prior,LOCK,state) as g:
        activate(g,'v')
        key(g,'r','Resume this checked')
        key(g,'y',CONFIRM)
        bodies=grant(g,tag,'gap','v',2,start=1)
        assert bodies==snapshots[-1]
    assert accept('joint-accept',tag,'gap','v',bodies)==accepted
    # Erasing both independent records is enough to repeat local acceptance.
    assert accept('review-rollback',tag,'gap','v',snapshots[-1])==accepted


def main():
    tags=[]
    while len(tags)<21:
        t=secrets.token_hex(4).upper()
        if t!='FFFFFFFF' and t not in tags: tags.append(t)
    emit('start',images=IMAGES,tags=tags)
    index=0
    for name,(_,_,learned) in CASES.items():
        for model in ('',learned or 'w'):
            result=trial(name+'/'+(model or 'ab')+'/',tags[index],name,model)
            if index==1: saved=result
            index+=1
    controls(tags[16],tags[17:])
    rollback(tags[1],*saved)
    emit('passed',boots=N)


if __name__=='__main__': main()
