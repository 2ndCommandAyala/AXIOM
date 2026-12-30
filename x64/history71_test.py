"""Synthetic incident prefixes, QMP keyboard only; never attach real storage."""
import csv,sys,subprocess
from contextlib import contextmanager
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
from time import monotonic,sleep
import policy70_test as p

assert __debug__
IMAGE=Path('build/history71.img').read_bytes()
ID='AXIOM71-EVNT-0000001'
EMPTY=(ID+' DISPOSABLE QEMU ONLY 71').encode().ljust(1<<20,b'\0')
SOURCE=p.append(p.BASE,1,p.RULE)
EVENTS=[(r['job'].lower(),int(r['sequence']),p.SIGNALS.index(r['signal']),r['expected'])
        for r in csv.DictReader((p.ROOT/'events.csv').read_text().splitlines())]
N=0


def flip(data):
    return bytes(x^255 for x in data)


class Model:
    def __init__(self,events=()):
        self.q=p.Oracle()
        self.log=b''
        self.state=(0,3,0,3,0,0,7,32)
        self.prefix=b''
        for item in events:
            self.add(item)

    def add(self,item):
        job,seq,signal=item[:3]
        z=self.state=self.q.add(job,seq,signal)
        if len(item)==4:
            assert p.ACTIONS[z[6]]==item[3]
        self.prefix+=bytes([int(job=='b'),seq,signal,z[6]+8*z[1+2*(job=='b')]])
        record=(b'AX71EVNT'+bytes([z[4]])+bytes(v+1 for v in self.prefix)).ljust(511,b'\0')+b'\x71'
        self.log+=record+flip(record)

    def disk(self,pending=False):
        data=self.log[:-512] if pending else self.log
        return EMPTY[:512]+data+EMPTY[512+len(data):]


class Drives(p.t.Drive):
    clock=True
    body=SOURCE
    serial=p.e.SERIAL

    def attach(self,root,args):
        super().attach(root,args)
        if self.events is not None:
            self.log=root/'events.raw'
            with self.log.open('xb') as f:
                f.write(self.events)
            args.extend(['-drive',f'file={self.log},if=none,id=events,format=raw,cache=writethrough',
                         '-device','ide-hd,drive=events,bus=ide.0,unit=1,serial='+self.label])


def disk(g,expected,writes):
    g.expected,g.writes=expected,writes
    stats={s['device']:s['stats'] for s in g.call('query-blockstats') if s.get('device')}
    assert stats['book']['wr_operations']==0 and g.file.read_bytes()==g.source
    if expected is not None:
        z=stats['events']
        assert (z['wr_operations'],z['wr_bytes'])==(writes,512*writes),z
        assert g.log.read_bytes()==expected
    else:
        assert 'events' not in stats


@contextmanager
def boot(body=EMPTY,*,image=IMAGE,label=ID,clock=False):
    global N
    d=Drives()
    d.events,d.label,d.clock=body,label,clock
    with p.desk.boot(image,scratch_disk=d) as g:
        g.file,g.log,g.doc,g.source,g.stale=d.p,getattr(d,'log',None),p.RULE,SOURCE,False
        end=monotonic()+60
        while g.read(0x7c00,32)!=image[:32]:
            assert monotonic()<end
            sleep(.04)
        p.wait(g,1,'Select')
        p.inspect(g)
        assert not any(p.observe(g))
        assert int.from_bytes(g.read(0x4090,8),'little')&~0x60==0x12001
        disk(g,body,0)
        yield g
        disk(g,g.expected,g.writes)
    N+=1


def verify(g,m,active=False):
    _,rows=p.wait(g,6,'CHECKED' if active else 'ORIGINAL')
    assert p.observe(g)[:10]==((1,32) if active else (0,0))+m.state,(p.observe(g),m.state,rows)
    for j in range(2):
        high,level=m.state[j*2:j*2+2]
        assert rows[7+2*j].split()[-2:]==[str(high-1) if high else '-',p.LEVELS[level]]
    return rows


def choose(g,m,active=False):
    if active:
        p.match(g)
        g.key('f5')
        p.wait(g,10,'SELECT')
        g.key('y')
    else:
        g.key('f8')
    rows=verify(g,m,active)
    if m.log:
        assert 'Restored history. No new proposal.' in rows[4]
    disk(g,g.expected,0)
    return rows


def send(g,m,item,active=False):
    q=p.Oracle()
    for e in m.q.history:
        q.add(*e)
    p.push(g,q,*item[:3],selected=active)
    m.add(item)
    verify(g,m,active)
    disk(g,m.disk(),g.writes+2)


