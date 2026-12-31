"""Offline stop trial. Only keyboard events, read-only QMP and private temporary media."""
from contextlib import contextmanager,redirect_stdout
from io import StringIO
from pathlib import Path
from struct import unpack,unpack_from
from tempfile import TemporaryDirectory
from time import monotonic,sleep,monotonic_ns as now
import sys
import entry105_test as e
from entry105_test import Shift,a,p,d,c,r,v,q,FULL,digest

assert __debug__
PINS={
 'stop':'f7ceeffffb6becd6bf25a8a9a13dbe233e56b9be2b11266b07f2058d63bf9f77',
 'start':'51a74fd5954b65c856cb543e5df2104e231b029267c18d3cc65913d330c96f02',
 'source':'6dd246a381ac259d49789e17a146b84edb62d021870539a26e82b3aa4f9e8b6e',
 'last':'cc238f4a8b5f46d0c794261c973fb5ebd62c05d247b05b9ff8f1b812e701c83b'}
MEDIA={k:Path('build/'+k+'106.img').read_bytes() for k in PINS}
assert all(digest(b)==PINS[k] and b[0x2400:]==MEDIA['stop'][0x2400:] for k,b in MEDIA.items())
assert MEDIA['stop'][0x2400:0x3400]==e.payload
F10='F10 stop.'
LATER=['f3','y','f5','y','f8','y']

def sample(g):
    # One supervisor snapshot: submissions, prompt, gate, completed
    # rows, launch count, byte/status, count at observation, cause,
    # phase, most recent disposition of that phase.
    raw=g.read(0x100200,0xc60)
    result=[unpack_from('<I',raw,n)[0] for n in (52,64,88,92,176,180,184,188,4)]
    stage=result[-1]
    return result+[raw[0xc01+16*stage] if stage<6 else -1]

@contextmanager
def boot(b,mode='stop',book=True):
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
            assert 'SEED 106' in rows[0] and 'F8 original. F3 compiler.' in rows[20]
            e.quiet(g)
            assert not any(p.observe(g)) and sample(g)==[0,16]+[0]*8
            g.display=rows[4:18]
            e.mark(g,'inspect',g.display)
            yield g
            data.update(after=b.snapshot(),writes=e.count(g),probes=g.probes)
        except Exception:
            print('incomplete',mode,data['keys'],sample(g),g.screen()[2:6],g.read(0x100e00,96).hex(),
                  [(z.get('device'),z['stats']['wr_operations']) for z in g.call('query-blockstats')],
                  file=sys.stderr)
            raise
    data['tx']=a.traffic(dev.trace)
    data['elapsed']=now()-start

def regs(g):
    return g.call('human-monitor-command',**{'command-line':'info registers'})

def verify_stop(g):
    limit=monotonic()+18
    while 'HLT=1' not in regs(g):
        assert monotonic()<limit,(g.screen(),sample(g))
        sleep(.01)
    rows=g.screen()
    assert rows[2].startswith('STOPPED')
    pt=unpack('<2048Q',g.read(0x1000,16384))
    assert not any(x&4 for x in pt) and all(pt[1536+i]==0 for i in (272,274,276))
    assert not any(g.read(0x115000,6*4096)) and not any(g.read(0x100240,32))
    assert not any(g.read(0x110000,4096)) and not any(g.read(0x112000,4096))
    assert not any(g.read(0x114000,4096))
    assert not any(e.count(g)) and g.lab.snapshot()==g.data['before']
    return [rows[5],sample(g),g.read(0x100e00,96).hex()]

def prepare(g,stage):
    if stage=='start':
        e.review(g,'f3')
    else:
        e.choose(g,'f3')
        if stage=='source':
            p.preview(g,g.doc)
        elif stage=='select':
            with redirect_stdout(StringIO()):
                p.match(g)
            g.key('f5')
            p.wait(g,10,'SELECT')
        else:
            p.build(g)

def during(g,stage,key,target,spin):
    g.key('y')
    phase={'start':0,'source':3,'test':5}[stage]
    launch={'start':1,'source':4,'test':37}[stage]
    end=monotonic()+16
    while True:
        b=sample(g)
        if b[1] in (1,4,9) or b[7] or b[9] in (4,5,6):
            break
        if spin:
            if b[4]==launch and b[8:]==[phase,2]:
                break
        elif stage=='test':
            if b[3]>=target:
                break
        elif b[4]>=launch:
            break
        assert monotonic()<end
    # Include independent ring checks for fault fixtures only.
    cpu=[]
    if spin:
        cpu.append('CPL=3' in regs(g))
        b=sample(g)
    g.key(key)
    after=sample(g)
    if spin:
        cpu.append('CPL=3' in regs(g))
    return [b,after,cpu]

def exercise(stage,op,target=0):
    mode={'start':'start','source':'source','test':'last'}[stage] if op in ('spin','expiry') else 'stop'
    with TemporaryDirectory() as tmp:
        b=Shift(tmp,24,16,6)
        window=None
        with boot(b,mode) as g:
            prepare(g,stage)
            armed=sample(g)
            if op in ('f10+y','y+f10'):
                g.key(op)
            elif op=='expiry':
                g.key('y')
            else:
                window=during(g,stage,{'busy':'a','buffered':'y'}.get(op,'f10'),target,op=='spin')
            result=verify_stop(g)
            for k in LATER:
                g.key(k)
            sleep(.04)
            repeated=verify_stop(g)
            assert repeated==result
            e.mark(g,'halt',[result[0]])
        assert not g.data['tx']
        with boot(b,book=False) as g:
            e.choose(g,'f8')
            e.halt(g,F10)
            assert sample(g)[0:8]==[0,0,0,0,0,0,0,1]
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
    for stage in ('start','source','test','select'):
        for op in ('f10+y','y+f10'):
            exercise(stage,op)
    for stage in ('start','source','test'):
        exercise(stage,'expiry')
        for i in range(2):
            exercise(stage,'spin')
    for stage in ('start','source'):
        for i in range(3):
            exercise(stage,'normal')
    for target in (2,8,16):
        exercise('test','normal',target)
    exercise('test','busy',8)
    exercise('test','buffered',8)
    shift(False)
    shift(True)
    rewind()

if __name__=='__main__':
    assert len(sys.argv)==1
    run()
