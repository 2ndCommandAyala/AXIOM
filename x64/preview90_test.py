"""QEMU observations for local preview, including actual task return frames."""
from pathlib import Path
from struct import unpack_from
from itertools import product
from time import sleep
from hashlib import sha256
import secrets,sys
import device90 as r
from arrival80_test import encode

assert __debug__
FIT=Path('build/fit90.dat').read_bytes()
assert sha256(FIT).hexdigest()=='368c95d2cfd2d5fbb0bd3064361fe85c42ca92a6b3c1836c3c84f34789d8055d'
PROMPT='Confirm this mode'
READY='Ready. Request A or B.'
BACK='Restored. Demand only.'
DONE='Checked detail.'
HELD='Refused. No answer.'
NONE=bytes(128)


def detail(s,j):
    records=[s[i:i+8] for i in range(32,32+8*s[2],8) if s[i]==j]
    return bytes([len(records),sum(4<=v[3]<=7 for v in records),
                  sum(v[2]==2 for v in records),records[-1][1]])


def check(g,s,phase,answer=''):
    d=r.check(g,s)
    assert d[0x211]==6 and d[0x23c:0x23e]==bytes([3,0])
    assert d[0x3d0]==phase and not any(d[0x400:0xc00]) and not any(d[0xd80:])
    assert r.u32(d,0x234)==g.preview
    assert not r.u32(d,0x228) and not d[0x218]
    scr=g.screen()
    assert scr[22]==answer and all('Detail (hex)' not in line for i,line in enumerate(scr) if i!=22)
    if not answer:assert not any(d[0x3dc:0x3e0])
    r.saved(g,g.deck.bodies,r.NONE)
    return d


def frames(d,keys,base):
    out=[]
    for i in range(3):
        b=d[0xc00+i*128:0xc80+i*128]
        if i+3 not in keys:
            assert b==NONE
            continue
        vec,err,ip,cs,flags,sp,ss,val,code,stack=unpack_from('<10Q',b)
        arg,role,late,ticks,arm=unpack_from('<IBBHI',b,112)
        assert role==i+3 and arm==base+len(out)+1
        assert (err,cs,sp,ss)==(0,51,0x113000,59) and not flags&0x3000
        assert 0x110000<=ip<0x111000 and code&~0x60==0x110005
        assert stack&~0x60==(1<<63)|0x112007
        if vec==32:assert not late and 0<ticks<=59659
        assert not any(b[124:])
        out.append([role,arm,arg,vec,ip-0x110000,val,late,ticks])
    assert [v[0] for v in out]==keys
    return out


def ask(g,s,h,p):
    r.key(g,'p','History: enter')
    g.type(format(h,'05b'))
    r.wait(g,'Choose one mode')
    rows=r.key(g,str(p),PROMPT)
    assert rows[13].endswith(f': 5 {h:02X} {p}')
    d=check(g,s,3)
    assert d[0x3d1:0x3d4]==bytes([5,h,p]) and not any(d[0x3d4:])
    return g.preview


def prepare(g,s,h,p):
    base=ask(g,s,h,p)
    r.key(g,'y',READY)
    g.preview+=2 if p else 0
    d=check(g,s,4)
    before=frames(d,[3,4] if p else [],base)
    if p:
        guess=before[0][5]
        assert before[0][2:4]==[h,32] and guess in (0,1)
        expected=detail(s,guess)
        assert before[1][2:4]==[expected[0],32]
        assert before[1][5]==int.from_bytes(expected,'little')
        assert d[0x3d4:0x3d8]==bytes([guess,guess,0,1])
        if p==9:expected=bytes([expected[0]^1])+expected[1:]
        assert d[0x3d8:0x3dc]==expected
    else:
        guess=None
        assert not any(d[0x3d4:])
    return before,guess,base


def request(g,s,j,before,guess,base):
    # The guest already published readiness; now, and only now, send A/B.
    rows=r.key(g,'ab'[j],DONE)
    hit=guess==j
    if not hit:g.preview+=1
    value=detail(s,j)
    path=1 if guess is None else 2 if hit else 3
    line='Detail (hex) job reports notices critical last: '+'AB'[j]+' '+value.hex(' ').upper()
    line+=' '+['','demand','hit','miss'][path]
    assert rows[22]==line,(rows[22],line)
    d=check(g,s,5,line)
    assert d[0x3d6:0x3dc]==bytes([j])+bytes(5)
    assert d[0x3dc:0x3e1]==value+bytes([path])
    keys=[v[0] for v in before]+([] if hit else [5])
    evidence=frames(d,keys,base)
    assert evidence[:len(before)]==before
    if not hit:
        assert evidence[-1][2:4]==[value[0],32] and evidence[-1][5]==int.from_bytes(value,'little')
    return evidence,line


def path(g,s,h,p,j):
    before,guess,base=prepare(g,s,h,p)
    evidence,line=request(g,s,j,before,guess,base)
    r.emit('path',h=h,policy=p,request=j,before=before,after=evidence,answer=line)


