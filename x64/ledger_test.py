"""Native ledger trial. Temporary simulator files only. No delivery path."""
from contextlib import contextmanager
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
from time import sleep
import subprocess
import sys
import flow_test as f
import twin_test as t
import clock_test as c
from select_test import trace

IMAGE=Path('build/ledger.img').read_bytes()
assert len(IMAGE)==1474560 and not any(IMAGE[0x8c00:])
SERIAL=tuple(s.replace('46-','49-') for s in t.SERIAL)
MARK=tuple(s.replace(b'AXIOM46',b'AXIOM49') for s in t.MARK)
assert all(m in IMAGE for m in MARK) and not any(m in IMAGE for m in t.MARK)
EMPTY=tuple(m+bytes(64*512)+bytes([0xa5+i])*(1048576-65*512) for i,m in enumerate(MARK))
RAW='1130'+'1213'+'1111'+'3331'+'0002'+'1313'+'2233'+'3333'
ORDER=f.reference(RAW,t.CASES)
STORE=0x119000
boots=0


class Disks:
    def __init__(self,images,serial,wall):
        self.images,self.serial,self.wall=images,serial,wall

    def attach(self,root,args):
        self.paths=[]
        if not self.wall:
            args.extend(['-icount','shift=3,align=off,sleep=off'])
        for unit,(image,serial) in enumerate(zip(self.images,self.serial,strict=True)):
            assert unit in (0,1) and serial in SERIAL+t.SERIAL
            path=root/f'ledger-{unit}.raw'
            with path.open('xb') as file:
                file.write(image)
            self.paths.append(path)
            args.extend(['-drive',f'file={path},format=raw,if=none,id=j{unit},cache=writethrough',
                         '-device',f'ide-hd,drive=j{unit},bus=ide.0,unit={unit},serial={serial}'])


@contextmanager
def session(media=EMPTY,image=IMAGE,serial=SERIAL,wall=False):
    global boots
    d=Disks(media,serial,wall)
    with t.boot(image,scratch_disk=d) as g:
        g.medium,g.receipt=d.paths
        g.readback=lambda:tuple(p.read_bytes() for p in d.paths)
        yield g
    boots+=1


def variant(flag):
    flags='USER_TASK TIMER_TASK OBS_TASK LISP_LAB DESK_LAB SELECT_LAB KEEP_LAB INBOX_LAB TWIN_LAB CLOCK_LAB FLOW_LAB LEDGER_LAB'
    with TemporaryDirectory() as root:
        p=Path(root)/'fixture.img'
        subprocess.run(['nasm',*['-D'+k+'=1' for k in flags.split()],'-DTEST_'+flag,
                        '-f','bin','-Werror','-w-reloc-abs-word','-o',p,'x64/boot.asm'],check=True)
        return p.read_bytes()


