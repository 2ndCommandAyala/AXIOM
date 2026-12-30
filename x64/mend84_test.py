"""Rehearse only disposable synthetic sets. Never attach host storage."""
import json,secrets
from hashlib import sha256
from pathlib import Path
from time import monotonic,sleep
import accept83_test as old
from record83 import CASES,files,digest,invalid,SIZE
from recover82_test import desk,check,safe,key,wait,emit,REFUSE,STOP

assert __debug__
IMAGES={
    'mend84.img':'49374627d663de56d4e23f89f843d68f6cbbb4ca176e3058ee452f210fcee6fa',
    'pause84_1.img':'d174e6a25a459b33f2250142e8863f552891248b509df71449da9a7e2ab5dea3',
    'pause84_2.img':'bd514641fbb913e65c8ff7334784300732c4a6f78b28ac8bb146d033bf68ec33',
    'pause84_3.img':'9c493c29630f123edd9bca2c71bb33169956e2aa09bad2c5c69c1e486973c62d',
}
for name,pin in IMAGES.items():
    assert sha256((Path('build')/name).read_bytes()).hexdigest()==pin
PART='Partial review.'
ASK='Fill missing sectors only?'
SEALED='Sealed copies.'
HOLD='HOLD.'
DONE='Copies reconciled. No new event.'
ZERO=bytes(168)


