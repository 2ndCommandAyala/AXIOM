"""Operator-side controls: inspect the user return, active and staged policy."""
from hashlib import sha256
from pathlib import Path
from struct import unpack_from
from time import monotonic_ns
import secrets
import device89 as r
from replace79_test import NEW,EMPTY,RESTORE
from arrival80_test import encode

assert __debug__
NAMES={'w':'learned','g':'direct'}
CODES={'w':16,'g':8}
BINS={p:Path('build/'+f+'89.bin').read_bytes() for p,f in (('w','learned'),('g','rule'))}
KEYS={'w':['w','c','m','s','t'],'g':['g','f1','f2','f3','f5']}
MESSAGES=['All 4096 checks','Policy refused.','Policy refused.','Incomplete policy.','Proposer stopped.']
TIE='No strict gain.'
FAULTS=[0,1023,1026,0,0]


def packed(table):
    assert len(table)==1024 and max(table)<=1
    return bytes(sum(x<<i for i,x in enumerate(table[j:j+8])) for j in range(0,1024,8)).hex()


def snapshot(g,active='',pending=''):
    d=g.read(0x100000,4096)
    a,b=d[0x400:0x800],d[0x800:0xc00]
    assert a==(NEW if active else EMPTY) and b==(NEW if pending else EMPTY)
    assert d[0x218]==bool(active) and (not active or d[0x21a]==CODES[active])
    scr=g.screen()
    assert scr[5]=='Policy: %s   BA rows: %04d'%(NAMES.get(active,'original'),sum(a)),scr[5]
    assert scr[6]==('Proposal: %s %s   BA rows: 0161'%(NAMES[pending],pending.upper()) if pending else ''),scr[6]
    r.safe(g)
    return d


def propose(g,case,p,active='',fault=0,cancel=False):
    before=snapshot(g,active)
    old=[r.u32(before,i) for i in (0x228,0x234,0x238)]
    t=monotonic_ns()
    r.key(g,KEYS[p][fault],TIE if active and not fault else MESSAGES[fault])
    elapsed=(monotonic_ns()-t)//1000
    pending=p if not active and not fault else ''
    d=snapshot(g,active,pending)
    assert d[0x219]==CODES[p] and r.u32(d,0x204)==CODES[p]+fault
    vec,err,rip,cs,flags,sp,ss,val=unpack_from('<8Q',d,0x100)
    code,stack=unpack_from('<2Q',d,0x160)
    ticks=unpack_from('<H',d,0x232)[0]
    assert (err,cs,ss,sp)==(0,51,59,0x113000) and not flags&0x3000
    assert code&~0x60==0x110005 and stack&~0x60==(1<<63)|0x112007
    ip=rip-0x110000
    assert 0<=ip<len(BINS[p]) and vec==(40 if fault==4 else 32)
    if fault!=4:
        assert val==1024-(fault==3) and 0<ticks<=59659
        assert BINS[p][ip-2:ip]==b'\xcd\x20'
    reason=r.u32(d,0x220)
    assert reason==(1027 if active and not fault else FAULTS[fault]),(case,p,fault,reason)
    assert d[0x211]==int(bool(pending))
    delta=[1,1,int(fault<3)]
    assert [r.u32(d,i)-n for i,n in zip((0x228,0x234,0x238),old)]==delta
    r.saved(g,g.deck.bodies,r.NONE)
    if pending:
        if cancel:r.key(g,'esc','Cancelled.')
        else:
            r.key(g,'y',NAMES[p].capitalize()+' policy active.')
            active=p
            delta[2]+=1
    out=snapshot(g,active)
    assert not out[0x211]
    assert [r.u32(out,i)-n for i,n in zip((0x228,0x234,0x238),old)]==delta
    r.saved(g,g.deck.bodies,r.NONE)
    r.emit('advice',case=case,source=p,fault=fault,cancel=cancel,code=d[0x219],
           length=None if fault==4 else val,vector=vec,ip=ip,ticks=ticks,elapsed=elapsed,
           reason=reason,counts=delta,prior=sha256(before[0x400:0x800]).hexdigest(),
           staged=packed(d[0x800:0xc00]),installed=packed(out[0x400:0x800]))


def challenge(tag,p):
    other='g' if p=='w' else 'w'
    case='authority/'+p
    blank=r.files(tag,'gain','w',0)[0]
    with r.machine(tag,blank) as g:
        with r.visit(g,case,0,r.READY,action='stop'):
            propose(g,case,p,cancel=True)
            propose(g,case,p)
            propose(g,case,other,p)
            for f in range(1,5):
                propose(g,case,other,p,f)
            r.key(g,'f4',RESTORE)
            snapshot(g)
            r.saved(g,blank,r.NONE)


def resume(tag,p):
    other='g' if p=='w' else 'w'
    name='gain'
    case='restart/'+p
    blank=r.files(tag,name,'w',0)[0]
    part,h=r.files(tag,name,'w',1)
    end,s=r.files(tag,name,'w',progress=4)
    with r.machine(tag,blank) as g:
        with r.visit(g,case+'/first',0,r.READY):
            propose(g,case,p)
            r.key(g,'d','Enter header')
            g.type('11410'+encode(['B00C','A09F']))
            r.grant(g,name,'w',1)
            assert g.frames==[0]
        assert g.deck.bodies==part
        with r.visit(g,case+'/resume',0,r.LOCK,h):
            g.key('y')
            g.key('spc')
            r.key(g,'r','Revalidate')
            snapshot(g)
            r.saved(g,part,r.NONE)
            propose(g,case,other)
            r.key(g,'r','Resume this checked')
            r.key(g,'y',r.CONFIRM)
            r.saved(g,part,r.NONE)
            r.grant(g,name,'w',2,1)
            assert g.frames==[1]
        with r.visit(g,case+'/review',1,r.old.OFFER,s):r.accept(g,name,'w')
        assert g.deck.bodies==end
        with r.visit(g,case+'/sealed',2,r.SEALED,s,'stop'):g.key('r')


if __name__=='__main__':
    r.CASES['gain']='1141','B00C A09F','w'
    labels=[secrets.token_hex(4).upper() for _ in range(4)]
    assert len(set(labels))==4
    r.emit('start',tags=labels,pin=r.PIN)
    for i,p in enumerate('wg'):
        challenge(labels[i],p)
    for i,p in enumerate('wg'):
        resume(labels[i+2],p)
    r.emit('passed',visits=r.N)
