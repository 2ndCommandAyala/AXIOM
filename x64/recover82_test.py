"""Disposable QEMU only. Writes are guest-only except explicit offline media changes."""
from contextlib import contextmanager
from pathlib import Path
from time import monotonic,sleep
from hashlib import sha256
import sys,json
import desk_test as desk
from arrival80_test import encode,monitor,observe,ACTIONS,LEVELS,safe,u32
from record82 import CASES,INPUTS,IDS,ZERO,SIZE,record,digest

assert __debug__
IMAGE=Path('build/recover82.img').read_bytes()
assert sha256(IMAGE).hexdigest()=='c0a354b68670ce86c407c552e2d081ddb7675f42db69fc43ac42690cfdd0a110'
PARKED={
    5:'7fb07a6fdbbc8bb186a045647389c6d4bfce84cf4e20a3fcfdcceb0aee2b92d8',
    6:'f94c62190b352ed0bde345651cae016487e3c8834f22b820891a14da0edcef31',
    7:'0ef7afbfae4e83799778e86388ee25adfb8d62455c53dc07d8d736e0922681a5',
    8:'a79fa75e713afed8bf11a9a5a6b1af6db590222862efc605bf82fe7fb80815ca',
}
READY='Baseline ready.'
LOCK='LOCKED.'
REFUSE='MEDIA REFUSED.'
UNCERTAIN='UNCERTAIN grant.'
COMPLETE='Complete journal.'
STEP='Step verified.'
CONFIRM='Resume confirmed.'
ASK='All 4096 checks'
MANUAL='AB remainder may delay'
STOP='STOPPED.'
N=0


def emit(kind,**values):
    print(json.dumps(dict(kind=kind,**values),sort_keys=True,separators=(',',':')),flush=True)


class Pair:
    def __init__(self,bodies,serials):
        self.bodies=bodies
        self.serials=serials

    def attach(self,root,args):
        self.vol=[]
        for i,b in enumerate(self.bodies):
            path=root/f'vol{i}.raw'
            self.vol.append(path)
            if b is None: continue
            assert len(b)==SIZE
            with path.open('xb') as f: f.write(b)
            assert path.is_file() and not path.is_symlink()
            args.extend(['-drive',f'file={path},if=none,id=vol{i},format=raw,cache=writethrough',
                         '-device',f'ide-hd,drive=vol{i},bus=ide.{i},unit=0,serial={self.serials[i]}'])


def disk(g,want,writes):
    stats={q['device']:q['stats'] for q in g.call('query-blockstats') if q.get('device')}
    assert stats['floppy0']['wr_operations']==0
    for i,b in enumerate(want):
        if b is None:
            assert f'vol{i}' not in stats
            continue
        assert g.vol[i].read_bytes()==b,i
        s=stats[f'vol{i}']
        assert (s['wr_operations'],s['wr_bytes'])==(writes[i],512*writes[i]),(i,writes)
    g.want,g.writes=want,writes


def wait(g,s,units=None):
    return g.wait(lambda r:r[3].startswith(s) and (units is None or
                  r[15].partition(': ')[2].split()[:1]==['%X'%units]))


def key(g,k,s,units=None):
    g.key(k)
    return wait(g,s,units)


def check(g,state):
    d=g.read(0x100000,4096)
    assert d[0x2a0:0x348]==state
    assert u32(d,0x21c)==sum(bool(k) for k in state[16:18])
    r=g.screen()
    assert r[15].partition(': ')[2].split()==['%X'%state[i] for i in (4,3,23,16,17,1)]
    lines=['']*10
    for i in range(state[3]):
        j,seq,sig,act,t,visible,_,_=state[32+8*i:40+8*i]
        assert 0<t<=visible<=state[4]
        lines[i]='AB'[j]+('%02d'%seq)+'VFCD'[sig]+' '+ACTIONS[act-1]+' @%X'%visible
    assert r[16:21]==[(lines[i].ljust(40)+lines[i+5]).strip() for i in range(5)]
    safe(g)
    return d


@contextmanager
def boot(label,bodies=ZERO,status=READY,serials=IDS,cut=0):
    global N
    media=Pair(bodies,serials)
    image=Path('build/cut82_%d.img'%cut).read_bytes() if cut else IMAGE
    if cut: assert sha256(image).hexdigest()==PARKED[cut]
    with desk.boot(image,scratch_disk=media) as g:
        N+=1
        g.vol=media.vol
        g.cut=cut
        g.frames=[]
        r=wait(g,status)
        assert 'SEED 82' in r[1] and r[5].startswith('Policy: original')
        d=g.read(0x100000,4096)
        assert not any(d[0x400:]) and not any(d[0x228:0x22c]) and not any(d[0x234:0x23c])
        assert not d[0x218] and not d[0x23d] and d[0x211]==(6 if status in (COMPLETE,REFUSE,UNCERTAIN) else 0)
        if status in (REFUSE,READY): assert not any(d[0x2a0:0x350]) and not any(r[16:21])
        g.start=d[0x2a4]
        safe(g)
        disk(g,bodies,[0,0])
        yield g
        disk(g,g.want,g.writes)
        end=g.read(0x100000,4096)
        emit('boot',id=N,case=label,initial=status,cut=cut,before=digest(bodies),after=digest(g.want),
             writes=g.writes,start=g.start,frames=g.frames,models=u32(end,0x228),arms=u32(end,0x234),
             units=end[0x2a4],visible=end[0x2a3],notices=end[0x2b7],mode=end[0x211],
             state=end[0x2a0:0x348].hex(),status=g.screen()[3])


