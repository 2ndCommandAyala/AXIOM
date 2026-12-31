"""Offline guest-to-guest boundary trial. No host forwarding, reset or disk edits during a boot."""
from contextlib import contextmanager,redirect_stdout
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
from time import monotonic,monotonic_ns as now,sleep
import sys
import stop106_test as t
from stop106_test import r
import save107_test as s
from save107_test import e,a,p,c,d,v,Shift,sample,digest,F10,WARNING

assert __debug__
PINS={
    "send": "a49c86dfe65970342649f5641fe569cb0c676aebfcee188c37e01c77eb80bb82",
    "peer": "bc3841bedf6f6c75aaa41965ead8e4faaa76b62612f12129b23cf2181c202d35",
    "start": "15133ddabc177d81dbe343ef13347e444352f5b799e0b15fc3236ca48e23ab71",
    "source": "97456422e4baebd365d8141ba61704ed75da9abd35e50f606a214dc70db9baea",
    "last": "3d22ec40b5a4bf19cc5d1ab3edb7b831e1cefff791a2b16f9f5d58eed47b1105",
    "cut1": "6a21f2ae6d7793af8fb4931ed5e85834c3700fa32e5240d0e2adebf53d98a05b",
    "cut2": "579781fddf0a475258834798af0611d90cea372e4449a4d5c8eb1be615840f61",
    "cut3": "f671d6cb5f9a9fe77db030f03ac2be276ba75ecbe8ef48f09eb3f4eef73737f5",
    "cut4": "4081538ce2839e45c4975d5513901e714fcb0c40f7d9498d2c18d80d4d4b9790",
    "cut5": "2da62571ca1b52222da63fe12d6835c711be6b98f7455b5d7fb20dbf607e0665",
    "cut6": "c9137e13ffd555a22c266ee1be64a5304571bc25f2e631af0a4a26ef94031c75",
    "cut7": "3896cf9a6e2ea9e16622adf7a52ee36431a5ca60c79a5f2baba9a17d7e20fab3",
    "cut8": "ca84ee1384ac67c38ef2e9a556a4215bef90c3dbe77de03b922f49c33ef179af"
}
MEDIA={}
for key,pin in PINS.items():
    cut=int(key[3:]) if key.startswith('cut') else 0
    name='cut108_'+str(cut) if cut else key+'108'
    image=Path('build/'+name+'.img').read_bytes()
    peer=key=='peer' or 3<=cut<=6
    base=a.IMAGES['peer'] if peer else s.MEDIA['save' if cut or key=='send' else key]
    assert digest(image)==pin and len(image)==len(base)
    assert all(base[i:j]==image[i:j] for i,j in ((0,0x4800),(0x6800,0x6c00),(0x8c00,None)))
    assert (b'SEED 108' in image and (not any(image[0x2400:0x4800]))==peer)
    if peer:assert b'Select a saved version' not in image
    MEDIA[key]=image
BUSY='Busy keyboard.'
LATER=['r','y','t','y']

@contextmanager
def boot(b,mode='send',book=True):
    dev=e.Media()
    dev.lab,dev.recovery,dev.skip=b,not book,None
    i=len(b.boots)
    b.wire=b.root/f'direct{i}.sock'
    dev.trace=b.root/f'tx{i}.txt'
    data=dict(side='ordinary',image=PINS[mode],before=b.snapshot(),keys=[],book=book,skip=None)
    b.boots.append(data)
    start=now()
    with p.desk.boot(MEDIA[mode],scratch_disk=dev) as g:
        g.side,g.lab,g.idx,g.recovery,g.first='shift',b,i,not book,b.n
        g.stale,g.written,g.probes,g.skip=False,0,0,None
        g.vol,g.book,g.file,g.doc=b.vol,b.book,b.book,p.RULE
        g.data=data
        send=g.key
        def key(k):
            data['keys'].append(k)
            send(k)
        g.key=key
        try:
            _,rows=p.wait(g,16,'INSPECT')
            data['ready']=now()-start
            assert 'SEED 108' in rows[0] and 'F8 original. F3 compiler.' in rows[20]
            e.quiet(g)
            assert not any(p.observe(g)) and sample(g)==[0,16]+[0]*8
            g.display=rows[4:18]
            e.mark(g,'inspect',g.display)
            yield g
            data.update(after=b.snapshot(),writes=e.count(g),probes=g.probes)
        except Exception:
            print('incomplete',mode,data['keys'],sample(g),g.screen()[2:6],
                  g.read(0x100e00,96).hex(),[(z.get('device'),z['stats']['wr_operations'])
                  for z in g.call('query-blockstats')],file=sys.stderr)
            raise
    data['tx']=a.traffic(dev.trace)
    data['elapsed']=now()-start

