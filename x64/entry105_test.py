"""One ordinary boot path. QMP observes and supplies keyboard events only."""
from contextlib import contextmanager,redirect_stdout
from io import StringIO
from pathlib import Path
from struct import unpack
from tempfile import TemporaryDirectory
from time import monotonic_ns as now
import sys
import resume104_test as r
from resume104_test import Shift,Sender,a,p,q,c,d,v,FULL,digest

assert __debug__
IMAGES={i:Path('build/'+i+'105.img').read_bytes() for i in ('entry','spin','reject')}
assert [digest(b) for b in IMAGES.values()]==[
    '616d8c30dddde09e550dc58485582ea402e60bc4b47e1c69123eaa490dce690c',
    '2ef03ce9c0aa40a91c177490fe5a88a9d61cfa87e118d7a11067ca0f60bc2964',
    'b91f1fae0e11dd02047f318cd35325cb3068548d011a98266d80fade1a1b4a3a']
payload=a.IMAGES['shift'][0x2400:0x3400]
assert any(payload) and all(b[0x2400:0x3400]==payload for b in IMAGES.values())
assert all(b[0x2400:]==IMAGES['entry'][0x2400:] for b in IMAGES.values())
REFUSE='Incident or mailbox refused. Preserve all drives.'
START={'f8':'START ORIGINAL','f3':'START COMPILER'}

class Media(Sender):
    def attach(self,root,args):
        super().attach(root,args)
        if self.skip:
            i=next(i for i,x in enumerate(args) if ',id='+self.skip+',' in x)
            assert args[i-1]=='-drive' and args[i+1]=='-device' and 'drive='+self.skip in args[i+2]
            del args[i-1:i+3]

def quiet(g):
    pt=unpack('<2048Q',g.read(0x1000,16384))
    assert not any(x&4 for x in pt)
    assert all(not pt[1536+i] for i in (272,274,276))
    assert g.read(0xc000,len(payload))==payload
    assert not any(g.read(0x100100,128))
    assert not any(g.read(0x100df0,112))
    assert not any(g.read(0x115000,4096))   # all products and task exit frames
    assert not any(g.read(0x100234,4))
    assert not any(p.observe(g)[:2])
    g.probes+=1

def count(g):
    if not g.skip and not g.recovery:
        return r.counters(g)
    z={s['device']:s['stats'] for s in g.call('query-blockstats') if s.get('device')}
    assert 'seen' not in z
    for k in ('book','vol0','vol1','mail'):
        assert (k in z)==(k!=g.skip and (k!='book' or not g.recovery))
    assert all(t['wr_operations']==t['wr_bytes']==t.get('failed_wr_operations',0)==0 for t in z.values())
    return [0,0,0]

def mark(g,what,info):
    g.lab.events.append([g.idx,what,count(g),g.lab.snapshot(),info])

def inspect(g,stage='inspect'):
    _,rows=p.wait(g,16,'INSPECT')
    t=now()
    assert 'SEED 105' in rows[0] and 'F8 original. F3 compiler.' in rows[20]
    quiet(g)
    assert not any(p.observe(g))
    assert count(g)==[0,0,0]
    mark(g,stage,rows[4:18])
    return t,rows[4:18]

@contextmanager
def boot(b,image='entry',book=True,skip=None):
    dev=Media()
    dev.lab,dev.recovery,dev.skip=b,not book,skip
    i=len(b.boots)
    b.wire=b.root/f'direct{i}.sock'
    dev.trace=b.root/f'tx{i}.txt'
    blob=IMAGES[image]
    data=dict(side='ordinary',image=digest(blob),before=b.snapshot(),keys=[],book=book,skip=skip)
    b.boots.append(data)
    start=now()
    with p.desk.boot(blob,scratch_disk=dev) as g:
        g.side,g.lab,g.idx,g.recovery,g.first='shift',b,i,dev.recovery,b.n
        g.stale,g.written,g.probes,g.skip=False,0,0,skip
        g.vol,g.book,g.file,g.doc=b.vol,b.book,b.book,p.RULE
        g.data=data
        send=g.key
        def key(k):
            data['keys'].append(k)
            send(k)
        g.key=key
        try:
            if skip:
                d.halt(g,REFUSE)
                data['ready']=now()-start
                quiet(g)
                mark(g,'halt',[g.screen()[5]])
            else:
                t,g.display=inspect(g)
                data['ready']=t-start
            yield g
            data.update(after=b.snapshot(),writes=count(g),probes=g.probes)
        except Exception:
            print('incomplete boot',image,data['keys'],'clock',g.read(0x100e00,96).hex(),
                  'screen',g.screen()[2:6],file=sys.stderr)
            print('writes',[(z.get('device'),z['stats']['wr_operations']) for z in
                            g.call('query-blockstats')],file=sys.stderr)
            raise
    data['tx']=a.traffic(dev.trace)
    data['elapsed']=now()-start