def repair(label,tag,before,state,n,goal=None,*,status=PART,cut=0,action='repair',swap=None):
    old.N+=1
    media=old.Volumes(before,'review')
    image=f'pause84_{cut}.img' if cut else 'mend84.img'
    with desk.boot((Path('build')/image).read_bytes(),scratch_disk=media) as g:
        g.review,g.paths=True,media.vol
        screen=wait(g,status)
        assert 'REVIEW RECOVERY ONLY' in screen[1] and 'SEED 84' in screen[1]
        assert screen[5].startswith('Policy: original') and 'No new acceptance' in screen[12]
        if status!=REFUSE:
            badge='Set: '+tag
            if n: badge+=f'   At boot: {n}/4   Interrupted or restored: history unknown.'
            assert screen[11]==badge,screen[11]
        d=check(g,state)
        assert not any(d[0x400:]) and not any(d[0x228:0x22c]) and not any(d[0x234:0x23c])
        assert not d[0x218] and not d[0x23d] and d[0x390]==n
        old.verify(g,before,old.NONE)
        target,writes,remaining=before,old.NONE,state
        if not n:
            assert status in (HOLD,REFUSE,SEALED) and d[0x211]==6
            for k in ('r','y','v','y','spc','f4','y'): g.key(k)
            old.stop(g)
        elif action in ('queued','stale'):
            for k in (('r+y',) if action=='queued' else ('y','v','d','spc','f4','y')): g.key(k)
            old.stop(g)
        else:
            assert 1<=n<=3 and d[0x211]==4
            key(g,'r',ASK)
            assert g.screen()[11]==badge
            old.verify(g,before,old.NONE)
            if action=='cancel':
                key(g,'esc',PART)
                g.key('y')
                old.stop(g)
            elif action=='stop': old.stop(g)
            elif action=='pending': pass
            elif action=='swap':
                assert before!=swap
                for i,(a,b) in enumerate(zip(before,swap)):
                    if a==b: continue
                    with g.paths[i].open('r+b') as f:
                        for off in range(0,SIZE,512):
                            block=b[off:off+512]
                            if a[off:off+512]!=block:
                                f.seek(off)
                                assert f.write(block)==512
                old.verify(g,swap,old.NONE)
                key(g,'y',REFUSE)
                target,remaining=swap,ZERO
            else:
                assert action=='repair' and goal and n+(cut or 1)<=4
                length=cut or 4-n
                if cut:
                    g.key('y')
                    limit=monotonic()+6
                    while not g.read(0x10023e,1)[0]:
                        assert monotonic()<limit
                        sleep(.01)
                    assert 'HLT=1' in g.call('human-monitor-command',**{'command-line':'info registers'})
                    assert g.screen()[3].startswith(ASK)
                else:
                    key(g,'y',DONE)
                    assert g.screen()[11]==badge
                    for k in ('r','y','y','v','spc'): g.key(k)
                target=goal
                updates=[(2+i%2,1+i//2) for i in range(n,n+length)]
                writes=[sum(u==j for u,_ in updates) for j in range(4)]
                for i,(a,z) in enumerate(zip(before,target)):
                    for off in range(0,SIZE,512):
                        if a[off:off+512]!=z[off:off+512]:
                            assert (i,off//512) in updates and a[off:off+512]==bytes(512)
                            updates.remove((i,off//512))
                assert not updates
        old.verify(g,target,writes)
        d=check(g,remaining)
        assert not any(d[0x400:]) and not any(d[0x228:0x22c]) and not any(d[0x234:0x23c])
        assert not d[0x218] and d[0x23d]==sum(writes)
        emit('repair',id=old.N,case=label,tag=tag,before=digest(before),after=digest(g.result),
             state=remaining.hex(),initial=status,final=g.screen()[3],mode=d[0x211],
             prefix=n,cut=cut,writes=writes,arms=int.from_bytes(d[0x234:0x238],'little'),
             models=int.from_bytes(d[0x228:0x22c],'little'))
        return g.result


def ordinary(tag,name,model):
    base=name+'/'+(model or 'ab')+'/'
    history=old.execute(base,tag,name,model)
    final=old.accept(base+'reference',tag,name,model,history[-1])
    state=files(tag,name,model)[1]
    for n in range(1,4):
        interrupted=old.accept(base+f'cut{n}',tag,name,model,history[-1],n)
        result=repair(base+f'fill{n}',tag,interrupted,state,n,final)
        assert result==final
    repair(base+'sealed',tag,result,state,0,status=SEALED)
    for k,past in enumerate(history[:-1]):
        old.blocked(base+f'old{k}',tag,'work',past[:2]+result[2:])
    return history,final


def cuts(tag):
    end,state=files(tag,'gap','v',progress=4)
    for n in range(1,4):
        partial=files(tag,'gap','v',progress=n)[0]
        for delta in range(1,5-n):
            expected=files(tag,'gap','v',progress=n+delta)[0]
            mark=f'{n}-{delta}'
            saved=repair('pause/'+mark,tag,partial,state,n,expected,cut=delta)
            if n+delta<4:
                repair('restart/'+mark,tag,saved,state,n+delta,end)
            else: repair('restart/'+mark,tag,saved,state,0,status=SEALED)

def controls(tag):
    from fixtures84 import reference_cuts,substitutions
    for t,k,actual,restored,state,sealed in reference_cuts():
        for source,bodies in (('cut',actual),('restored',restored)):
            label=f'equal/{k}/{source}'
            if k==4: repair(label,t,bodies,state,0,status=SEALED)
            else: repair(label,t,bodies,state,k,sealed)
    initial,s=files(tag,'gap','v')
    short,h=files(tag,'gap','v',1)
    b,_=files(tag,'gap','v',progress=2)
    repair('blank',tag,initial,s,0,status=HOLD)
    repair('gap',tag,short,h,0,status=HOLD)
    repair('premature',tag,short[:2]+b[2:],ZERO,0,status=REFUSE)
    for a in ('queued','cancel','pending','stale','stop'):
        repair(a,tag,b,s,2,action=a)
    for label,body in invalid(tag):
        repair('bad/'+label,tag,body,ZERO,0,status=REFUSE)
    for label,n,before,after in substitutions(tag):
        repair('swap/'+label,tag,before,s,n,action='swap',swap=after)


def main():
    from fixtures84 import reference_cuts
    tags=[]
    reserved={c[0] for c in reference_cuts()}|{'FFFFFFFF'}
    while len(tags)<18:
        t=secrets.token_hex(4).upper()
        if t not in reserved and t not in tags: tags.append(t)
    emit('start',images=IMAGES,prior=old.IMAGES,tags=tags)
    i=0
    for name,(_,_,choice) in CASES.items():
        for model in ('',choice or 'w'):
            pair=ordinary(tags[i],name,model)
            if i==1: previous=pair
            i+=1
    cuts(tags[16])
    controls(tags[17])
    old.rollback(tags[1],*previous)
    emit('passed',boots=old.N)


if __name__=='__main__': main()