def activate(g,model):
    if model:
        key(g,model,ASK)
        key(g,'y','Learned policy active.')
        assert g.read(0x100218,1)==bytes([1])


def start(g,name,lab=0):
    row,events,model=INPUTS[name]
    activate(g,model)
    text=row+str(lab)+encode(events.split())
    key(g,'d','Enter header')
    g.type(text)
    g.wait(lambda r:r[14]=='Input: '+text and r[3].startswith('Enter header'))


def resume(g,name,manual=False):
    if manual: key(g,'f4',MANUAL)
    else:
        activate(g,INPUTS[name][2])
        key(g,'r','Resume this checked')
    key(g,'y',CONFIRM)
    assert g.read(0x10023f,1)==bytes([int(manual)])
    assert g.read(0x100218,1)==bytes([int(not manual and bool(INPUTS[name][2]))])
    disk(g,g.want,[0,0])


def step(g,name,k,manual=0,lab=0):
    want,state=record(name,2*k,manual,lab)
    key(g,'ret' if k==1 else 'spc',COMPLETE if state[0]==2 else STEP,k)
    d=check(g,state)
    disk(g,want,[2*(k-g.start)]*2)
    calls=u32(d,0x228)
    arms=u32(d,0x234)
    assert arms==calls+k-g.start and d[0x23d]==4*(k-g.start)
    off=0xc00+96*(k-1)
    i=state[6]
    assert d[off+83]==i and d[off+82]==state[32+8*i]
    assert u32(d,off)==32 and u32(d,off+56)+1==state[35+8*i]
    assert u32(d,off+92)==arms and d[off+88:off+90]==bytes([1,0])
    assert 0<int.from_bytes(d[off+80:off+82],'little')<=59659
    assert not any(d[0xc00:0xc00+96*g.start])
    g.frames.append(i)
    return want


def ordinary():
    for name,(_,raw,_) in CASES.items():
        events=raw.split()
        n=len(events)
        actions,proposals,final,count=observe(monitor.load_policy(),events)
        end,state=record(name,2*n)
        assert tuple(ACTIONS[state[35+8*i]-1] for i in range(n))==actions
        assert sum(state[38+8*i] for i in range(n))==count
        assert [(i,('AB'[state[32+8*i]],state[33+8*i],actions[i])) for i in range(n)
                if 4<=state[35+8*i]<=7]==proposals
        assert {j:[state[8+i]-1,LEVELS[state[10+i]]] for i,j in enumerate('AB')}==final
        with boot(name+'/whole') as g:
            start(g,name)
            for k in range(1,n+1): step(g,name,k)
            assert g.want==end
        volumes=ZERO
        for k in range(1,n+1):
            with boot(name+'/grant/'+str(k),volumes,READY if k==1 else LOCK) as g:
                if k==1: start(g,name)
                else:
                    check(g,record(name,2*(k-1))[1])
                    resume(g,name)
                volumes=step(g,name,k)
        assert volumes==end
        with boot(name+'/inspect',volumes,COMPLETE) as g:
            check(g,state)
            key(g,'f10',STOP)
            assert not g.frames


