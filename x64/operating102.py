"""Keys and readbacks only. No disk replacement on a running guest."""
from device102 import (machine,select,change,blank,r,q,m,tag,PIN,now,quiet,
                       ZERO,RESTORE,Path,unpack_from,sha256,end)
from device96 import halt,PROMPT
from record99 import join,fixture
from record83 import both
from history98_test import comparison,TITLE
from contextlib import contextmanager
from time import sleep
assert __debug__
GOOD=Path('workflows/window/direct101.lisp').read_bytes()
SOURCES={'l':GOOD,'h':GOOD.replace(b'(+ 3 (g 0))',b'(+ 2 (g 0))',1),
         'f1':b'2\n','f2':b'(r x)\n','f3':b'(+ x\n','f5':GOOD}
EMPTY=bytes(1024)
BAD='Lisp result refused.'
STOP='Lisp time expired.'
ACTIVE='Lisp policy active.'
READY='Table ready.'
ASK='All 4096 checks'
PLANS={'gain101':'B00F A00V B01F','prefix101':'A00V B00F B01F','critical101':'A09C B00C'}
def digest(b):return sha256(b).hexdigest()

def closed(g,clear=False):
    r.safe(g)
    p=unpack_from('<QQ',g.read(0x40c0,16))
    assert [w&~96 for w in p]==[(1<<63)|addr|3 for addr in (0x18000,0x19000)]
    assert not any(g.read(0x18000,4096))
    if clear:assert not any(g.read(0x19000,0xf00))
    r.saved(g,g.result,g.delta)

LABELS=['','Compiled','Table complete','Cancelled','Menu requested','Operator stop',
        'Invalid result','Timer delivered','Timer pending','Invalid tick count',
        'Source selected','Gate refused','Gate passed','Activated','Withdrawn']
def receipt(g,reason,step=None):
    b=g.read(0x19f00,256)
    data=list(unpack_from('<8I',b))
    code,index,arms,ticks,peak,vec,last,late=data
    assert code==reason and not any(b[32:]),(reason,data)
    z=g.screen()[23:]
    head=LABELS[code]
    tail=''
    if reason==10:assert not any(b[4:])
    else:
        assert arms==g.arms and index==step and 0<=index<=132
        head+=' / last '+('build call '+str(index+1) if index<5 else 'rows %d-%d'%((index-5)*8+1,(index-4)*8))
        head+=' / total launches '+str(arms)
        tail=f'Timed ticks {ticks} / peak {peak} / last latch {last}'
        d=q.data(g)
        assert vec==r.u32(d,0x100) and late==d[0x210] and last==int.from_bytes(d[0x232:0x234],'little')
        assert 0<peak<=59659 and peak<=ticks<=(index+1)*peak
        if reason==7:assert vec==40 and ticks<=index*peak
        else:assert vec==32 and not late and 0<last<=peak
    assert z==[head,tail],(z,head,tail)
    r.emit('receipt',fields=data,screen=z)
    return data

def selected(key,n):
    if key in ('f1','f2'):
        return ('(? (= x %d) %s 1)\n'%(n,'2' if key=='f1' else '(r x)')).encode()
    return SOURCES[key]

