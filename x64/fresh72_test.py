"""A fully synthetic primary and independent progress log, on temporary files."""
import sys,subprocess
from pathlib import Path
from hashlib import sha256
from tempfile import TemporaryDirectory
from time import monotonic,sleep
from contextlib import contextmanager
import history71_test as h
from history71_test import EVENTS,Model,flip,p

assert __debug__
IMAGE=Path('build/fresh72.img').read_bytes()
IDS=('AXIOM72-BASE-0000001','AXIOM72-KEEP-0000001')
MAGIC=(b'AX72EVNT',b'AX72KEEP')
REFUSE='History pair refused. Check both drives.'
N=0


def disk(m,d,used=None):
    """Derive the exact wire format from the SQL oracle, not guest memory."""
    out=(IDS[d]+' DISPOSABLE QEMU ONLY 72').encode().ljust(512,b'\0')
    records=b''
    for pos in range(0,len(m.log),1024):
        raw=MAGIC[d]+m.log[pos+8:pos+511]+b'\x72'
        records+=raw+flip(raw)
    return (out+records[:None if used is None else 512*used]).ljust(1<<20,b'\0')


def count(n):
    return ((n+1)//2,n//2)


def pair(m,steps=None):
    return tuple(disk(m,j,None if steps is None else count(steps)[j]) for j in range(2))


def check(g,bodies,writes=(0,0)):
    stats={s['device']:s['stats'] for s in g.call('query-blockstats') if s.get('device')}
    assert stats['book']['wr_operations']==0 and g.book.read_bytes()==h.SOURCE
    for i,body in enumerate(bodies):
        key='vol'+str(i)
        if body is None:
            assert key not in stats
        else:
            z=stats[key]
            assert (z['wr_operations'],z['wr_bytes'])==(writes[i],512*writes[i]),z
            assert g.vol[i].read_bytes()==body,(i,writes)
    g.bodies,g.writes=bodies,writes


class Drives(p.t.Drive):
    body=h.SOURCE
    serial=p.e.SERIAL
    def attach(self,root,args):
        super().attach(root,args)
        self.vol=[]
        for i,body in enumerate(self.bodies):
            key='vol'+str(i)
            path=root/(key+'.raw')
            self.vol.append(path)
            if body is None:
                continue
            with path.open('xb') as f:
                f.write(body)
            assert path.is_file() and not path.is_symlink()
            args.extend(['-drive',f'file={path},if=none,id={key},format=raw,cache=writethrough',
                         '-device',f'ide-hd,drive={key},bus=ide.{i},unit={1-i},serial={self.ids[i]}'])


@contextmanager
def boot(bodies,*,ids=IDS,image=IMAGE,clock=False):
    global N
    d=Drives()
    d.bodies,d.ids,d.clock=bodies,ids,clock
    with p.desk.boot(image,scratch_disk=d) as g:
        g.vol,g.book,g.file,g.doc,g.stale=d.vol,d.p,d.p,p.RULE,False
        end=monotonic()+60
        while g.read(0x7c00,32)!=image[:32]:
            assert monotonic()<end
            sleep(.04)
        p.wait(g,1,'Select')
        p.inspect(g)
        assert not any(p.observe(g))
        assert int.from_bytes(g.read(0x4090,8),'little')&~0x60==0x12001
        check(g,bodies)
        yield g
        check(g,g.bodies,g.writes)
    N+=1


def choose(g,m,active=False):
    if active:
        p.match(g)
        g.key('f5')
        p.wait(g,10,'SELECT')
        g.key('y')
    else:
        g.key('f8')
    rows=h.verify(g,m,active)
    if m.log:
        assert 'Restored history. No new proposal.' in rows[4]
    check(g,g.bodies)
    return rows


def send(g,m,item,active=False):
    q=p.Oracle()
    for e in m.q.history:
        q.add(*e)
    p.push(g,q,*item[:3],selected=active)
    m.add(item)
    rows=h.verify(g,m,active)
    check(g,pair(m),tuple(x+2 for x in g.writes))
    return rows


def reject(bodies,capture=False,**options):
    with boot(bodies,**options) as g:
        g.key('f8')
        p.halt(g,REFUSE)
        if capture:
            sleep(.15)
            g.capture('fresh72-refused')


def stale():
    m=Model(EVENTS[:6])
    old=pair(m)
    with boot(old) as g:
        choose(g,m)
        rows=send(g,m,EVENTS[6])
        assert 'proposed' in rows[4] and m.state[5]==3
        current=tuple(f.read_bytes() for f in g.vol)
    reject((old[0],current[1]),True)
    reject((current[0],old[1]))
    with boot(current) as g:
        choose(g,m)
        rows=send(g,m,EVENTS[6][:3]+('replay',))
        assert 'No new proposal' in rows[4] and m.state[5]==3
        sleep(.15)
        g.capture('fresh72-replay')
    m=Model(EVENTS[:6])
    with boot(old) as g:
        choose(g,m)
        rows=send(g,m,EVENTS[6])
        assert 'proposed' in rows[4] and g.bodies==current
    print('stale primary/keeper refused; current retry replay; joint rollback repeated escalation')


def grid(start):
    for a in range(start,min(start+4,17)):
        left=disk(Model(EVENTS[:a]),0)
        for b in range(17):
            both=(left,disk(Model(EVENTS[:b]),1))
            if a==b:
                with boot(both) as g:
                    choose(g,Model(EVENTS[:a]))
            else:
                reject(both)
            print('grid',a,b,'match' if a==b else 'refuse')


def fault(flag):
    with TemporaryDirectory() as tmp:
        root=Path(tmp)
        flags=next(z.split('=',1)[1].split() for z in Path('Makefile').read_text().splitlines()
                   if z.startswith('RECEIPT_CFLAGS '))
        subprocess.run(['cc',*flags,'-fno-pie','-fno-asynchronous-unwind-tables',
                        '-fcf-protection=none','-mgeneral-regs-only','-mno-red-zone',
                        '-DEDIT67','-DCOMPILE68','-DPOLICY70','-DHISTORY71','-DFRESH72',
                        '-DTEST72_'+flag,'-c','x64/note66.c','-o',root/'test.o'],check=True)
        subprocess.run(['ld','-T','x64/history71.ld','-o',root/'test.elf',root/'test.o'],check=True)
        subprocess.run(['objcopy','-O','binary','-j','.text',root/'test.elf',root/'test.bin'],check=True)
        body=(root/'test.bin').read_bytes()
        assert len(body)<=12288 and body!=Path('build/fresh72.bin').read_bytes()
        return IMAGE[:0x4800]+body[:8192]+IMAGE[0x6800:0x6c00]+body[8192:].ljust(4096,b'\0')+IMAGE[0x7c00:]


def review(g,item,phase):
    g.key('f7')
    _,rows=p.wait(g,11,'PENDING')
    assert rows[6].split()==['Job',item[0].upper(),'Sequence:',str(item[1])]
    assert rows[8].startswith(p.SIGNALS[item[2]].upper())
    assert rows[10].split()[-1]==str(phase)
    check(g,g.bodies)


def interrupted(phase,kind='CUT'):
    image=fault(kind+'='+str(phase))
    for i in (range(16) if kind=='CUT' else (6,)):
        prev=Model(EVENTS[:i])
        want=Model(EVENTS[:i+1])
        item=EVENTS[i]
        with boot(pair(prev),image=image) as g:
            choose(g,prev)
            h.enter(g,item)
            p.halt(g,h.UNRESOLVED)
            assert p.observe(g)[2:10]==prev.state
            check(g,pair(want,i*4+phase),count(phase))
            body=tuple(v.read_bytes() for v in g.vol)
        with boot(body) as g:
            rows=choose(g,want if phase==4 else prev)
            if phase<4:
                assert 'Incomplete event' in rows[15]
                for k in ['a','4','v','y']:
                    g.key(k)
                    # The ignored key redraws state 6, so state 6 alone
                    # cannot distinguish the old screen from the new one.
                    # Require the exact pending event and no writes at
                    # state 11, then a complete redraw after cancellation.
                    review(g,item,phase)
                    g.key('esc')
                    h.verify(g,prev)
                review(g,item,phase)
                if i==6:
                    g.key('esc')
                    h.verify(g,prev)
                    review(g,item,phase)
                g.key('y')
                h.verify(g,want)
            else:
                assert 'No new proposal' in rows[4]
            check(g,pair(want),tuple(2-n for n in count(phase)))
        print(kind,phase,i+1,want.state)


def replay():
    baseline=pair(Model(EVENTS))
    m=Model()
    with boot(pair(m)) as g:
        choose(g,m,True)
        for item in EVENTS:
            send(g,m,item,True)
        assert g.bodies==baseline
    m=Model()
    actual=pair(m)
    for i,item in enumerate(EVENTS):
        with boot(actual) as g:
            checked=i in (0,6,15)
            choose(g,m,checked)
            if i==6:
                p.rollback(g)
                checked=False
            send(g,m,item,checked)
            actual=tuple(f.read_bytes() for f in g.vol)
            print('restart',i+1,m.state)
    assert actual==baseline
    print('matched disks',*(sha256(b).hexdigest() for b in actual))
    with boot(actual) as g:
        choose(g,m)
        for r in EVENTS[:8]:
            send(g,m,r[:3])
        assert m.state[5]==6 and m.state[4]==24
        for k in ['f7','a','9','v','y']:
            g.key(k)
            assert 'full' in h.verify(g,m)[15]
        actual=tuple(f.read_bytes() for f in g.vol)
    with boot(actual) as g:
        assert 'full' in choose(g,m)[15]


def swapped(g,d,body):
    with g.vol[d].open('r+b',buffering=0) as f:
        assert f.write(body)==len(body)
    changed=list(g.bodies)
    changed[d]=body
    g.bodies=tuple(changed)


def media():
    original=Model(EVENTS[:6])
    changed=Model([('a',0,0)]+EVENTS[1:6])
    assert original.state==changed.state and original.prefix!=changed.prefix
    good=pair(original)
    alt=pair(changed)
    for d in range(2):
        base=good[d]
        for bad in (None,base[:-512],base+bytes(512),h.EMPTY,h.replace(base,0,b'Y'),
                    h.replace(base,511,b'!'),h.replace(base,512,bytes(512)),
                    h.replace(base,1023,b'\0'),h.replace(base,1535,b'\0'),
                    base[:6144]+bytes(512)+base[6656:],alt[d],good[1-d]):
            drives=list(good)
            drives[d]=bad
            # A blank last keeper seal is a valid partial save, tested separately.
            if d==1 and bad is not None and bad[6144:6656]==bytes(512) and bad[:6144]==base[:6144]:
                continue
            reject(drives)
        for label in [h.ID,IDS[1-d]]:
            ids=list(IDS)
            ids[d]=label
            reject(good,ids=ids)
        print('drive',d,'mismatches stopped')
    # Modify the actual decision and seal on both, preserving their agreement.
    corrupt=[]
    for raw in good:
        pld=h.replace(raw[5632:6144],9+4*5+3,b'\x01')
        assert pld!=raw[5632:6144]
        corrupt.append(h.replace(raw,5632,pld+flip(pld)))
    reject(corrupt)
    print('shared wrong decision refused')


def live():
    old=Model(EVENTS[:6])
    current=Model(EVENTS[:7])
    alt=Model([('a',0,0)]+EVENTS[1:7])
    for stage in range(4):
        body=pair(current,24+stage)
        other=pair(alt,24+stage)
        for affected in ((0,),(1,),(0,1)):
            with boot(body) as g:
                choose(g,old)
                if stage:
                    review(g,EVENTS[6],stage)
                for d in affected:
                    assert body[d]!=other[d]
                    swapped(g,d,other[d])
                if stage:
                    g.key('y')
                else:
                    h.enter(g,EVENTS[6])
                p.halt(g,h.UNRESOLVED)
                assert p.observe(g)[2:10]==old.state
            print('replaced',stage,affected)
    # A newer check that reaches the end of the journal cannot be hidden by
    # rolling back only the first drive; admission checks every sector.
    full=pair(Model(EVENTS+[e[:3] for e in EVENTS[:8]]))
    reject((pair(old)[0],full[1]))


GROUPS={'media':media,'live':live,'stale':stale,'replay':replay,
        **{f'cut{i}':lambda i=i:interrupted(i) for i in range(1,5)},
        **{f'verify{i}':lambda i=i:interrupted(i,'VERIFY') for i in range(1,5)},
        **{f'grid{i}':lambda i=i:grid(i) for i in range(0,17,4)}}
if __name__=='__main__':
    for name in sys.argv[1:] or GROUPS:
        start=N
        GROUPS[name]()
        print('passed',name,N-start,sha256(IMAGE).hexdigest())
