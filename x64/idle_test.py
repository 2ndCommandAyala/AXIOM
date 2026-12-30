"""Paired CPU trial. Measure only local pending-review wait; never real drives."""
import os
from pathlib import Path
from statistics import median
from struct import unpack
import sys
from time import monotonic,sleep
from hashlib import sha256
import due_test as d

assert __debug__
POLL=d.DUE
IDLE=Path('build/idle.img').read_bytes()
assert sha256(POLL).hexdigest()=='e2f29fb723ce687a3be1e782a5034af1d2dbda2fa5cd50a9122664518791bd8f'
HZ=os.sysconf('SC_CLK_TCK')


def counters(g):
    return unpack('<4I',g.read(0x11a900,16))


def halted(g):
    limit=monotonic()+2
    while monotonic()<limit:
        reg=g.call('human-monitor-command',**{'command-line':'info registers'})
        if 'HLT=1' in reg and 'CPL=0' in reg and counters(g)[0]==1:
            return
        sleep(.01)
    raise AssertionError((reg[:530],g.screen()[6:22]))


def sample(g,interrupt):
    if interrupt:
        halted(g)
    _,p,k,h=counters(g)
    path=Path('/proc',str(g.proc.pid),'stat')
    def ticks():
        # Field 3 (state) follows the parenthesized command name.
        fields=path.read_text().rsplit(')',1)[1].split()
        return sum(map(int,fields[11:13]))
    start=monotonic()
    before=ticks()
    sleep(2)
    used=ticks()-before
    elapsed=monotonic()-start
    _,p2,k2,h2=counters(g)
    if interrupt:
        assert p2>p and h2>h and k2==k
        halted(g)
    else:
        assert p2==k2==h2==0
    print('ticks',used,'seconds',round(elapsed,6),'timer wakes',p2-p)
    return used/HZ/elapsed


def trial(blob):
    interrupt=blob==IDLE
    files=d.media(2,1)
    with d.boot(files,blob,wall=True) as g:
        d.pending(g,files)
        d.wait(g,21,'D save')
        start=counters(g)
        review=sample(g,interrupt)
        d.idle(g,files)
        due=d.deadline(g)
        current=d.scheduled(due=due)
        d.idle(g,current)
        g.key('a')
        d.wait(g,18,'ARMED')
        armed=sample(g,interrupt)
        initial=counters(g)
        g.key('p')
        d.wait(g,18,'PAUSED')
        d.idle(g,current)
        assert d.timer(g)[3]<due
        if interrupt:
            halted(g)
            wake,p,k,h=counters(g)
            assert p>start[1] and k>initial[2] and k>start[2]
            print('halted with IRQ0/IRQ1 entries',p,k,h)
        g.key('f10')
        d.stop(g,current)
        return review,armed


def measure():
    pairs=[]
    print('CLK_TCK',HZ)
    for i in range(3):
        row={}
        for label in (['idle','poll'] if i==1 else ['poll','idle']):
            row[label]=trial(IDLE if label=='idle' else POLL)
            print('pair',i+1,label,*row[label])
        pairs.append(row)
    for j,label in enumerate(('review','armed')):
        assert min(pair['poll'][j] for pair in pairs)>=.5
        ratio=median(pair['idle'][j]/pair['poll'][j] for pair in pairs)
        print('median paired ratio',label,ratio)
        assert ratio<.20


def guards():
    files=d.scheduled()
    for fault in ('TEST_BAD_IP55','TEST_BAD_CS55','TEST_BAD_IRQ55'):
        with d.boot(files,d.fixed(d.TARGET,fault)) as g:
            d.t.ordinary(g,files,2)
            g.key('o')
            d.stop(g,files,'Invalid idle interrupt')
            assert counters(g)[1:3]==(0,0)
            print('refused',fault)
    for flag,vector in [('TEST_USER55',13),('TEST_FLOW_SPIN=6',40)]:
        with d.boot(files,d.fixed(d.TARGET,flag)) as g:
            d.pending(g,files)
            d.wait(g,18,'PAUSED')
            halted(g)
            g.key('a')
            result=d.l.c.stop(g)
            assert result[6].startswith('STOPPED'),result[6:9]
            frame=unpack('<7Q',g.read(d.l.f.BASE+256,56))
            assert frame[0]==vector and frame[3]&3==3,frame
            assert d.timer(g)[4:]==(1,d.TARGET)
            assert not any(g.read(d.l.f.BASE+3,5)) and counters(g)[0]==0
            d.equal(g,files)
            print('worker rejected',flag,'vector',frame[0])


def live():
    files=d.media(2,1)
    with d.boot(files,wall=True) as g:
        d.pending(g,files)
        halted(g)
        due=d.deadline(g)
        g.key('a')
        d.wait(g,18,'ARMED')
        halted(g)
        d.checked(g,2,due,due)
        finished=g.readback()
        print('live dispatch',d.timer(g),counters(g))
    with d.boot(finished,wall=True) as g:
        d.t.ordinary(g,finished,2)
        g.type('oav')
        d.wait(g,6,'RECORDED')
        d.idle(g,finished)
        print('cold replay unchanged')


if __name__=='__main__':
    assert __debug__
    groups={'cpu':measure,'live':live,'guards':guards,'boundary':d.boundary,
            'restart':d.restart,'controls':d.controls,'integrated':d.integrated}
    d.FLAGS.append('-DIDLE_LAB=1')
    d.DUE=IDLE
    for name in sys.argv[1:] or groups:
        old=d.N
        groups[name]()
        assert Path('build/idle.img').read_bytes()==IDLE
        print(name,d.N-old,'boots passed')
    print('total',d.N,sha256(IDLE).hexdigest())