def inspect(g,key,mode,step,active):
    closed(g)
    d=q.data(g)
    assert d[0x211]==mode and d[0x218]==active
    assert d[0x400:0x800]==(q.NEW if active else EMPTY)
    assert r.u32(d,0x228)==g.models and r.u32(d,0x234)==g.arms
    assert d[0x2a0:0x348]==g.expected and d[0x23d]==sum(g.delta)
    assert not any(d[0xc00:])
    raw=g.read(0x19000,4096)
    n,which,total,peak,pte=unpack_from('<IIIIQ',raw)
    assert (n,which)==(step,list(SOURCES).index(key))
    assert not any(raw[24:28]+raw[29:0x300]) and raw[28]==g.which
    sample=g.source if key in ('f1','f2') else b''
    assert raw[0xd00:0xf00]==sample.ljust(512,bytes(1))
    if step:
        assert step<=total<=step*peak and 0<peak<=59659
        assert pte&~96==(1<<63)|0x18005 and pte&32
    else:assert not any(raw[8:24])
    def output(start):
        size=unpack_from('<H',raw,start)[0]
        assert (0<size<=640 if step else size==0)
        assert not any(raw[start+2+size:start+768])
        return raw[start+2:start+2+size]
    compiler,program=output(768),output(1536)
    table=d[0x800:0xc00]
    assert table==raw[0x900:0xd00]
    if step!=133:assert table==EMPTY
    if mode>=9:
        rows=g.read(0xb8000+160*14,9*160)[::2]
        assert rows==b''.join(line.ljust(80,b' ') for line in g.source.splitlines()).ljust(9*80,b' ')
    return total,peak,compiler,program,table

def result(g,action,active=0):
    closed(g,True)
    d=q.verify(g,0,active,0)
    r.emit('result',action=action,status=g.screen()[3],arms=g.arms,models=g.models,
           checks=r.u32(d,0x238),error=r.u32(d,0x220),origin=d[0x21a],active=active,
           writes=g.delta,media=m.digest(g.result))

def build(g,key='l',active=0,slot=0):
    r.key(g,key,'Read source.')
    g.which,g.source=slot,selected(key,slot)
    if slot:
        g.key(str(slot+1))
        sleep(.08)
    inspect(g,key,9,0,active)
    receipt(g,10)
    before=now()
    r.key(g,'f6',BAD if key=='f3' else 'Compiled twice.')
    us=(now()-before)//1000
    g.arms+=4 if key=='f3' else 5
    g.models+=1
    if key=='f3':
        result(g,key,active)
        receipt(g,6,3)
        return
    ticks,peak,compiler,program,_=inspect(g,key,10,5,active)
    assert receipt(g,1,4)[3:5]==[ticks,peak]
    r.emit('build',slot=slot,source=key,code=program.hex(),compiler=compiler.hex(),ticks=ticks,peak=peak,
           sha=digest(g.source),us=us,arms=g.arms,active=active,checks=r.u32(q.data(g),0x238))
    return ticks,compiler,program

def evaluate(g,key='l',active=0,slot=0):
    ticks,c,p=build(g,key,active,slot)
    before=now()
    failure={'f1':(BAD,1),'f2':(BAD,1),'f5':(STOP,(3,65,128)[slot] if key=='f5' else 0)}
    message,count=failure.get(key,(READY,128))
    r.key(g,'e',message)
    us=(now()-before)//1000
    g.arms+=count
    if key in failure:
        receipt(g,7 if key=='f5' else 6,count+4)
        result(g,key,active)
        return
    total,peak,c1,p1,table=inspect(g,key,11,133,active)
    assert c==c1 and p==p1 and ticks+128<=total<=ticks+128*peak
    assert set(table)=={0,1} and sum(table)==(161 if key=='l' else 248)
    assert receipt(g,2,132)[3:5]==[total,peak]
    r.emit('table',source=key,values=table.hex(),ticks=total-ticks,peak=peak,
           us=us,arms=g.arms,active=active,checks=r.u32(q.data(g),0x238))

def activate(g,stale=False):
    evaluate(g)
    r.key(g,'r+y' if stale else 'r',ASK)
    if stale:sleep(.09)
    inspect(g,'l',1,133,0)
    d=q.verify(g,1,0,0)
    assert d[0x219]==8 and not d[0x21a] and g.screen()[6].startswith('Proposal: Lisp L')
    receipt(g,12,132)
    r.emit('checked',stale=stale,checks=r.u32(d,0x238),arms=g.arms,status=g.screen()[3])
    r.key(g,'y',ACTIVE)
    result(g,'activate',1)
    receipt(g,13,132)