def replay():
    final=Model(EVENTS).disk()
    for mode in ['selected','rollback','original']:
        m=Model()
        with boot(clock=mode=='rollback') as g:
            active=mode!='original'
            choose(g,m,active)
            for i,item in enumerate(EVENTS):
                if i==7 and mode=='rollback':
                    g.key('b')
                    p.wait(g,7,'CHECKED')
                    g.key('9')
                    p.wait(g,8,'CHECKED')
                    p.rollback(g)
                    active=False
                send(g,m,item,active)
            assert g.expected==final
            p.stop(g)
        print(mode,m.state,sha256(final).hexdigest())
    m=Model()
    for i,item in enumerate(EVENTS):
        with boot(m.disk()) as g:
            choose(g,m,i%2==0)
            send(g,m,item,i%2==0)
        print('restart',i+1,m.state)
    with boot(m.disk()) as g:
        choose(g,m)
        assert g.expected==final
        print('final',sha256(g.expected).hexdigest())


def variant(flag):
    with TemporaryDirectory() as tmp:
        root=Path(tmp)
        flags=next(z.split('=',1)[1].split() for z in Path('Makefile').read_text().splitlines()
                   if z.startswith('RECEIPT_CFLAGS '))
        subprocess.run(['cc',*flags,'-fno-pie','-fno-asynchronous-unwind-tables',
                        '-fcf-protection=none','-mgeneral-regs-only','-mno-red-zone',
                        '-DEDIT67','-DCOMPILE68','-DPOLICY70','-DHISTORY71',
                        '-DTEST'+flag,'-c','x64/note66.c','-o',root/'test.o'],check=True)
        subprocess.run(['ld','-T','x64/history71.ld','-o',root/'test.elf',root/'test.o'],check=True)
        subprocess.run(['objcopy','-O','binary','-j','.text',root/'test.elf',root/'test.bin'],check=True)
        body=(root/'test.bin').read_bytes()
        assert len(body)<=12288 and body!=Path('build/history71.bin').read_bytes()
        return IMAGE[:0x4800]+body[:8192]+IMAGE[0x6800:0x6c00]+body[8192:].ljust(4096,b'\0')+IMAGE[0x7c00:]


def enter(g,item,active=False):
    prefix='CHECKED' if active else 'ORIGINAL'
    g.key(item[0])
    p.wait(g,7,prefix)
    g.key(str(item[1]))
    p.wait(g,8,prefix)
    g.key('vfcd'[item[2]])


def review(g,item):
    g.key('f7')
    _,rows=p.wait(g,11,'PENDING')
    assert rows[6].split()==['Job',item[0].upper(),'Sequence:',str(item[1])]
    assert rows[8].startswith(p.SIGNALS[item[2]].upper())
    disk(g,g.expected,0)


UNRESOLVED='Save unresolved. Reboot and check history.'


def cuts(phase,kind='CUT'):
    blob=variant('71_'+kind+'='+str(phase))
    m=Model(EVENTS[:6]) if kind=='VERIFY' else Model()
    for i in ([6] if kind=='VERIFY' else range(16)):
        item=EVENTS[i]
        want=Model(EVENTS[:i+1])
        with boot(m.disk(),image=blob) as g:
            choose(g,m)
            enter(g,item)
            p.halt(g,UNRESOLVED)
            assert p.observe(g)[2:10]==m.state
            disk(g,want.disk(phase==1),phase)
            saved=g.log.read_bytes()
        with boot(saved) as g:
            rows=choose(g,m if phase==1 else want)
            if phase==1:
                assert 'Incomplete event' in rows[15]
                if i==6:
                    sleep(.14)
                    g.capture('history71-pending')
                review(g,item)
                g.key('y')
                verify(g,want)
            else:
                if i==6:
                    sleep(.14)
                    g.capture('history71-restored')
                assert 'No new proposal' in rows[4]
            disk(g,want.disk(),2-phase)
            m=want
        print(kind,phase,i+1,m.state,sha256(m.disk()).hexdigest())


def replace(data,pos,block):
    return data[:pos]+block+data[pos+len(block):]


def overwrite(g,body):
    with g.log.open('r+b',buffering=0) as f:
        assert f.write(body)==len(body)
    g.expected=body


