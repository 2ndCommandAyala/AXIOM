"""Guest-only returns in disposable offline QEMU PCs. No host reset command."""
import json,secrets
from pathlib import Path
from contextlib import contextmanager
from time import monotonic_ns,sleep
from hashlib import sha256
import roles85_test as previous
from roles85_test import (old,desk,wait,check,key,safe,u32,rig,emit,files,digest,start,
                          activate,ASK,NEUTRAL,TITLES,READY,LOCK,REFUSE,PART,DONE,STEP,
                          SEALED,HOLD,CONFIRM,COMPLETE,NONE,ZERO,CASES,CANCEL)
from recover82_test import ASK as POLICY

assert __debug__
IMAGE=Path('build/return86.img').read_bytes()
PIN=sha256(IMAGE).hexdigest()
assert PIN=='6c9ea7de3134cbcf9ca55438dd997ae6e29ea54c002fa0b31af72fc82a617340'
QUESTION='Return to boot menu?'
BOOT=b'Booting from 0000:7c00'
HARD=b'Attempting a hard reboot'
RESUME=b'In 32bit resume'
RESET=dict(guest=True,reason='guest-reset')
N=0


class Machine:
    def __init__(self,deck):
        self.deck=deck

    def attach(self,root,args):
        assert args.count('-no-reboot')==1 and not self.deck.overlay
        args.remove('-no-reboot')
        self.fw=root/'firmware.log'
        args+=['-chardev','file,id=fw,path='+str(self.fw),
               '-device','isa-debugcon,iobase=0x402,chardev=fw']
        self.deck.attach(root,args)


def observe(g):
    # Keep reset events from the same QMP stream. Only keys can change
    # the guest; all other operations are reads into the temporary rig.
    def call(name,**kw):
        assert name in ('pmemsave','query-blockstats','input-send-event','human-monitor-command')
        if name=='human-monitor-command':assert kw=={'command-line':'info registers'}
        if name=='pmemsave':assert kw['filename']==str(g.root/'mem')
        g.sock.sendall(json.dumps(dict(execute=name,arguments=kw)).encode()+b'\n')
        while True:
            obj=json.loads(g.reader.readline())
            if 'event' not in obj:
                assert 'return' in obj,obj
                return obj['return']
            if obj['event']=='RESET':
                assert obj['data']==RESET
                g.events.append(obj['data'])
            else:
                assert obj['event'] not in ('SHUTDOWN','STOP','RESUME','SUSPEND')
    g.events=[]
    g.call=call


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
    r=g.wait(lambda r:'SEED 86' in r[2] and r[16].startswith(NEUTRAL))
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
            g.wait(lambda r:'SEED 86' in r[2] and r[16].startswith(CANCEL))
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
    g.review,g.frames=role!=0,[]
    g.key(str(role+1))
    g.wait(lambda r:'SEED 86' in r[2] and r[16].startswith(ASK[role]))
    clear(g)
    media(g,before,g.total)
    rows=key(g,'y',initial)
    assert TITLES[role] in rows[1] and rows[5].startswith('Policy: original')
    assert 'F9 menu' in rows[10] and 'F10 stop' in rows[10]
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
    assert arms==models+len(g.frames) and d[0x23d]==sum(g.delta)
    if role: assert not arms and not any(d[0x400:])
    safe(g)
    final=g.screen()[3]
    g.deck.bodies=g.result
    g.total=[a+b for a,b in zip(g.total,g.delta)]
    result=boundary(g,action)
    media(g,g.result,g.total)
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


def trial(tag,name,model):
    p=name+'/'+(model or 'ab')+'/'
    a=files(tag,name,model,0)[0]
    z,s=files(tag,name,model,progress=4)
    with machine(tag,a) as g:
        with visit(g,p+'dispatch',0,READY):
            n=start(g,name,model)
            for i in range(1,n+1):grant(g,name,model,i)
            assert sorted(g.frames)==list(range(n))
        with visit(g,p+'review',1,old.OFFER,s):accept(g,name,model)
        assert g.deck.bodies==z
        with visit(g,p+'repeat',1,old.KNOWN,s):g.key('y')
        with visit(g,p+'sealed',2,SEALED,s,'stop'):g.key('r')
    earlier=files(tag,name,model,n-1)[0][:2]+z[2:]
    with machine(tag,earlier) as g:
        with visit(g,p+'older',0,REFUSE,action='stop'):
            for k in ('v','y','d','spc','r','y'):g.key(k)