def controls():
    t=tag()
    r.emit('controls',tag=t)
    with machine(t,fixture(t,k=0)[0]) as g:
        blank(g)
        d=q.data(g)
        g.key('g')
        sleep(.09)
        assert d==q.data(g)
        build(g)
        r.key(g,'esc','Cancelled.')
        result(g,'abandon-build')
        receipt(g,3,4)
        evaluate(g)
        r.key(g,'r',ASK)
        inspect(g,'l',1,133,0)
        r.key(g,'esc','Cancelled.')
        result(g,'abandon-check')
        receipt(g,3,132)
        activate(g,True)
        evaluate(g,'h',1)
        r.key(g,'r','Row 17 refused.')
        result(g,'unsafe',1)
        receipt(g,11,132)
        for key in ('f1','f2','f5'):
            for i in range(3 if key=='f5' else 8):evaluate(g,key,1,i)
        # F4 returns no new task vector. Check the *same* timer return
        # survives withdrawal, unlike an ordinary successful VM call.
        prior=g.read(0x19f00,256)
        z=g.screen()[23:]
        assert prior[0]==7 and prior[20]==40 and r.u32(prior,4)==132
        before=q.data(g)[0x100:0x180]
        r.key(g,'f4',RESTORE)
        result(g,'withdraw')
        updated=g.read(0x19f00,256)
        assert updated==bytes([14])+prior[1:] and q.data(g)[0x100:0x180]==before
        assert g.screen()[23:]==[z[0].replace('Timer delivered','Withdrawn'),z[1]]
        r.emit('withdrawn',fields=list(unpack_from('<8I',updated)),screen=g.screen()[23:])
        build(g,'f3')
        change(g,'blank')
        blank(g)
        end(g)
        r.emit('neutral',returns=g.returns,total=g.total)

def interrupt(key):
    t=tag()
    r.emit('interrupt',tag=t,key=key)
    with machine(t,fixture(t,k=0)[0]) as g:
        blank(g)
        build(g)
        g.key('e')
        r.wait(g,'Evaluating groups')
        limit=now()+5000000000
        while now()<limit:
            a=r.u32(q.data(g),0x234)
            if a>=64:break
        sent=now()
        g.key(key)
        b=r.u32(q.data(g),0x234)
        assert 64<=a<=b<133
        if key=='f9':
            r.wait(g,'Proposal erased. F9 again')
            g.arms=r.u32(q.data(g),0x234)
            us=(now()-sent)//1000
            result(g,'leave')
            receipt(g,4,g.arms-1)
            stopped=None
        else:
            r.wait(g,'STOPPED.')
            g.arms=r.u32(q.data(g),0x234)
            us=(now()-sent)//1000
            stopped=halt(g,g.bodies,ZERO,g.arms)
            assert not any(g.read(0x18000,8192))
            assert g.screen()[23].startswith('Operator stop / last rows %d-%d / total launches %d'%(
                (g.arms-6)*8+1,(g.arms-5)*8,g.arms))
            closed(g,True)
        assert b<=g.arms<=b+1
        r.emit('boundary',key=key,before=a,after=b,arms=g.arms,receipt=stopped,us=us,screen=g.screen()[23:])
        if key=='f9':
            change(g,'left')
            blank(g)
            end(g)

def version(body,prefix=b'AXA2'):
    images=[]
    for v in body:
        b=bytearray(v)
        for i in range(512,41*512,512):
            if not any(v[i:i+512]):continue
            assert v[i:i+4]==b'AX99' and v[i:i+512]==both(v[i:i+256])
            rec=prefix+v[i+4:i+256]
            if i>=21*512:
                assert rec[200:204]==b'A991'
                rec=rec[:200]+b'A102'+rec[204:]
            b[i:i+512]=both(rec)
        images.append(bytes(b))
    return tuple(images)

def witness(t,name,path,k,step=0):
    m.CASES[name]='1141',PLANS[name],'w' if path[0]!='O' else ''
    return fixture(t,name,k,step,path.translate(str.maketrans('Ll','Gg')))