def rollback(g,s):
    r.key(g,'f4',BACK)
    assert not any(check(g,s,0)[0x3d0:])


def negative(g,s):
    ask(g,s,5,4)
    r.key(g,'esc',BACK)
    assert not any(check(g,s,0)[0x3d0:])
    ask(g,s,7,3)
    r.key(g,'b',BACK)
    assert not any(check(g,s,0)[0x3d0:])
    r.emit('cancel',count=2,arms=g.preview)
    for p in (5,6,7,8,9):
        if p==9:
            before,guess,base=prepare(g,s,10,p)
            assert guess==0
            r.key(g,'a',HELD)
        else:
            base=ask(g,s,10,p)
            r.key(g,'y',HELD)
            g.preview+=1+(p==8)
        d=check(g,s,6)
        assert not any(d[0x3d7:0x3e0])
        recorded=frames(d,[3,4] if p>=8 else [3],base)
        assert recorded[0][3]=={5:32,6:40,7:6,8:32,9:32}[p],recorded
        if p==5:assert recorded[0][5]==2
        if p>=8:
            assert recorded[1][5]==(int.from_bytes(detail(s,0),'little')^(p==8))
        for k in ('y','a','d','p','esc'):g.key(k)
        sleep(.04)
        assert d==check(g,s,6)
        r.emit('refusal',mode=p,frames=recorded,arms=g.preview)
        rollback(g,s)
    before,guess,base=prepare(g,s,11,4)
    for k in ('y','p','d','y'):g.key(k)
    sleep(.04)
    assert frames(check(g,s,4),[3,4],base)==before
    rollback(g,s)
    r.key(g,'d',READY)
    check(g,s,4)
    record,line=request(g,s,0,[],None,g.preview)
    for k in ('a','b','b','y'):g.key(k)
    sleep(.04)
    check(g,s,5,line)
    r.emit('rollback',withdrawn=before,demand=record,answer=line,arms=g.preview)
    return prepare(g,s,9,4)[0]


def controls(tag):
    name='compat'
    blank=r.files(tag,name,'',0)[0]
    bodies,s=r.files(tag,name,'')
    end=r.files(tag,name,'',progress=4)[0]
    with r.machine(tag,blank) as g:
        with r.visit(g,'produce',0,r.READY):
            row,events,_=r.CASES[name]
            r.key(g,'d','Enter header')
            g.type(row+'0'+encode(events.split()))
            for k in range(1,9):r.grant(g,name,'',k)
            for k in ('p','d','y','a'):g.key(k)
            sleep(.04)
            assert not any(r.check(g,s)[0x3d0:0x400])
        assert g.deck.bodies==bodies
        with r.visit(g,'controls',0,r.COMPLETE,s):
            check(g,s,0)
            r.emit('pending',frames=negative(g,s))
        with r.visit(g,'restart',0,r.COMPLETE,s):
            for k in ('a','b','y'):g.key(k)
            sleep(.04)
            assert not any(check(g,s,0)[0x3d0:])
            r.key(g,'d',READY)
            check(g,s,4)
            evidence,line=request(g,s,1,[],None,0)
            r.emit('demand',frames=evidence,answer=line)
        with r.visit(g,'accept',1,r.old.OFFER,s):
            r.accept(g,name,'')
        assert g.deck.bodies==end
        with r.visit(g,'sealed',0,r.old.KNOWN,s,'stop'):
            for k in ('p','d','y','a'):g.key(k)
            sleep(.04)
            assert not any(r.check(g,s)[0x3d0:])


def run(labels,smoke):
    controls(labels[0])
    for i,name in enumerate(('stale','full','compat'),1):
        tag=labels[i]
        bodies,s=r.files(tag,name,'')
        with r.machine(tag,bodies) as g:
            with r.visit(g,name,0,r.COMPLETE,s,'stop' if i<3 else 'f8'):
                if i<3:
                    path(g,s,31,1,0)
                    path(g,s,0,2,1)
                    before=prepare(g,s,15,4)[0]
                    r.emit('stop',frames=before)
                else:
                    for h,p,j in product(range(2 if smoke else 32),range(5),range(2)):
                        path(g,s,h,p,j)
                    assert g.preview==(44 if smoke else 704)
            if i==3:
                with r.visit(g,'review',1,r.old.OFFER,s):r.accept(g,name,'')
                with r.visit(g,'duplicate',1,r.old.KNOWN,s,'stop'):r.saved(g,g.deck.bodies,r.NONE)


if __name__=='__main__':
    assert sys.argv[1:] in ([],['smoke'])
    tags=[secrets.token_hex(4).upper() for _ in range(4)]
    assert len(set(tags))==4
    smoke=bool(sys.argv[1:])
    r.emit('start',pin=r.PIN,tags=tags,smoke=smoke,fit=FIT.hex())
    run(tags,smoke)
    r.emit('passed',visits=r.N,paths=20 if smoke else 320)