def review(g,k):
    g.key(k)
    _,rows=p.wait(g,17,START[k])
    assert rows[4:18]==g.display and 'Esc withdraws. F10 stops.' in rows[20]
    assert ('Y starts compiler only.' if k=='f3' else 'Y selects original only.') in rows[20]
    quiet(g)
    assert count(g)==[0,0,0]
    mark(g,k,rows[4:18])

def choose(g,k):
    m=v.Model(v.ADMITTED[:g.lab.n//4])
    review(g,k)
    t=now()
    g.key('y')
    if k=='f3':
        _,rows=p.wait(g,1,'Select')
        p.inspect(g)
        g.data['choice']=now()-t
        assert not any(p.observe(g))
        assert 'Original requires a fresh boot.'==rows[10]
        mark(g,'compiler',[rows[2],rows[10]])
    else:
        c.verify(g,m)
        g.data['choice']=now()-t
        quiet(g)
        mark(g,'original',list(p.observe(g)[:10]))
    if not g.recovery:
        q.check(g,v.pair(g.lab.label,FULL,g.lab.n))
    return m

def halt(g,msg=a.STOP,k='f10',idle=True):
    if k:
        g.key(k)
    d.halt(g,msg)
    if idle:
        quiet(g)
    else:
        assert not any(x&4 for x in unpack('<2048Q',g.read(0x1000,16384)))
        assert not any(p.observe(g)[:2])
        assert not any(g.read(0x116000,4096*5))
    mark(g,'halt',[g.screen()[5]])

def fault(mode):
    with TemporaryDirectory() as tmp:
        b=Shift(tmp,24,16,6)
        with boot(b,mode) as g:
            if mode=='spin':
                review(g,'f3')
                halt(g,'Compiler timeout.','y',False)
                stage=0
            else:
                choose(g,'f3')
                p.build(g)
                halt(g,'Rule refused. No events processed.','y',False)
                stage=5
            clk=g.read(0x100e00,96)
            rec=clk[16*stage:16*stage+16]
            assert rec[:2]==bytes((stage,4)) and int.from_bytes(rec[2:4],'little')==59659 and rec[12]==40
            assert not any(clk[16*(stage+1):])
            mark(g,'expiry',[stage,clk.hex(),int.from_bytes(g.read(0x100234,4),'little')])
        with boot(b,book=False) as g:
            choose(g,'f8')
            halt(g)
        b.report(mode)

def cold(mode,n=24,u=16,k=6):
    with TemporaryDirectory() as tmp:
        b=Shift(tmp,n,u,k)
        with boot(b,book=mode not in ('absent','pending'),
                  skip=mode if mode in ('vol0','vol1','mail') else None) as g:
            if g.skip:
                pass
            elif mode=='cancel':
                for key in ('f3','f8'):
                    review(g,key)
                    g.key('esc')
                    assert inspect(g,'withdraw')[1]==g.display
                halt(g)
            elif mode=='stop':
                halt(g)
            elif mode.startswith('stop-'):
                review(g,mode[-2:])
                halt(g)
            elif mode=='pending':
                choose(g,'f8')
                g.key('f7')
                _,rows=p.wait(g,11,'PENDING')
                mark(g,'pending',[rows[6],rows[8],rows[10]])
                g.key('esc')
                c.verify(g,v.Model(v.ADMITTED[:n//4]))
                mark(g,'esc',list(p.observe(g)[:10]))
                halt(g)
            elif mode=='f8':
                choose(g,'f8')
                halt(g)
            else:
                m=choose(g,'f3')
                if mode=='absent':
                    halt(g,'Rule storage refused.','f3',False)
                elif mode=='shortcut':
                    halt(g,'Reboot for original.','f8',False)
                elif mode=='f3':
                    halt(g,idle=False)
                else:
                    with redirect_stdout(StringIO()):
                        p.match(g)
                    mark(g,'match',list(p.observe(g)[:2]))
                    if mode=='decline':
                        halt(g,'Selection declined.','f4',False)
                    else:
                        g.key('f5')
                        p.wait(g,10,'SELECT')
                        if mode=='withdraw':
                            halt(g,'Selection cancelled.','esc',False)
                        else:
                            assert mode=='rollback'
                            g.key('y')
                            c.verify(g,m,True)
                            mark(g,'checked',list(p.observe(g)[:10]))
                            p.rollback(g)
                            c.verify(g,m)
                            mark(g,'original',list(p.observe(g)[:10]))
                            halt(g,idle=False)
        b.report(mode)

def controls():
    for mode in ('spin','reject'):
        fault(mode)
    for name in 'absent shortcut decline withdraw rollback vol0 vol1 mail cancel stop stop-f8 stop-f3'.split():
        cold(name)
    for n in range(9,12):
        cold('pending',n,12,4)

def changed(key,at):
    with TemporaryDirectory() as tmp:
        b=Shift(tmp,24,14,4)
        with boot(b) as g,a.boot(b,'peer') as peer:
            if at=='confirm':
                review(g,key)
            a.review(peer,'ACCEPT')
            a.press(peer,a.ACCEPT,2,2)
            halt(g,v.CHANGED,'y' if at=='confirm' else key)
        with boot(b) as g:
            halt(g)
        b.report('changed',key=key,at=at)

def shift(checked):
    with TemporaryDirectory() as tmp:
        b=Shift(tmp,0)
        with boot(b) as g:
            m=choose(g,'f3' if checked else 'f8')
            if checked:
                with redirect_stdout(StringIO()):
                    c.choose(g,m,True)
                mark(g,'checked',list(p.observe(g)[:10]))
            inputs=v.intake(g,b,m,checked)
            b.n=24
            mark(g,'intake' if checked else 'baseline',list(p.observe(g)[:10]))
            r.outbox(g)
            with a.boot(b,'peer') as peer:
                for j in (1,2,3):
                    r.offer(g,peer)
                    r.accept(g,peer)
                    r.receive(g,peer,drop=j==3)
                assert (b.used,b.kept)==(16,6)
                mark(g,'disconnect',[g.screen()[2]])
                if not checked:
                    quiet(g)
        # Release the pending wire without authorizing a sender receipt.
        # Both roles now need a fresh review on a different direct link.
        with boot(b) as g:
            choose(g,'f8')
            r.outbox(g)
            with a.boot(b,'peer') as peer:
                r.receive(g,peer)
                assert a.writes(peer)==[0,0] and (b.used,b.kept)==(18,6)
                mark(g,'recovered',list(a.writes(peer)))
                r.offer(g,peer)
                r.accept(g,peer)
                r.receive(g,peer)
                assert (b.used,b.kept)==(24,8)
                halt(g)
        with r.sender(b) as g:
            r.stop(g)
        b.report('shift',checked=checked,inputs=inputs)

def rewind():
    with TemporaryDirectory() as tmp:
        b=Shift(tmp,24,14,4)
        mail,prior=b.raw,b.saved
        for j in range(3):
            if j:
                b.place(14,6 if j==1 else 4,mail,b.saved if j==1 else prior)
            with boot(b) as g,a.boot(b,'peer') as peer:
                choose(g,'f8')
                r.outbox(g)
                r.accept(g,peer)
                r.receive(g,peer)
                assert a.writes(peer)==[2,0 if j==1 else 2]
                halt(g)
            if not j:
                end=b.snapshot()
            else:
                assert end==b.snapshot()
        b.report('rewind')

if __name__=='__main__':
    assert len(sys.argv)==1
    controls()
    for key in ('f8','f3'):
        for at in ('review','confirm'):
            changed(key,at)
    for checked in (False,True):
        shift(checked)
    rewind()
    for i in range(5):
        for key in (('f8','f3') if i%2==0 else ('f3','f8')):
            cold(key)
