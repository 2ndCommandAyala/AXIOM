"""Offline save trial. QMP supplies keys and reads observations, never edits a guest.
All attached media are disposable regular files. The driver never relays UART data.
"""
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
from time import monotonic, monotonic_ns as now, sleep
import sys
import stop106_test as t
from stop106_test import r
import save107_test as s
from save107_test import e,a,p,c,d,v,Shift,digest,sample,F10,WARNING,boot,writes

assert __debug__
CUTS="""05b28ed731ddcf1aa07cacbb21739a0485250e4c780729ce51ea9069922b2074
d3e34b6f8b14659c1aa7aeba53ca29824ed5505c11e4113c3bd29e128ea5c9fe
c4a6e3a809b5981bdca6f6a4a6cd42eac093e40024cb851a8cf8e253006ad617
22c593076780eabfb689f569d227517d0e11b2c2da48499998d062dfc65fbdca""".split()
for n,pin in enumerate(CUTS,1):
    mode=f'cut107_{n}'
    assert mode not in s.MEDIA
    body=Path('build/'+mode+'.img').read_bytes()
    assert digest(body)==pin
    assert all(body[i:j]==s.MEDIA['save'][i:j] for i,j in ((0,0x4800),(0x6800,0x6c00),(0x8c00,None)))
    s.MEDIA[mode]=body
    s.PINS[mode]=pin
UNRESOLVED='Save unresolved. Reboot and check history.'
BUSY='Busy keyboard.'

def select(g,active):
    m=e.choose(g,'f3' if active else 'f8')
    if active:
        with redirect_stdout(StringIO()):
            c.choose(g,m,True)
        e.mark(g,'checked',list(p.observe(g)[:10]))
    return m

def recover(b):
    # A different kernel without the rule disk first. Do not let it repair.
    with r.sender(b) as g:
        r.stop(g)
    from repair107 import repair
    repair(b)

def save(active,kind,pos,attempt=1):
    with TemporaryDirectory() as tmp:
        b=Shift(tmp,0)
        cut=kind=='cut'
        with boot(b,f'cut107_{pos}' if cut else 'save') as g:
            select(g,active)
            start=sample(g)
            c.enter(g,v.ADMITTED[0],active)
            window=None
            if cut:
                reason=UNRESOLVED
            else:
                limit=monotonic()+20
                while True:
                    before=writes(g)
                    if sum(before)>=pos:break
                    assert monotonic()<limit
                g.key(kind)
                window=[before,writes(g)]
                reason=F10 if kind=='f10' else BUSY
            d.halt(g,reason)
            end=writes(g)
            b.n=sum(end)
            assert pos<=b.n<=4
            if cut:assert pos==b.n
            for stage in ('halt','later'):
                if stage=='later':
                    for key in ('f8','y','f7','y'):g.key(key)
                    sleep(.05)
                d.halt(g,reason)
                # Whole-machine halt, not policy rollback: all six pages
                # including the three bootstrap products must be zero.
                pt=t.unpack('<2048Q',g.read(0x1000,16384))
                assert not any(x&4 for x in pt) and all(pt[1536+i]==0 for i in (272,274,276))
                assert not any(g.read(0x115000,6*4096))
                for addr in (0x110000,0x112000,0x114000):
                    assert not any(g.read(addr,4096))
                rows=g.screen()
                assert rows[2]==WARNING and writes(g)==end
                e.mark(g,stage,[rows[2],rows[5],sample(g)])
        recover(b)
        b.report('save',active=active,op=kind,pos=pos,attempt=attempt,
                 start=start,window=window,end=end)

def withdraw(n):
    with TemporaryDirectory() as tmp:
        b=Shift(tmp,n)
        with boot(b) as g:
            m=select(g,True)
            g.key('f7')
            _,rows=p.wait(g,11,'PENDING')
            e.mark(g,'pending',[rows[6],rows[8],rows[10]])
            p.rollback(g)
            c.verify(g,m)
            e.mark(g,'original',list(p.observe(g)[:10]))
            e.halt(g,F10,idle=False)
            assert g.screen()[2]==WARNING
        with r.sender(b) as g:
            r.stop(g)
        b.report('withdraw',n=n)