@contextmanager
def recipient(b,mode='peer',connected=True):
    with a.boot(b,'peer',blob=MEDIA[mode],connected=connected) as g:
        assert 'SEED 108' in g.screen()[0] and sample(g)[4:8]==[0]*4
        yield g

def stats(g):
    z={item['device']:item['stats'] for item in g.call('query-blockstats') if item.get('device')}
    assert 'mail' in z and ('seen' in z)==(g.side=='peer')
    assert all(i['wr_bytes']==i['wr_operations']*512 and not i.get('failed_wr_operations') for i in z.values())
    assert not any(i['wr_operations'] for k,i in z.items() if k not in ('mail','seen'))
    return [z['mail']['wr_operations'],z.get('seen',{}).get('wr_operations',0)]

def observe(g,pos,kind):
    b=g.lab
    peer=g.side=='peer'
    start=now()
    g.key('y')
    if kind=='cut':
        window=None
        reason=v.CRASH
    else:
        deadline=monotonic()+20
        while True:
            left=stats(g)
            if sum(left)>=pos:break
            assert monotonic()<deadline
        g.key(kind)
        window=[left,stats(g)]
        reason=F10 if kind=='f10' else BUSY
    d.halt(g,reason)
    end=stats(g)
    b.used+=end[0]
    b.kept+=end[1]
    b.raw=a.volume(b.label,b.used)
    b.saved=a.volume(b.label,b.kept,True)
    g.written+=end[0]
    if peer:g.local+=end[1]
    target=b.snapshot()
    seen=[]
    for later in (False,True):
        if later:
            for k in LATER:g.key(k)
            sleep(.06)
        d.halt(g,reason)
        rows=g.screen()
        assert rows[2]==WARNING and stats(g)==end and b.snapshot()==target
        seen.append([rows[2],rows[5],sample(g)[4:8]])
    assert seen[0]==seen[1]
    if peer:a.stamp(g,'halt',start,g.screen())
    else:e.mark(g,'halt',[reason])
    return dict(window=window,writes=end,readings=seen,terminal=target)

def inspect_both(b):
    key=b.snapshot()
    with r.sender(b) as g:
        r.stop(g)
    with recipient(b,connected=False) as peer:
        at=now()
        a.stamp(peer,'refresh',at,v.menu(peer,b))
        a.press(peer,F10,key='f10',halt=True)
    assert b.snapshot()==key

def resume(b):
    if b.used==17:
        # The previous approval and wire exchange must not finish a lone receipt.
        with boot(b) as g:
            e.choose(g,'f8')
            r.outbox(g)
            r.preview(g,'RECEIPT')
            g.key('y')
            rows=v.menu(g,b,v.SERIAL)
            e.mark(g,'unanswered',[rows[7],rows[10],rows[13]])
            e.halt(g,F10)
    with boot(b) as g,recipient(b) as peer:
        e.choose(g,'f8')
        r.outbox(g)
        if b.used<14:r.offer(g,peer)
        if b.used<16:r.accept(g,peer)
        if b.used<18:r.receive(g,peer)
        assert (b.used,b.kept)==(18,6)
        e.halt(g,F10)

