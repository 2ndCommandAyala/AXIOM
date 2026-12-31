"""Interrupt a new incident and successive repairs on one disposable disk set."""
from contextlib import contextmanager
from pathlib import Path
from tempfile import TemporaryDirectory
from time import monotonic, monotonic_ns as now, sleep
import sys
from stop106_test import e, a, p, c, d, v, Shift, digest, sample, F10, MEDIA as PRIOR

assert __debug__
PINS={
 'save':'ddf38b2ce11309e2a18e415425e5226b1c9e23ccaab117b6490f923d5c8a5739',
 'start':'d9a9dc0baa83e4c9e7d7d64e7e7a19c6ae7968ba36d8bf5e7252a1f6b55a18ba',
 'source':'4f5829fae4b9abbdd3fc1f24f1e64fb2c93adef4c7a775ea550cb8375bdc936d',
 'last':'0d5f4f418a1b75e56ccdf9dcce859e86213e7fae25a9ed454261334bdb132dc7'}
MEDIA={k:Path('build/'+k+'107.img').read_bytes() for k in PINS}
WARNING='STOPPED   /   A save may be complete. Reboot and inspect before retrying.'
binary=Path('build/save107.bin').read_bytes()
assert digest(binary)=='bc3a01c200c8857f44faea48d859337bcaa3c732fe7a2bd3c384994e390588bd'
assert len(binary)<=16384
for name,body in MEDIA.items():
    old=PRIOR['stop' if name=='save' else name]
    assert digest(body)==PINS[name]
    assert body==(old[:0x4800]+binary[:8192]+old[0x6800:0x6c00]+
                  binary[8192:].ljust(8192,b'\0')+old[0x8c00:])

@contextmanager
def boot(b,mode='save',book=True):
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
            assert 'SEED 107' in rows[0] and 'F8 original. F3 compiler.' in rows[20]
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

def writes(g):
    z={i['device']:i['stats'] for i in g.call('query-blockstats') if i.get('device')}
    assert all(j['wr_bytes']==512*j['wr_operations'] and not j.get('failed_wr_operations')
               for j in z.values())
    assert not any(j['wr_bytes'] for k,j in z.items() if k not in ('vol0','vol1'))
    return [z[k]['wr_operations'] for k in ('vol0','vol1')]

def approve(g):
    g.key('f7')
    _,r=p.wait(g,11,'PENDING')
    assert r[6].split()==['Job','B','Cycle/run:','0/0'] and r[8]=='CRITICAL'
    assert r[10].split()==f'Verified writes out of 4: {g.lab.n}'.split()
    e.mark(g,'pending',[r[6],r[8],r[10]])
    g.key('y')

def parked(g,op):
    d.halt(g,F10)
    rows=g.screen()
    assert rows[2]==WARNING and rows[5]==F10
    e.mark(g,op,[rows[2],rows[5]])

def interrupt(g,count):
    limit=monotonic()+20
    while True:
        left=writes(g)
        if sum(left)>=count:break
        assert monotonic()<limit
    g.key('f10')
    right=writes(g)
    d.halt(g,F10)
    end=writes(g)
    reason=sample(g)
    g.lab.n+=sum(end)
    parked(g,'halt')
    for key in ('f8','y','f7','y'):g.key(key)
    sleep(.05)
    parked(g,'later')
    e.quiet(g)
    assert sample(g)==reason and writes(g)==end
    return [left,right,end,reason]

def chain():
    assert v.ADMITTED[0]==('b',0,2)
    with TemporaryDirectory() as tmp:
        b=Shift(tmp,0)
        windows=[]
        for i in range(5):
            assert b.n==i
            with boot(b) as g:
                m=e.choose(g,'f8')
                if i==4:
                    g.key('f7')
                    sleep(.10)
                    rows=c.verify(g,m)
                    e.mark(g,'no-pending',[rows[2],rows[12],rows[15]])
                    g.key('f10')
                    parked(g,'halt')
                    e.quiet(g)
                    assert writes(g)==[0,0]
                else:
                    if i:approve(g)
                    else:c.enter(g,v.ADMITTED[0])
                    windows.append(interrupt(g,1))
            assert not g.data['tx']
            if i<4 and b.n!=i+1:break
        b.report('chain',windows=windows)
        assert len(b.boots)==5 and b.n==4, 'missed prefix; keep this run'

if __name__=='__main__':
    assert len(sys.argv)==1
    chain()