def drill():
    base,state=record('gap',2)
    assert state[3]==0 and state[4]==1 and state[23]==0
    for cut in (5,6,7,8):
        with boot('cut/'+str(cut),cut=cut) as g:
            start(g,'gap')
            step(g,'gap',1)
            g.key('spc')
            limit=monotonic()+6
            while not g.read(0x10023e,1)[0]:
                assert monotonic()<limit
                sleep(.01)
            assert 'HLT=1' in g.call('human-monitor-command',**{'command-line':'info registers'})
            assert not any(g.screen()[16:21])
            sizes=[(cut+1)//2,cut//2]
            want=tuple(record('gap',s)[0][i] for i,s in enumerate(sizes))
            disk(g,want,sizes)
            if cut>=7:
                assert u32(g.read(0x100c60,96),0)==32
                g.frames.append(g.read(0x100c60+83,1)[0])
        with boot('restart/'+str(cut),want,{5:REFUSE,6:UNCERTAIN,7:REFUSE,8:COMPLETE}[cut]) as g:
            if cut in (6,8): check(g,record('gap',cut//2)[1])
            for k in ('spc','y','d','r','f4'): g.key(k)
            key(g,'f10',STOP)
            assert u32(g.read(0x100234,4),0)==0


def manual():
    b,s=record('timing',2)
    with boot('manual/review',b,LOCK) as g:
        check(g,s)
        key(g,'f4',MANUAL)
        key(g,'esc',LOCK)
        key(g,'f4',MANUAL)
        key(g,'y',CONFIRM)
        assert not any(g.read(0x100400,2048))
        b=step(g,'timing',2,2)
    with boot('manual/restart',b,LOCK) as g:
        assert g.read(0x10023f,1)==bytes([1])
        activate(g,'w')
        key(g,'r',LOCK)
        resume(g,'timing',True)
        b=step(g,'timing',3,2)
    with boot('manual/inspect',b,COMPLETE) as g:
        state=record('timing',6,2)[1]
        check(g,state)
        assert state[45]==3 and record('timing',6)[1][45]==2


def controls():
    b,s=record('gap',2)
    with boot('authority',b,LOCK) as g:
        key(g,'r','Revalidate')
        key(g,'d',LOCK)
        key(g,'t','Proposer stopped.')
        assert not any(g.read(0x100400,2048))
        activate(g,'v')
        key(g,'r+y',LOCK)
        key(g,'r','Resume this checked')
        key(g,'esc',LOCK)
        key(g,'r','Resume this checked')
        key(g,'f10',STOP)
        assert u32(g.read(0x100234,4),0)==2 and not any(g.read(0x100400,2048))
        check(g,s)
    for name in ('gap','early'):
        for lab in (4,5,6):
            with boot(f'failure/{name}/{lab}') as g:
                start(g,name,lab)
                step(g,name,1,lab=lab)
                key(g,'spc','Worker stopped.')
                bodies,prior=record(name,3,lab=lab)
                assert not any(g.read(0x100400,2048))
                assert g.read(0x1002a3,1)[0]==prior[3]
                assert u32(g.read(0x100c60,96),0)=={4:32,5:40,6:6}[lab]
                disk(g,bodies,[3,3])
            with boot(f'uncertain/{name}/{lab}',bodies,UNCERTAIN) as g:
                check(g,prior)
                for k in ('v','y','r','n','spc'): g.key(k)
                key(g,'f10',STOP)
                assert not any(g.read(0x100234,4))


def media_tests():
    from record82 import invalid
    for name,bodies,serials in invalid():
        with boot('reject/'+name,bodies,REFUSE,serials) as g:
            key(g,'f10',STOP)
            assert not any(g.read(0x100234,4))
    b,s=record('gap',2)
    for stage in ('review','confirmed','change-y','change-space'):
        with boot(stage,b,LOCK) as g:
            check(g,s)
            activate(g,'v')
            key(g,'r','Resume this checked')
            if stage=='review': continue
            if stage!='change-y': key(g,'y',CONFIRM)
            if stage=='confirmed': continue
            with g.vol[1].open('r+b') as f:
                f.seek(512)
                f.write(bytes(1024))
            key(g,'y' if stage=='change-y' else 'spc',REFUSE)
            disk(g,(b[0],ZERO[1]),[0,0])
            assert not any(g.read(0x100400,2048)) and not any(g.screen()[16:21])
    with boot('no-inheritance',b,LOCK) as g:
        for k in ('y','spc','r'): g.key(k)
        key(g,'f10',STOP)
        check(g,s)
        assert not any(g.read(0x100234,4))


def limits():
    b,s=record('gap',2)
    with boot('queued',b,LOCK) as g:
        key(g,'v+y','Cancelled.')
        assert not any(g.read(0x100400,1024))
        key(g,'f4+y',LOCK)
        key(g,'f10',STOP)
        check(g,s)
    for name in ('over-a','over-b'):
        pair,state=record(name,4)
        for k in (0,2):
            with boot(f'{name}/{k}',pair if k else ZERO,LOCK if k else READY) as g:
                if k: resume(g,name)
                else:
                    start(g,name)
                    step(g,name,1)
                    step(g,name,2)
                key(g,'spc','Budget exhausted.')
                assert u32(g.read(0x100234,4),0)==int(bool(INPUTS[name][2]))+2-k
                assert not any(g.read(0x100400,2048))
                assert g.read(0x1002a0,168)==bytes([3,1])+state[2:]
                disk(g,pair,[4-2*k]*2)
    # A coherent old pair is NOT freshness evidence. Demonstrate the limit.
    for i in (1,2):
        with boot(f'joint/{i}',b,LOCK) as g:
            resume(g,'gap')
            step(g,'gap',2)
            assert g.frames==[0]


if __name__=='__main__':
    emit('start',image=sha256(IMAGE).hexdigest())
    ordinary()
    manual()
    controls()
    drill()
    media_tests()
    limits()
    emit('passed',boots=N)
