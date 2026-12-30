"""Observe Seed 90 on the same disposable BIOS rig as Seed 88."""
from contextlib import contextmanager
from hashlib import sha256
from pathlib import Path
from time import monotonic_ns,sleep
from return86_test import (old,desk,wait,check,key,safe,u32,rig,emit,start,activate,
                           ASK,NEUTRAL,TITLES,READY,LOCK,REFUSE,PART,DONE,STEP,
                           SEALED,HOLD,CONFIRM,COMPLETE,NONE,ZERO,CANCEL,Machine,
                           observe,clear,BOOT,HARD,RESUME,RESET,POLICY)
from record88 import CASES,files,digest

assert __debug__
IMAGE=Path('build/preview90.img').read_bytes()
PIN=sha256(IMAGE).hexdigest()
assert PIN=='a1c0d37740f2ad57c31a029fd7f86493a1d08a85b946e64a2284256882c537b9'
QUESTION='Return to boot menu?'
N=0

def media(g,bodies,total):
    deck=g.deck
    assert g.proc.pid==g.pid and g.proc.poll() is None and g.sock is g.connection
    assert [p.stat().st_ino for p in deck.files]==deck.identity
    assert deck.path.read_bytes()==IMAGE
    assert tuple(p.read_bytes() for p in deck.vol)==bodies
    stats={q['device']:q['stats'] for q in g.call('query-blockstats') if q.get('device')}
    for dev,n in zip(['floppy0','vol0','vol1','vol2','vol3'],[0]+total):
        s=stats[dev]
        assert (s['wr_operations'],s['wr_bytes'])==(n,512*n),(dev,s,n)


def clear(g):
    for a,n in ((0x100000,4096),(0x110000,4096),(0x112000,4096),(0x114000,12288)):
        assert not any(g.read(a,n)),hex(a)


def neutral(g):
    r=g.wait(lambda r:'SEED 90' in r[2] and r[16].startswith(NEUTRAL))
    assert not any(r[17:]) and not any(g.deck.tag in line for line in r)
    assert g.read(0x41a,2)==g.read(0x41c,2)
    clear(g)


@contextmanager
def machine(tag,bodies):
    with rig(tag,bodies,image=IMAGE) as deck:
        m=Machine(deck)
        with desk.boot(IMAGE,scratch_disk=m) as g:
            g.pid,g.connection,g.deck,g.fw=g.proc.pid,g.sock,deck,m.fw
            g.total,g.returns,g.terminal=NONE,0,False
            observe(g)
            neutral(g)
            media(g,bodies,NONE)
            assert not g.events and g.fw.read_bytes().count(BOOT)==1
            yield g
            assert g.terminal
            media(g,deck.bodies,g.total)
            assert len(g.events)==2*g.returns


def boundary(g,action):
    events=len(g.events)
    fw=g.fw.read_bytes()
    assert events==2*g.returns and fw.count(BOOT)==1+g.returns
    if action in ('stop','chord'):
        g.key('f10' if action=='stop' else 'f9+f8')
    else:
        key(g,'f9',QUESTION)
        clear(g)
        safe(g)
        media(g,g.deck.bodies,g.total)
        assert events==len(g.events)
        t=monotonic_ns()
        g.key(action)
        if action=='f8':
            neutral(g)
            us=(monotonic_ns()-t)//1000
            media(g,g.deck.bodies,g.total)
            log=g.fw.read_bytes()
            assert log.startswith(fw)
            new=log[len(fw):]
            assert all(new.count(x)==1 for x in (RESUME,HARD,BOOT))
            assert new.index(RESUME)<new.index(HARD)<new.index(BOOT)
            assert g.events[events:]==[RESET,RESET]
            g.returns+=1
            # Stale confirmation alone cannot choose a role.
            g.key('y')
            g.wait(lambda r:'SEED 90' in r[2] and r[16].startswith(CANCEL))
            clear(g)
            return dict(events=g.events[events:],firmware='resume/hard/floppy',us=us)
    wait(g,'STOPPED. Cold boot required.')
    g.key('f8')
    g.key('y')
    sleep(.04)
    regs=g.call('human-monitor-command',**{'command-line':'info registers'})
    assert 'HLT=1' in regs and g.screen()[3].startswith('STOPPED.')
    assert events==len(g.events) and g.fw.read_bytes()==fw
    if action!='stop':clear(g)
    g.terminal=True
    return dict(events=[],firmware='halt',us=0)