def recovery(tag):
    p='common/'
    z,s=files(tag,'gap','v',progress=4)
    a=files(tag,'gap','v',0)[0]
    h=files(tag,'gap','v',1)[1]
    with machine(tag,a) as g:
        with visit(g,p+'blank',2,HOLD):g.key('y')
        with visit(g,p+'hidden',0,READY):
            start(g,'gap','v')
            grant(g,'gap','v',1)
            assert not any(g.screen()[16:21])
        with visit(g,p+'incomplete',1,HOLD,h):
            assert not any(g.screen()[16:21])
        with visit(g,p+'locked',0,LOCK,h):
            assert not any(g.screen()[16:21])
            g.key('y')
            g.key('spc')
            key(g,'r','Revalidate')
            saved(g,g.deck.bodies,NONE)
            activate(g,'v')
            key(g,'r','Resume this checked')
            key(g,'y',CONFIRM)
            saved(g,g.deck.bodies,NONE)
            grant(g,'gap','v',2,1)
        with visit(g,p+'pending',1,old.OFFER,s):key(g,'r',old.ASK)
        with visit(g,p+'withdrawn',1,old.OFFER,s):g.key('y')
        with visit(g,p+'review',1,old.OFFER,s):accept(g,'gap','v')
        with visit(g,p+'known',0,old.KNOWN,s,'stop'):g.key('spc')
    for n in range(1,4):
        partial=old.accept('cut/'+str(n),tag,'gap','v',files(tag,'gap','v')[0],park=n)
        assert partial==files(tag,'gap','v',progress=n)[0]
        with machine(tag,partial) as g:
            with visit(g,p+'paused'+str(n),0,HOLD,s):g.key('spc')
            with visit(g,p+'repair'+str(n),2,PART,s):
                assert f'At boot: {n}/4' in g.screen()[11]
                key(g,'r','Fill missing sectors only?')
                saved(g,partial,NONE)
                key(g,'y',DONE)
                saved(g,z,[0,0,2-(n+1)//2,2-n//2])
                check(g,s)
            with visit(g,p+'verified'+str(n),1,old.KNOWN,s,'stop'):g.key('y')


def controls(tag):
    a,_=files(tag,'gap','v',0)
    b,h=files(tag,'gap','v',1)
    c,s=files(tag,'gap','v')
    part=files(tag,'gap','v',progress=1)[0]
    for label,role,bodies,status,state in (
          ('model',0,a,READY,ZERO),('input',0,a,READY,ZERO),('resume',0,b,LOCK,h),
          ('accept',1,c,old.OFFER,s),('repair',2,part,PART,s)):
        with machine(tag,bodies) as g:
            with visit(g,'drop/'+label,role,status,state):
                if label=='model':key(g,'v',POLICY)
                if label=='input':start(g,'gap','v')
                if label=='resume':
                    activate(g,'v')
                    key(g,'r','Resume this checked')
                if label=='accept':key(g,'r',old.ASK)
                if label=='repair':key(g,'r','Fill missing sectors only?')
            with visit(g,'fresh/'+label,role,status,state,'stop'):
                g.key('y')
                g.key('spc')
                sleep(.04)
                assert g.screen()[5].startswith('Policy: original')
                assert not any(g.read(0x100218,1))
                assert not any(g.read(0x100240,48))
                assert not any(g.read(0x100400,3072))
                check(g,state)
    for role,bodies,status,state in ((0,a,READY,ZERO),(1,c,old.OFFER,s),(2,part,PART,s)):
        for action in ('esc','f10','chord','f8+y'):
            with machine(tag,bodies) as g:
                with visit(g,'halt/'+str(role)+'/'+action,role,status,state,action):
                    if role==0:activate(g,'v')
                    if role==1:key(g,'r',old.ASK)
                    if role==2:key(g,'r','Fill missing sectors only?')


def main():
    tags=[]
    while len(tags)<18:
        t=secrets.token_hex(4).upper()
        if t not in tags:tags.append(t)
    emit('start',pin=PIN,tags=tags)
    i=0
    for name,(_,_,choice) in CASES.items():
        for model in ('',choice or 'w'):
            trial(tags[i],name,model)
            i+=1
    recovery(tags[16])
    controls(tags[17])
    emit('passed',visits=N,cuts=old.N)


if __name__=='__main__':main()