def boundary(which,pos,key,trial):
    with TemporaryDirectory() as tmp:
        u,k={'offer':(12,4),'accept':(14,4),'receipt':(16,6)}[which]
        b=Shift(tmp,24,u,k)
        if which=='accept':
            mode='cut'+str(pos+2) if key=='cut' else 'peer'
            with recipient(b,mode,False) as peer:
                a.review(peer,'ACCEPT')
                record=observe(peer,pos,key)
        else:
            mode='cut'+str(pos+(6 if which=='receipt' else 0)) if key=='cut' else 'send'
            with boot(b,mode) as g:
                e.choose(g,'f8')
                r.outbox(g)
                if which=='offer':
                    r.preview(g,'OFFER')
                    record=observe(g,pos,key)
                else:
                    with recipient(b) as peer:
                        r.preview(g,'RECEIPT')
                        a.review(peer,'REPLY ONLY')
                        a.press(peer,v.ACCEPTED)
                        record=observe(g,pos,key)
                        assert a.writes(peer)==[0,0]
        inspect_both(b)
        resume(b)
        b.report('boundary',role=which,pos=pos,key=key,trial=trial,record=record)

def repairs():
    with TemporaryDirectory() as tmp:
        b=Shift(tmp,24,14,4)
        records=[]
        for cut,name in enumerate(('ACCEPT','FINISH','PUBLISH','PUBLISH'),3):
            with recipient(b,'cut'+str(cut),False) as peer:
                a.review(peer,name)
                records.append(observe(peer,1,'cut'))
            inspect_both(b)
        resume(b)
        b.report('repairs',records=records)

def refusal():
    with TemporaryDirectory() as tmp:
        b=Shift(tmp,24,14,4)
        with a.boot(b,'peer',blob=MEDIA['peer'],connected=False,missing=True,invalid=True) as g:
            for k in ('r','y','r','y'):g.key(k)
            sleep(.05)
            d.halt(g,v.REFUSE)
            assert not any(a.writes(g)) and g.screen()[2]==WARNING
            a.stamp(g,'halt',now(),g.screen())
        b.report('refusal')

def incident(active,n):
    with TemporaryDirectory() as tmp:
        b=Shift(tmp,0)
        with boot(b) as g:
            m=e.choose(g,'f3' if active else 'f8')
            if active:
                with redirect_stdout(StringIO()):c.choose(g,m,True)
                e.mark(g,'checked',list(p.observe(g)[:10]))
            c.enter(g,v.ADMITTED[0],active)
            limit=monotonic()+20
            while True:
                left=s.writes(g)
                if sum(left)>=n:break
                assert monotonic()<limit
            g.key('f10')
            right=s.writes(g)
            d.halt(g,F10)
            end=s.writes(g)
            b.n=sum(end)
            receipt=sample(g)
            assert g.screen()[2]==WARNING
            e.mark(g,'halt',[F10])
        with r.sender(b) as g:r.stop(g)
        with boot(b) as g:
            e.choose(g,'f8')
            if b.n<4:
                r.pending(g,'esc')
                r.pending(g,'y')
            assert b.n==4
            e.halt(g,F10)
        b.report('incident',active=active,pos=n,window=[left,right,end],receipt=receipt)

def changed(key,at):
    with TemporaryDirectory() as tmp:
        b=Shift(tmp,24,14,4)
        with boot(b) as g,recipient(b) as peer:
            if at=='confirm':e.review(g,key)
            a.review(peer,'ACCEPT')
            a.press(peer,a.ACCEPT,2,2)
            e.halt(g,v.CHANGED,'y' if at=='confirm' else key)
        with boot(b) as g:e.halt(g,F10)
        b.report('changed',key=key,at=at)