def controls():
    for phase in [1,2]:
        cuts(phase,'VERIFY')
    m=Model(EVENTS[:6])
    z=Model(EVENTS[:7])
    pending=z.disk(True)
    item=EVENTS[6]
    with boot(pending) as g:
        choose(g,m,True)
        for key in ('y','a','9','v'):
            g.key(key)
            verify(g,m,True)
        review(g,item)
        g.key('esc')
        verify(g,m,True)
        p.rollback(g)
        review(g,item)
        disk(g,pending,0)
    with boot(pending,image=variant('71_CUT=2')) as g:
        choose(g,m)
        verify(g,m)
        review(g,item)
        g.key('y')
        p.halt(g,UNRESOLVED)
        disk(g,z.disk(),1)
        stored=g.log.read_bytes()
    with boot(stored) as g:
        choose(g,z,True)
        send(g,z,item[:3]+('replay',),True)
        assert z.state[5]==3
    print('reconfirmed, interrupted recovery, retry replay')
    with boot(pending) as g:
        choose(g,m)
        review(g,item)
        overwrite(g,Model(EVENTS[:6]+[('a',5,0)]).disk(True))
        g.key('y')
        p.halt(g,UNRESOLVED)
    for new in (Model(EVENTS[:5]).disk(),Model(EVENTS[:7]).disk(),
                Model([('a',0,0)]+EVENTS[1:6]).disk()):
        with boot(m.disk()) as g:
            choose(g,m)
            overwrite(g,new)
            enter(g,item)
            p.halt(g,UNRESOLVED)
    print('four externally changed histories')
    with boot(Model(EVENTS[:1]).disk(),image=variant('_70_USE')) as g:
        first=Model(EVENTS[:1])
        choose(g,first,True)
        enter(g,EVENTS[1],True)
        rows=verify(g,first)
        assert 'Binding lost' in rows[4]
        disk(g,first.disk(),0)
        send(g,first,EVENTS[1])
    with boot(m.disk()) as g:
        choose(g,m)
        g.key('b')
        p.wait(g,7,'ORIGINAL')
        g.key('esc')
        verify(g,m)
        g.key('a')
        p.wait(g,7,'ORIGINAL')
        g.key('0')
        p.wait(g,8,'ORIGINAL')
        g.key('x')
        verify(g,m)
        g.key('a')
        p.wait(g,7,'ORIGINAL')
        disk(g,m.disk(),0)
    with boot(m.disk()) as g:
        choose(g,m)
        for k in ('9','v'):
            g.key(k)
            verify(g,m)
        send(g,m,item)
    print('table corruption, cancelled, invalid and partial input')
    full=Model(EVENTS+[v[:3] for v in EVENTS[:7]])
    with boot(full.disk()) as g:
        choose(g,full)
        send(g,full,EVENTS[7][:3])
        for k in ('a','9','v','f7','y'):
            g.key(k)
            assert 'full' in verify(g,full)[15]
    with boot(full.disk()) as g:
        assert 'full' in choose(g,full)[15]
    print('capacity',full.state)
    for i in range(2):
        old=Model(EVENTS[:6])
        with boot(old.disk()) as g:
            choose(g,old)
            send(g,old,item)
            assert old.state[6]==4 and old.state[5]==3
            print('negative control: repeated escalation from old disk',i)


def media():
    good=Model(EVENTS[:4]).disk()
    other=Model([('a',0,0)]+EVENTS[1:4]).disk()
    bad=[None,good[:512],good+bytes(512),SOURCE,replace(good,0,b'X'),replace(good,511,b'!'),
         replace(good,1536,bytes(1024)),replace(good,1024,bytes(512)),
         replace(good,1024,good[1024:1300]+bytes(236)),replace(good,512,good[512:521]+bytes(503)),
         replace(good,512,other[512:1536]),replace(good,512+47*512,b'!')]
    for offset,value in [(0,0),(8,1),(9,2),(13,3),(14,11),(15,5),(16,9),(16,20),(511,1)]:
        record=replace(good[1536:2048],offset,bytes([value]))
        assert record!=good[1536:2048]
        bad.append(replace(good[:2560]+EMPTY[2560:],1536,record+flip(record)))
    pending=Model(EVENTS[:2]).disk(True)
    # Before the nonzero encoding, the 15-byte prefix was identical to
    # a valid pending success for run 2. Check missing fields separately.
    for n in (1,15,17,511):
        bad.append(pending[:1536+n]+EMPTY[1536+n:])
    for n in range(13,17):
        bad.append(replace(pending,1536+n,b'\0'))
    bad.append(replace(Model(EVENTS[:2]).disk(),2559,b'\0'))
    for i,body in enumerate(bad+[good]):
        with boot(body,label=ID if i<len(bad) else ID[:-1]+'2') as g:
            g.key('f8')
            p.halt(g,'Incident history refused.')
        print('refused',i)


GROUPS={'replay':replay,'payload':lambda:cuts(1),'seal':lambda:cuts(2),
        'controls':controls,'media':media}
if __name__=='__main__':
    for name in sys.argv[1:] or GROUPS:
        start=N
        GROUPS[name]()
        print('passed',name,N-start,sha256(IMAGE).hexdigest())