def refused(kind):
    # Prepare the fault before boot. Never edit media while attached.
    with TemporaryDirectory() as tmp:
        b=Shift(tmp,2)
        dev=e.Media()
        dev.lab,dev.recovery=b,False
        dev.skip=kind if kind in ('vol0','vol1','mail') else None
        b.wire=b.root/'refuse.sock'
        dev.trace=b.root/'refuse.txt'
        if kind=='gap':
            b.vol[0].write_bytes(v.pair(b.label,v.FULL,0)[0])
        elif kind in ('changed','conflict'):
            if kind=='conflict':
                # A valid, independently encoded observation for a different signal.
                b.vol[1].write_bytes(v.pair(b.label,v.Model([('b',0,1)]),2)[1])
            else:
                raw=b.vol[0].read_bytes()
                assert raw[800]!=3
                b.vol[0].write_bytes(raw[:800]+bytes([3])+raw[801:])
        def disks():return [digest(f.read_bytes()) for f in b.files]
        before=disks()
        start=now()
        with p.desk.boot(s.MEDIA['save'],scratch_disk=dev) as g:
            g.probes=0
            d.halt(g,e.REFUSE)
            ready=now()-start
            for k in ('f3','y','f8','y','f7','y'):g.key(k)
            sleep(.04)
            d.halt(g,e.REFUSE)
            e.quiet(g)
            stats={z['device']:z['stats'] for z in g.call('query-blockstats') if z.get('device')}
            assert 'seen' not in stats and 'book' in stats
            assert all((k in stats)==(k!=dev.skip) for k in ('vol0','vol1','mail'))
            assert all(not (z['wr_operations'] or z['wr_bytes'] or z.get('failed_wr_operations')) for z in stats.values())
            rows=g.screen()
            assert rows[2]==WARNING and 'SEED 107' in rows[0]
            detail=[rows[2],rows[5],sample(g)]
        assert before==disks()
        b.boots.append(dict(side='ordinary',image=s.PINS['save'],ready=ready,elapsed=now()-start,
             skip=dev.skip,before=before,after=disks(),keys=['f3','y','f8','y','f7','y'],
             writes={k:stats[k]['wr_operations'] for k in ('book','vol0','vol1','mail') if k in stats},
             tx=a.traffic(dev.trace)))
        b.events.append(detail)
        b.report('refusal',mode=kind)

def changed(key,at):
    with TemporaryDirectory() as tmp:
        b=Shift(tmp,24,14,4)
        with boot(b) as g,a.boot(b,'peer') as peer:
            if at=='confirm':e.review(g,key)
            a.review(peer,'ACCEPT')
            a.press(peer,a.ACCEPT,2,2)
            e.halt(g,v.CHANGED,'y' if at=='confirm' else key)
        with boot(b) as g:e.halt(g,F10)
        b.report('changed',key=key,at=at)

def task(stage,op,target=0):
    mode={'start':'start','source':'source','test':'last'}[stage] if op in ('spin','expiry') else 'save'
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
            with a.boot(b,'peer') as peer:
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
            with a.boot(b,'peer') as peer:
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
            with boot(b) as g,a.boot(b,'peer') as peer:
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
    for active in (False,True):
        for pos in (1,2,3):
            for attempt in (1,2):save(active,'f10',pos,attempt)
    save(False,'a',1)
    save(True,'y',1)
    for active in (False,True):
        for pos in (1,2,3,4):save(active,'cut',pos)
    s.chain()
    for n in (1,2,3):withdraw(n)
    for mode in ('vol0','vol1','mail','gap','changed','conflict'):refused(mode)
    for key in ('f8','f3'):
        for at in ('select','confirm'):changed(key,at)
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