def task(stage,op,target=0):
    mode={'start':'start','source':'source','test':'last'}[stage] if op in ('spin','expiry') else 'send'
    with TemporaryDirectory() as tmp:
        b=Shift(tmp,24,16,6)
        window=None
        with boot(b,mode) as g:
            t.prepare(g,stage)
            armed=sample(g)
            if '+' in op:g.key(op)
            elif op=='expiry':g.key('y')
            else:window=t.during(g,stage,{'busy':'a','buffered':'y'}.get(op,'f10'),target,op=='spin')
            result=t.verify_stop(g)
            for k in t.LATER:g.key(k)
            sleep(.04)
            repeated=t.verify_stop(g)
            assert repeated==result and g.screen()[2]==WARNING
            e.mark(g,'halt',[result[0]])
        assert not g.data['tx']
        with boot(b,book=False) as g:
            e.choose(g,'f8')
            e.halt(g,F10)
            assert sample(g)[:8]==[0,0,0,0,0,0,0,1]
            assert not any(g.read(0x115000,6*4096)) and not any(e.count(g))
        assert not g.data['tx']
        b.report('stop',stage=stage,op=op,target=target,armed=armed,window=window,
                 result=result,later=repeated)

def shift(checked):
    with TemporaryDirectory() as tmp:
        b=Shift(tmp,0)
        with boot(b) as g:
            m=e.choose(g,'f3' if checked else 'f8')
            if checked:
                with redirect_stdout(StringIO()):
                    c.choose(g,m,True)
                e.mark(g,'checked',list(p.observe(g)[:10]))
            selected=sample(g)
            inputs=v.intake(g,b,m,checked)
            b.n=24
            e.mark(g,'intake' if checked else 'baseline',list(p.observe(g)[:10]))
            r.outbox(g)
            with recipient(b) as peer:
                for j in (1,2,3):
                    r.offer(g,peer)
                    r.accept(g,peer)
                    r.receive(g,peer,drop=j==3)
                assert (b.used,b.kept)==(16,6)
                e.mark(g,'disconnect',[g.screen()[2]])
                if not checked:
                    e.quiet(g)
        with boot(b) as g:
            e.choose(g,'f8')
            r.outbox(g)
            with recipient(b) as peer:
                r.receive(g,peer)
                assert a.writes(peer)==[0,0] and (b.used,b.kept)==(18,6)
                e.mark(g,'recovered',list(a.writes(peer)))
                r.offer(g,peer)
                r.accept(g,peer)
                r.receive(g,peer)
                assert (b.used,b.kept)==(24,8)
                e.halt(g,F10)
        with r.sender(b) as g:
            r.stop(g)
        b.report('shift',checked=checked,inputs=inputs,selected=selected)

def rewind():
    with TemporaryDirectory() as tmp:
        b=Shift(tmp,24,14,4)
        mail,prior=b.raw,b.saved
        for j in range(3):
            if j:
                b.place(14,6 if j==1 else 4,mail,b.saved if j==1 else prior)
            with boot(b) as g,recipient(b) as peer:
                e.choose(g,'f8')
                r.outbox(g)
                r.accept(g,peer)
                r.receive(g,peer)
                assert a.writes(peer)==[2,0 if j==1 else 2]
                e.halt(g,F10)
            if not j:
                end=b.snapshot()
            else:
                assert end==b.snapshot()
        b.report('rewind')

def run():
    for role,n in [('offer',1),('accept',1),('accept',2),('accept',3),('receipt',1)]:
        for j in (1,2):boundary(role,n,'f10',j)
    for role,n,key in [('offer',1,'y'),('accept',1,'a'),('accept',3,'y'),('receipt',1,'a')]:
        boundary(role,n,key,1)
    for role,steps in [('offer',2),('accept',4),('receipt',2)]:
        for n in range(1,steps+1):boundary(role,n,'cut',1)
    repairs()
    refusal()
    for key in ('f8','f3'):
        for at in ('select','confirm'):changed(key,at)
    for active in (False,True):
        for pos in (1,2,3):incident(active,pos)
    for stage in ('start','source','test','select'):
        for op in ('f10+y','y+f10'):task(stage,op)
    for stage in ('start','source','test'):
        task(stage,'expiry')
        for _ in range(2):task(stage,'spin')
    for stage in ('start','source'):
        for _ in range(3):task(stage,'normal')
    for target in (2,8,16):task('test','normal',target)
    task('test','busy',8)
    task('test','buffered',8)
    shift(False)
    shift(True)
    rewind()

if __name__=='__main__':
    assert len(sys.argv)==1
    run()