def saved(g,bodies,delta):
    assert (delta[:2]==[0,0] if g.review else delta[2:]==[0,0])
    total=[a+b for a,b in zip(g.total,delta)]
    media(g,bodies,total)
    g.result,g.delta=bodies,delta


@contextmanager
def visit(g,case,role,initial,state=ZERO,action='f8'):
    global N
    N+=1
    assert not g.terminal
    before=g.deck.bodies
    g.preview=0
    g.review,g.frames=role!=0,[]
    g.key(str(role+1))
    g.wait(lambda r:'SEED 90' in r[2] and r[16].startswith(ASK[role]))
    clear(g)
    media(g,before,g.total)
    rows=key(g,'y',initial)
    assert TITLES[role] in rows[1] and rows[5].startswith('Policy: original')
    assert 'F9 menu' in rows[10] and 'F10 stop' in rows[10]
    guard=Path('build/prefix88.bin').read_bytes()
    for address in (0x10000,0x12000):
        assert g.read(address,8192).count(guard)==1
    if role==0:
        code=g.read(0x8000,8192)
        for module in ('gate79','learned89','rule89'):
            assert code.count(Path('build/'+module+'.bin').read_bytes())==1
        assert 'SEED 90' in rows[1]
        assert code.count(Path('build/fit90.dat').read_bytes())==1
        assert ('P prepare' if initial==COMPLETE else 'W learned  G direct') in rows[10]
    if initial!=REFUSE: assert rows[11].startswith('Set: '+g.deck.tag)
    d=check(g,state)
    assert not d[0x218] and not any(d[0x228:0x22c]) and not any(d[0x234:0x23c])
    assert not any(d[0x400:]) and not d[0x23d]
    safe(g)
    saved(g,before,NONE)
    yield
    saved(g,g.result,g.delta)
    d=g.read(0x100000,4096)
    models,arms=u32(d,0x228),u32(d,0x234)
    if g.preview:
        assert role==0 and initial==COMPLETE and not models and not g.frames
        assert d[0x23c]==3 and d[0x2a0:0x348]==state and g.delta==NONE
    assert arms==models+len(g.frames)+g.preview and d[0x23d]==sum(g.delta)
    if role: assert not arms and not any(d[0x3d0:])
    safe(g)
    final=g.screen()[3]
    g.deck.bodies=g.result
    g.total=[a+b for a,b in zip(g.total,g.delta)]
    result=boundary(g,action)
    media(g,g.result,g.total)
    if g.preview and action=='stop':
        after=g.read(0x100000,4096)
        assert u32(after,0x234)==arms and not any(after[0x3d0:])
    assert len(g.events)==g.returns*2
    emit('visit',id=N,case=case,role=role,tag=g.deck.tag,initial=initial,final=final,
         before=digest(before),after=digest(g.result),writes=g.delta,total=g.total,
         frames=g.frames,models=models,arms=arms,mode=d[0x211],state=d[0x2a0:0x348].hex(),
         action=action,transition=result,returns=g.returns,same_process=True,same_files=True)


def grant(g,name,model,k,resumed=0):
    bodies,s=files(g.deck.tag,name,model,k)
    key(g,'ret' if k==1 else 'spc',COMPLETE if s[0]==2 else STEP,k)
    d=check(g,s)
    off=0xc00+96*(k-1)
    pos=d[off+83]
    assert pos==s[6] and d[off+82]==s[32+8*pos]
    assert u32(d,off)==32 and u32(d,off+56)+1==s[35+8*pos]
    assert u32(d,off+92)==k-resumed+int(bool(model))==u32(d,0x234)
    assert d[off+88:off+90]==bytes([1,0]) and 0<int.from_bytes(d[off+80:off+82],'little')<=59659
    assert not any(d[0xc00:0xc00+96*resumed])
    g.frames.append(pos)
    saved(g,bodies,[2*(k-resumed)]*2+[0,0])


def accept(g,name,model):
    key(g,'r',old.ASK)
    saved(g,g.deck.bodies,NONE)
    key(g,'y',old.LOCAL)
    z,s=files(g.deck.tag,name,model,progress=4)
    check(g,s)
    saved(g,z,[0,0,2,2])