@contextmanager
def mapping(first,path):
    def volumes(t,name,active,k,manual=0):
        assert active==(path[0]!='O') and not manual
        part,state=witness(t,name,path,k)
        return version(join(first,part)),state
    old=q.volumes,q.select
    q.volumes,q.select=volumes,select
    try:yield
    finally:q.volumes,q.select=old

def pair(name):
    t=tag()
    r.emit('pair',name=name,tag=t)
    n=len(PLANS[name].split())
    first=None
    with machine(t,fixture(t,k=0)[0]) as g:
        for lane in range(2):
            g.lane=lane
            resumed=bool(lane and name=='gain101')
            path='O'*n if not lane else ('LLl' if resumed else 'L'+'l'*(n-1))
            with mapping(first,path):
                q.start(g,t,name,bool(lane))
                begin=now()
                if lane:activate(g)
                elif name=='gain101':build(g,'f3')
                for k in range(1,n+1):
                    if resumed and k==2:
                        change(g,'prefix')
                        q.start(g,t,name,True,1)
                        r.key(g,'r','Revalidate the requested order')
                        q.verify(g,0,0,0)
                        activate(g)
                        r.key(g,'r',q.REVIEW)
                        q.log(g,'ask',7,1,0)
                        r.key(g,'y',r.CONFIRM)
                        q.log(g,'resume',5,1,0)
                    q.grant(g,k,0,lane)
                state=g.expected
                change(g,'work')
            select(g,1,r.old.OFFER,state)
            r.key(g,'r',m.ASK)
            quiet(g,state)
            r.key(g,'y',r.old.LOCAL)
            us=(now()-begin)//1000
            sealed,match=witness(t,name,path,n,5)
            assert match==state
            r.check(g,state)
            r.saved(g,version(join(first,sealed)),[0,0,2,2,1])
            r.emit('accepted',us=us,path=path)
            change(g,'accepted')
            if not lane:first=sealed
        select(g,1,TITLE,state)
        z=comparison(g,state)
        assert z[10]=='Source by grant: '+'O'*n and z[14]=='Source by grant: '+path
        r.emit('view',screen=z,media=m.digest(g.bodies),total=g.total)
        end(g)

def recovery():
    t=tag()
    r.emit('recovery',tag=t)
    name='gain101'
    sealed,state=witness(t,name,'Lll',3,5)
    full=version(sealed)
    for step in (2,3,4):
        active,s=witness(t,name,'Lll',3,step)
        assert s==state
        with machine(t,version(active)) as g:
            select(g,2,r.PART,state)
            r.key(g,'r',PROMPT)
            quiet(g,state)
            r.key(g,'esc',r.PART)
            quiet(g,state)
            r.key(g,'r',PROMPT)
            quiet(g,state)
            r.key(g,'y',r.DONE)
            r.check(g,state)
            r.saved(g,full,[0,0,2-step//2,2-(step-1)//2,0])
            change(g,'repair'+str(step))
            select(g,1,r.old.KNOWN,state)
            r.key(g,'r',r.old.KNOWN)
            g.key('y')
            quiet(g,state)
            end(g)
    base=fixture(t,k=0)[0]
    other=version(witness(t,name,'Www',3,5)[0])
    for case,media in [('old',version(sealed,b'AXA1')),('withdrawn',full[:2]+base[2:4]+full[4:]),
                       ('other',other[:2]+full[2:])]:
        with machine(t,media) as g:
            for role in range(3):
                select(g,role,r.REFUSE,r.ZERO)
                g.key('y')
                quiet(g,r.ZERO)
                if role==2:
                    r.emit('refused',case=case,media=m.digest(media),writes=g.delta,status=g.screen()[3])
                    end(g)
                else:change(g,case)

def run():
    r.emit('begin',pin=PIN)
    controls()
    for key in ('f9','f10')*3:interrupt(key)
    for name in PLANS:pair(name)
    recovery()
    r.emit('end')

if __name__=='__main__':run()