def record(i):
    length=(1+i//2)*4
    done=((1+i)//2)*4
    payload=bytearray(512)
    payload[:8]=b'AX49OC01'
    payload[8]=i
    payload[16:88]=t.record(i|1)[:72]
    payload[96:96+length]=bytes(map(int,RAW[:length]))
    payload[128:128+done]=ORDER[1][:done].encode()
    return t.seal(bytes(payload))


def history(q,n):
    images=EMPTY
    for i in range(q):
        images=tuple(t.put(d,i,t.record(i)) for d in images)
    for i in range(n):
        images=tuple(t.put(d,i+16,record(i)) for d in images)
    return images


def cold(g,q,n,media=None,dirty=False):
    media=media or history(q,n)
    t.ordinary(g,media,q,dirty=dirty)
    assert g.read(STORE,2)==bytes([n,n])
    assert not any(g.read(f.BASE,4096)+g.read(c.BASE+96,32))
    for j,v in [(19,0x13001),(0x119,0x8000000000119003)]:
        assert int.from_bytes(g.read(0x4000+8*j,8),'little')&~0x60==v


def check(g,q,n):
    line,protected=t.CASES[(q-1)//2]
    answer=t.score(line,protected) if not q%2 else None
    media=history(q,n)
    t.state(g,media[0],q,line,answer,published=not q%2)
    assert g.readback()==media and g.read(STORE,2)==bytes([n,n])


def pending(g,q,media=None):
    rows=g.wait(lambda r:r[6].startswith(('SAVED','STOPPED')) and r[21].startswith('V runs'))
    assert rows[9]=='Observed:   '+f.grouped(RAW[:q*2])
    assert g.read(f.BASE,4)==bytes([5,q*2,q*2,0])
    assert g.readback()==(media or history(q,q-1))


def saved(g,q,ran=True):
    g.wait(lambda r:r[6].startswith('STOPPED') or g.read(f.BASE+3,1)==b'\1')
    r=g.screen()
    assert r[6].startswith('RECORDED'),(r[6:22],g.read(STORE,8))
    size=q*2
    events,vector=ORDER[0][:size*3],ORDER[1][:size]
    total=sum(k in '345' for k in vector)
    data,frames,timers=f.inspect(g)
    assert data[:8]==bytes([3,size,size,1,total,0,0,0])
    assert data[32:64]==bytes(map(int,RAW[:size])).ljust(32,b'\0')
    assert data[64:160]==events.ljust(96,b'\0')
    assert data[192:224]==vector.encode().ljust(32,b'\0')
    for phase in (6,7):
        if ran:
            trace(frames[phase-6],result=size)
            c.ok(timers[phase-6],phase)
        else:
            assert not any(frames[phase-6])
    assert r[9]=='Observed:   '+f.grouped(RAW[:size])
    assert r[11]=='Job order:  '+f.grouped(''.join(str(j+1) for j in events[::3]))
    assert r[13]=='Decisions:  '+f.grouped(''.join('-?HOER'[int(ch)] for ch in vector))
    assert r[15]=='Proposed notices: '+str(total)
    assert g.readback()==history(q,q) and g.read(STORE,3)==bytes([q,q,0])


def readonly(g,q):
    times=g.read(c.BASE+96,32)
    g.key('o')
    saved(g,q,False)
    g.type('ovsynpg')
    sleep(.045)
    saved(g,q,False)
    assert times==g.read(c.BASE+96,32)
    f.reset(g,history(q,q))


def first():
    with session(wall=True) as g:
        cold(g,0,0)
        t.submit(g,0)
        check(g,1,0)
        t.submit(g,1)
        check(g,2,0)
        g.type('o1133\b0s')
        pending(g,2)
        assert not any(g.read(c.BASE+96,32))
        media=g.readback()
    with session(media) as g:
        cold(g,2,1)
        g.key('o')
        pending(g,2)
        g.key('v')
        saved(g,2)
        media=g.readback()
    with session(media) as g:
        cold(g,2,2)
        readonly(g,2)
    print('live keyboard, observation restart, decision restart and read-only replay',flush=True)

def partial(q,n,step):
    media=history(q,n)
    return tuple(t.put(d,16+n,record(n)[:max(0,min(1024,512*(step-2*j)))])
                 for j,d in enumerate(media))


def command(g,q,n,media=None):
    g.key('o')
    if n%2:
        pending(g,q,media)
        g.key('v')
    else:
        g.wait(lambda r:r[6].startswith('OUTCOMES'))
        g.type(RAW[2*q-4:2*q]+'s')


def repair(g,media,n,interrupted=False):
    r=t.screen(g)
    assert r[6].startswith('RECOVERY ONLY') and 'outcome' in r[6],r[6:16]
    assert r[9]=='Missing receipt for local record '+str(n+1)
    assert g.readback()==media and not any(g.read(c.BASE+96,32))
    g.type('novgy')
    sleep(.05)
    assert t.screen(g)==r
    g.key('c+y')
    sleep(.05)
    assert t.screen(g)==r
    g.type('c\x1b')
    sleep(.05)
    assert t.screen(g)==r and g.readback()==media
    if n==5 and not interrupted:
        sleep(.08)
        g.capture('ledger-repair')
    g.key('c')
    g.wait(lambda r:r[15].startswith('Y confirms'))
    assert g.readback()==media
    g.key('y')
    r=c.stop(g)
    assert ('Write not acknowledged.' if interrupted else 'Receipt completed.') in r[9],r
    assert g.readback()[0]==media[0] and not any(g.read(c.BASE+96,32))
    return g.readback()


def cuts():
    q=6
    for step in range(1,5):
        variant_image=variant('SAVE49='+str(step))
        for n in (4,5):
            media=history(q,n)
            with session(media,variant_image) as g:
                cold(g,q,n)
                command(g,q,n)
                r=c.stop(g)
                assert 'Write not acknowledged.' in r[9] and not any(g.read(f.BASE,4096))
                media=g.readback()
                assert media==partial(q,n,step)
            if step==2 and n==5:
                with session(media,variant('SAVE49=1')) as g:
                    media=repair(g,media,n,True)
                assert media==partial(q,n,3)
            if step in (2,3):
                with session(media) as g:
                    media=repair(g,media,n)
                assert media==history(q,n+1)
            with session(media) as g:
                if step==1:
                    cold(g,q,n,media)
                    assert g.read(STORE+2,1)==b'\1'
                    command(g,q,n,media)
                    if n%2:
                        saved(g,q)
                    else:
                        pending(g,q)
                        g.key('v')
                        saved(g,q)
                else:
                    cold(g,q,n+1)
                    if n%2:
                        readonly(g,q)
                    else:
                        command(g,q,n+1)
                        saved(g,q)
                assert g.readback()==history(q,q)
            print('cut',step,'decision' if n%2 else 'observation','matched',flush=True)
    print('cuts verified',boots,flush=True)


def proposals(media):
    # Count only newly appended decisions, not cumulative screen rows,
    # prior prefixes repeated in a record or the second disk's replica.
    keys={}
    for i in range(8):
        slot=16+i*2+1
        offset=512+slot*1024
        data=media[0][offset:offset+1024]
        assert data==media[1][offset:offset+1024] and data==record(i*2+1)
        for pos,act in enumerate(data[128+i*4:132+i*4].decode()):
            job=f.ORDERS[data[28]][pos]
            key=(data[64:66].decode(),job+1)
            if act in '345':
                assert key not in keys
                keys[key]=act
    ref={(t.CASES[turn-1][0][:2],job+1):act for (turn,job),act in ORDER[2].items() if act in '345'}
    assert keys==ref
    return keys


def rounds():
    with session() as g:
        cold(g,0,0)
        for q in range(2,17,2):
            t.submit(g,q-2)
            check(g,q-1,q-2)
            t.submit(g,q-1)
            check(g,q,q-2)
            command(g,q,q-2)
            pending(g,q)
            g.key('v')
            saved(g,q)
            f.reset(g,history(q,q))
        uninterrupted=g.readback()
    assert uninterrupted==history(16,16)
    ref=proposals(uninterrupted)
    print('uninterrupted unique notices',len(ref),ORDER[1],flush=True)
    media=EMPTY
    for q in range(2,17,2):
        with session(media) as g:
            cold(g,q-2,q-2)
            if q>2:
                readonly(g,q-2)
            t.submit(g,q-2)
            check(g,q-1,q-2)
            t.submit(g,q-1)
            check(g,q,q-2)
            command(g,q,q-2)
            pending(g,q)
            media=g.readback()
        with session(media) as g:
            cold(g,q,q-1)
            command(g,q,q-1)
            saved(g,q)
            media=g.readback()
        print('round',q//2,'cold match',flush=True)
    with session(media) as g:
        cold(g,16,16)
        g.key('n')
        sleep(.05)
        cold(g,16,16)
        g.key('o')
        saved(g,16,False)
        assert not any(g.read(c.BASE+96,32))
        sleep(.1)
        g.capture('ledger-view')
        media=g.readback()
    assert media==uninterrupted and proposals(media)==ref
    print('full match',len(ref),'unique proposals',*[sha256(d).hexdigest() for d in media],flush=True)

def altered(n,at,byte):
    data=bytearray(record(n)[:512])
    assert data[at]!=byte
    data[at]=byte
    return t.seal(bytes(data))


def negative():
    media=history(6,6)
    cases=[]
    for what,slot,bad in [
        ('wrong decision on both',5,altered(5,128+8,ord('0'))),
        ('changed preceding observation',4,altered(4,96,2)),
        ('unknown digit',4,altered(4,104,4)),
        ('unbound order',5,altered(5,28,1)),
        ('padding',4,altered(4,511,29)),
        ('gap',3,bytes(1024)),
        ('torn seal',5,record(5)[:820]+bytes(204))]:
        cases.append((what,tuple(t.put(d,16+slot,bad) for d in media),SERIAL))
    cases.extend([
        ('wrong single receipt',(media[0],t.put(media[1],21,altered(5,128+8,ord('0')))),SERIAL),
        ('receipt ahead',(history(6,5)[0],media[1]),SERIAL),
        ('two receipts behind',(media[0],history(6,4)[1]),SERIAL),
        ('both outcome suffixes too short',history(6,3),SERIAL),
        ('outcome before order',history(5,5),SERIAL),
        ('future slot',tuple(t.put(d,31,record(15)) for d in media),SERIAL),
        ('two open repairs',(media[0],history(5,5)[1]),SERIAL),
        ('conflicting partial copy',(media[0],t.put(history(6,5)[1],21,record(4)[:512])),SERIAL),
        ('prior format',t.history(2),t.SERIAL),
        ('old marker new serials',t.history(2),SERIAL),
        ('new markers old serials',media,t.SERIAL),
        ('roles exchanged',media[::-1],SERIAL),
        ('wrong capacity',(media[0],media[1][:-512]),SERIAL)])
    for i,(what,pair,ids) in enumerate(cases):
        with session(pair,serial=ids) as g:
            r=c.stop(g)
            assert g.readback()==pair and not any(g.read(c.BASE+96,32))
            assert g.read(0x117a72,1)==bytes([9 if i<15 else 1]),(i,what,r)
            g.type('noyvcys')
            sleep(.03)
            assert r==g.screen() and g.readback()==pair
        print('refused',what,flush=True)
    # A previous binary with its own device serials must also reject new media.
    with t.session(EMPTY,f.IMAGE) as g:
        t.halted(g,1,0,'Missing or unqualified device.')
        assert g.readback()==EMPTY
    print('format and disagreement cases',len(cases)+1,flush=True)


def drift():
    for q,n in [(4,2),(2,1)]:
        media=history(q,n)
        changed=media
        for i in range(n):
            changed=tuple(t.put(d,16+i,altered(i,96,2)) for d in changed)
        with session(changed) as g:
            cold(g,q,n,changed) # internally consistent replacement on a fresh boot
        with session(media) as g:
            cold(g,q,n)
            g.type('o'+('1213' if n==2 else ''))
            g.wait(lambda r:r[6].startswith(('SAVED','OUTCOMES')))
            g.call('stop')
            for unit,path in enumerate((g.medium,g.receipt)):
                assert path.parent==g.root and path.name==f'ledger-{unit}.raw'
                with path.open('r+b') as buf:
                    buf.seek(33*512)
                    assert buf.write(changed[unit][33*512:33*512+n*1024])==n*1024
            assert g.readback()==changed
            g.call('cont')
            g.key('s' if n==2 else 'v')
            r=c.stop(g)
            assert 'changed outcome history' in r[9],r
            assert g.readback()==changed and not any(g.read(c.BASE+96,32))
    print('changed but consistent histories stopped at save and verify',flush=True)


def interlocks():
    with session(history(4,2)) as g:
        cold(g,4,2)
        g.type('npyg')
        sleep(.04)
        cold(g,4,2)
        for keys in ['o1s','o4444','o1111v','o11111','o1234','o1111\n']:
            g.type(keys)
            g.wait(lambda r:r[6].startswith('Invalid outcomes.'))
            f.reset(g,history(4,2))
        g.type('o\b\b1')
        g.wait(lambda r:r[9]=='Observed:   1130 1_')
        f.reset(g,history(4,2))
        command(g,4,2)
        pending(g,4)
        g.type('nsgy1230')
        pending(g,4)
        f.reset(g,history(4,3))
        g.type('npyg')
        sleep(.045)
        assert g.readback()==history(4,3) and not any(g.read(c.BASE+96,32))
        g.key('f10')
        c.stop(g)
        assert g.readback()==history(4,3)
    for q in (5,6):
        media=(history(q,4)[0],history(q-1,4)[1])
        with session(media) as g:
            t.gate(g,media,q)
            g.type('cy')
            r=c.stop(g)
            assert 'Receipt completed.' in r[9] and g.readback()==history(q,4)
    for flag in ('FLOW_SPIN=6','FLOW_PRIVATE=7','FLOW_BOTH=51','CLOCK_LATE=7'):
        media=history(6,5)
        with session(media,variant(flag)) as g:
            cold(g,6,5)
            command(g,6,5)
            r=c.stop(g)
            assert 'No proposals released.' in r[6] and g.readback()==media
            assert not any(g.read(f.BASE+3,5)+g.read(f.BASE+160,64))
            f.inspect(g)
    # Joint rollback: indistinguishable from a legitimate earlier checkpoint.
    with session(history(2,0)) as g:
        cold(g,2,0)
        command(g,2,0)
        pending(g,2)
        g.key('v')
        saved(g,2)
        assert g.readback()==history(2,2)
    print('interlocks, queue repair and worker stops passed; joint rollback accepted',flush=True)


if __name__=='__main__':
    assert __debug__
    if '--history' not in sys.argv:
        first()
        interlocks()
        negative()
        drift()
    if '--controls' not in sys.argv:
        cuts()
        rounds()
    assert IMAGE==Path('build/ledger.img').read_bytes()
    print('ledger boots',boots+t.boots,'sha256',sha256(IMAGE).hexdigest(),flush=True)
