"""Two independent local reviews. Only freshly created private QEMU files."""
from contextlib import contextmanager
from functools import lru_cache
from hashlib import sha256
from itertools import product
from pathlib import Path
from struct import pack,unpack_from
import subprocess
import sys
from tempfile import TemporaryDirectory
from time import sleep,monotonic

from desk_test import boot

assert __debug__
FLAGS=next(l.split(':=')[1].split() for l in Path('Makefile').read_text().splitlines()
           if l.startswith('LINK_FLAGS :='))+['-DIDLE_LAB=1','-DPAIR_LAB=1']
PAIR=Path('build/pair.img').read_bytes()
ROLE=('LEFT','RGHT')
SERIAL=tuple('AXIOM56-'+r+'-0000001' for r in ROLE)
BASE=0x11a000
OBS=('0123','3102')
N=0


@lru_cache(None)
def fixture(*flags):
    with TemporaryDirectory() as d:
        p=Path(d)/'fixture.img'
        subprocess.run(['nasm',*FLAGS,'-DTEST_PAIR56=1',*['-D'+v for v in flags],
                        '-f','bin','-Werror','-w-reloc-abs-word','-o',p,'x64/boot.asm'],check=True)
        return p.read_bytes()


def answer(obs):
    return ''.join('2' if d=='0' else '0' if d=='3' else '3' for d in obs).encode()


def disk(i,due=0,end=0,obs=None,wrong=None):
    assert end in (0,2,3)
    obs=obs or OBS[i]
    marker=('AXIOM56 '+ROLE[i]+' DISPOSABLE QEMU ONLY').encode().ljust(512,b'\0')
    media=bytearray(marker+bytes(2048)+bytes([0xa0+i])*(1048576-2560))
    if due:
        for k in ((1,end) if end else (1,)):
            body=pack('<8sBB2xI4s4s',b'AX56LANE',i,k,due,bytes(map(int,obs)),
                      (wrong or answer(obs)) if k==3 else b'').ljust(512,b'\0')
            offset=512 if k==1 else 1536
            media[offset:offset+1024]=body+bytes(b^255 for b in body)
    return bytes(media)


def both(due=1010,end=0):
    return tuple(disk(i,due,end) for i in range(2))


class Drives:
    def attach(self,root,args):
        self.paths=[]
        if not self.wall:
            args.extend(['-icount','shift=3,align=off,sleep=off'])
        args.extend(['-rtc','base=2028-02-29T23:59:55,clock=vm'])
        assert args[args.index('-serial')+1]=='none' and args[args.index('-nic')+1]=='none'
        for i,(data,serial) in enumerate(zip(self.images,self.serial,strict=True)):
            assert i in (0,1) and (serial in SERIAL or serial=='AXIOM54-COPY-0000001')
            p=root/f'lane{i}.raw'
            with p.open('xb') as f:
                f.write(data)
            self.paths.append(p)
            args.extend(['-drive',f'file={p},format=raw,if=none,id=j{i},cache=writethrough',
                         '-device',f'ide-hd,drive=j{i},bus=ide.0,unit={i},serial={serial}'])


@contextmanager
def run(files=None,*flags,wall=False,serial=SERIAL):
    global N
    d=Drives()
    d.images,d.wall,d.serial=files or both(),wall,serial
    assert not (flags and wall)
    with boot(PAIR if wall else fixture(*flags),scratch_disk=d) as g:
        g.paths=d.paths
        g.readback=lambda:tuple(p.read_bytes() for p in d.paths)
        limit=monotonic()+30
        while True:
            rows=g.screen()
            if rows[1].startswith('AXIOM') and g.read(BASE+136,1)==b'\1':
                break
            assert not rows[6].startswith('STOPPED') and monotonic()<limit,rows
            sleep(.02)
        yield g
    N+=1


def state(g):
    raw=g.read(BASE,144)
    return [unpack_from('<II4s4sBBBBIB',raw,i*64) for i in range(2)]


def check(g,expected):
    for actual,ref in zip(g.readback(),expected,strict=True):
        if actual!=ref:
            j=next(i for i in range(len(ref)) if ref[i]!=actual[i])
            raise AssertionError((j,actual[j:j+20],ref[j:j+20],state(g)))


def wait(g,a,b,timeout=8):
    limit=monotonic()+timeout
    while True:
        rows=g.screen()
        if a in rows[8] and b in rows[10] and g.read(BASE+136,1)==b'\1':
            return rows
        assert not rows[6].startswith('STOPPED') and monotonic()<limit,(rows,state(g))
        sleep(.015)


def tick(g,when,timeout=7):
    # Wait until this input actually reached the scheduler, then for a
    # fresh kernel sleep, not just the first glimpse of a matching label.
    limit=monotonic()+timeout
    while True:
        b=g.read(BASE,0x910)
        if unpack_from('<I',b,132)[0]==when and b[136]==1 and b[0x900]==1:
            return
        assert monotonic()<limit,(when,g.screen(),state(g),b[128:144])
        sleep(.015)


def clean(g):
    # User text, stack and input: unmapped AND erased.
    table=g.read(0x4000,4096)
    for addr in (0x110000,0x112000,0x114000):
        assert not unpack_from('<Q',table,(addr>>12)*8)[0]
        assert not any(g.read(addr,4096))
    assert not any(g.read(0x116000,640))
    assert g.read(0x118000,4096)==b'\5'+bytes(4095)


def start(g):
    wait(g,'PAUSED','PAUSED')
    g.type('waqa')  # right first: tie order cannot just follow keystrokes
    wait(g,'ARMED','ARMED')


def matrix(case,commands):
    seconds=1010
    due=[seconds-offset for offset in case]
    before=tuple(disk(i,due[i]) for i in range(2))
    available=[i for i in range(2) if commands[i]=='a' and 0<=case[i]<=3]
    available.sort(key=lambda i:(due[i],i))
    after=[]
    statuses=[]
    for i,cmd in enumerate(commands):
        if cmd=='c':
            expected='CANCELLED'
        elif cmd!='a':
            expected='PAUSED'
        elif case[i]<0:
            expected='ARMED'
        elif case[i]>3:
            expected='EXPIRED'
        else:
            expected='DONE'
        statuses.append(expected)
        after.append(disk(i,due[i],3 if expected=='DONE' else 2 if cmd=='c' else 0))
    with run(before) as g:
        wait(g,'PAUSED','PAUSED')
        for i in (1,0):
            cmd=commands[i]
            g.type('qw'[i]+cmd)
            if cmd:
                want={'a':'ARMED','ac':'CANCELLED','c':'CANCELLED','ap':'PAUSED'}[cmd]
                g.wait(lambda rows:want in rows[8+2*i])
        g.key('g')
        tick(g,seconds)
        wait(g,*statuses)
        for i,x in enumerate(state(g)):
            assert x[1]==due[i] and x[2]==bytes(map(int,OBS[i]))
            if i in available:
                assert x[3]==answer(OBS[i]) and x[5:]==(1,1+available.index(i),32,seconds,7),x
            else:
                assert not any(x[3]) and not any(x[5:]),x
        assert g.read(BASE+129,1)==bytes([len(available)])
        check(g,after)
        clean(g)
        print('matched',case,commands,'order',available)
    return len(available)


def timing():
    count=sum(matrix(case,('a','a')) for case in product((-1,0,1,2,3,4),repeat=2))
    assert count==48
    print(count,'expected starts, no extra')


def permissions():
    count=sum(matrix((0,0),cmds) for cmds in product(('', 'a','c','ap'),repeat=2))
    assert count==8
    print(count,'expected starts, no extra')


def stopped(g,why='STOPPED'):
    g.wait(lambda r:r[6].startswith('STOPPED'))
    g.wait(lambda r:'HLT=1' in g.call('human-monitor-command',**{'command-line':'info registers'}))
    assert why in g.screen()[6] and not any(g.read(BASE,4096))
    assert not any(g.read(0x118000,4096))
    assert not any(g.read(0x116000,640))


def faults():
    for i,phase,(flag,vec) in product(range(2),(6,7),
            (('TEST_SPIN56',40),('TEST_MEM56',14),('TEST_CRASH56',6))):
        due=[1010,1010]
        due[i]-=1
        initial=tuple(disk(j,due[j]) for j in range(2))
        final=list(both(1010,3))
        final[i]=initial[i]
        with run(initial,'TEST_LANE56='+str(i),'TEST_PHASE56='+str(phase),flag) as g:
            start(g)
            g.key('g')
            tick(g,1010)
            wait(g,*pair(i,'FAILED','DONE'))
            s=state(g)
            assert s[i][5:]==(1,1,vec,1010,phase),s
            assert s[1-i][5:]==(1,2,32,1010,7),s
            assert not any(s[i][3]) and s[1-i][3]==answer(OBS[1-i])
            check(g,final)
            clean(g)
            # Arming or typing again cannot retry a failed lane in this boot.
            g.type('qw'[i]+'at')
            tick(g,1011)
            assert s==state(g)
            check(g,final)
            print('isolated',i,phase,flag,vec)
    for i in range(2):
        with run(both(),'TEST_LANE56='+str(i),'TEST_SHARED56') as g:
            start(g)
            g.key('g')
            tick(g,1010)
            wait(g,*pair(i,'FAILED','DONE'))
            s=state(g)
            assert s[i][5:]==(1,i+1,32,1010,7)
            assert not any(s[i][3]) and s[1-i][3]==answer(OBS[1-i])
            check(g,tuple(disk(j,1010,0 if i==j else 3) for j in range(2)))
            clean(g)
            print('both wrong refused',i)


def guards():
    with run(both(),'TEST_OVERRUN56') as g:
        start(g)
        g.key('g')
        tick(g,1014)
        wait(g,'DONE','EXPIRED')
        assert state(g)[1][5]==0
        check(g,(disk(0,1010,3),disk(1,1010)))
        print('late second admission refused')
    for key in ('r','f10'):
        with run() as g:
            start(g)
            g.wait(lambda rows:unpack_from('<I',g.read(BASE+0x808,4))[0]==1000)
            g.key(key)
            stopped(g,'clock' if key=='r' else 'STOPPED')
            check(g,both())
            print('both stopped',key)
    with run() as g:
        start(g)
        g.key('f')
        tick(g,1090)
        wait(g,'EXPIRED','EXPIRED')
        check(g,both())
        clean(g)
        print('both expired')


def pair(i,chosen,other):
    return (other,chosen) if i else (chosen,other)


def cuts():
    for i,operation,sealed in product(range(2),('input','result','cancel'),(False,True)):
        j=1-i
        offset=1 if operation=='input' else 3
        sector=offset+int(sealed)
        due=1012 if operation=='input' else 1010
        before=disk(i,0 if operation=='input' else due)
        suffix={'input':0,'result':3,'cancel':2}[operation]
        complete=disk(i,due,suffix)
        edge=(sector+1)*512
        changed=complete[:edge]+before[edge:]
        with run(pair(i,before,disk(j,1010)),'TEST_CUT56='+str(sector)) as g:
            g.type('qw'[i]+dict(input=OBS[i]+'d',result='ag',cancel='c')[operation])
            stopped(g)
            check(g,pair(i,changed,disk(j,1010)))
            saved=g.readback()
        with run(saved) as g:
            expect={'input':'PAUSED','result':'DONE','cancel':'CANCELLED'}[operation] if sealed else 'CHECK DISK'
            wait(g,*pair(i,expect,'PAUSED'))
            assert not any(row[5] for row in state(g))
            g.type('qw'[j]+'ag')
            tick(g,1010)
            wait(g,*pair(i,expect,'DONE'))
            assert state(g)[i][5]==0 and state(g)[j][5]==1
            check(g,pair(i,changed,disk(j,1010,3)))
            clean(g)
            print('cold',i,operation,sector,expect,'neighbor done')


def damage():
    for i in range(2):
        j=1-i
        bad=bytearray(disk(i,1010))
        bad[528]^=1
        for case in ('marker','size','serial','damaged','wrong','orphan','substitute','swap'):
            ser=SERIAL
            changed=disk(i,1010)
            if case=='marker':
                changed=b'?'+changed[1:]
            if case=='size':
                changed=changed[:-512]
            if case=='serial':
                ser=pair(i,'AXIOM54-COPY-0000001',SERIAL[j])
            if case=='damaged':
                changed=bytes(bad)
            if case=='wrong':
                changed=disk(i,1010,3,wrong=b'0000')  # valid seal, invalid actions
            if case=='orphan':
                changed=disk(i)[:1536]+disk(i,1010,2)[1536:]
            if case=='swap':
                changed=changed[:512]+disk(j,1010)[512:]
            with run(pair(i,changed,disk(j,1010)),serial=ser) as g:
                if case=='substitute':
                    start(g)
                    changed=disk(i,1010,obs='2222')
                    with g.paths[i].open('r+b') as f:
                        f.seek(512)
                        f.write(changed[512:1536])
                else:
                    wait(g,*pair(i,'CHECK DISK','PAUSED'))
                    g.type('qw'[i]+'ac'+'qw'[j]+'a')
                    wait(g,*pair(i,'CHECK DISK','ARMED'))
                g.key('g')
                tick(g,1010)
                wait(g,*pair(i,'CHECK DISK','DONE'))
                check(g,pair(i,changed,disk(j,1010,3)))
                assert state(g)[i][5]==0
                clean(g)
                print('bad media',i,case,'neighbor done')
    both_wrong=tuple(disk(i,1010,3,wrong=b'0000') for i in range(2))
    with run(both_wrong) as g:
        wait(g,'CHECK DISK','CHECK DISK')
        g.type('qawag')
        tick(g,1010)
        assert not any(row[5] for row in state(g))
        check(g,both_wrong)
        print('joint wrong decisions refused')


def keyboard():
    for gap in (0,2):
        with run(both(0)) as g:
            wait(g,'EMPTY','EMPTY')
            # Preserve separate, incomplete drafts. Short and overlong
            # entries cannot be saved as work or inherited by the other lane.
            g.type('00d12300d')
            g.type('q01w31q23d')
            wait(g,'PAUSED','EMPTY')
            check(g,(disk(0,1012),disk(1)))
            g.type('t'*gap+'w02d')
            wait(g,'PAUSED','PAUSED')
            check(g,(disk(0,1012),disk(1,1012+gap)))
            start(g)
            g.type('g'+'t'*(2-gap))  # account for time spent before the second save
            tick(g,1012)
            if gap:
                wait(g,'DONE','ARMED')
                check(g,(disk(0,1012,3),disk(1,1014)))
                g.type('tt')
                tick(g,1014)
            wait(g,'DONE','DONE')
            s=state(g)
            assert [x[8] for x in s]==[1012,1012+gap]
            assert [x[6] for x in s]==[1,2]
            clean(g)
            done=g.readback()
            check(g,(disk(0,1012,3),disk(1,1012+gap,3)))
        with run(done) as g:
            wait(g,'DONE','DONE')
            g.type('qacwacf')
            tick(g,1090)
            wait(g,'DONE','DONE')
            assert not any(x[5] for x in state(g))
            check(g,done)
            clean(g)
            print('entered, completed and replayed',gap)
    with run(both(0)) as g:
        g.type('0123d')
        wait(g,'PAUSED','EMPTY')
        g.type('aw31gtt')
        tick(g,1012)
        rows=wait(g,'DONE','EMPTY')
        assert '31' in rows[10]
        g.type('02d')
        wait(g,'DONE','PAUSED')
        check(g,(disk(0,1012,3),disk(1,1024)))
        print('draft preserved while neighbor ran')
    with run() as g:
        start(g)
        g.key('f10')
        stopped(g)
        saved=g.readback()
        check(g,both())
    with run(saved) as g:
        wait(g,'PAUSED','PAUSED')
        g.key('g')
        tick(g,1010)
        assert not any(x[5] for x in state(g))
        g.type('wa')
        wait(g,'PAUSED','DONE')
        check(g,(disk(0,1010),disk(1,1010,3)))
        clean(g)
        print('cold permission reset')


def live():
    with run(both(0),wall=True) as g:
        wait(g,'EMPTY','EMPTY')
        g.type('0123d')
        wait(g,'PAUSED','EMPTY')
        g.type('ap')
        wait(g,'PAUSED','EMPTY')
        sleep(1.15)
        g.type('w3102d')
        wait(g,'PAUSED','PAUSED')
        a,b=[x[1] for x in state(g)]
        assert b>a
        g.type('qawap')
        wait(g,'ARMED','PAUSED')
        check(g,(disk(0,a),disk(1,b)))
        wait(g,'DONE','PAUSED',22)
        g.wait(lambda r:unpack_from('<I',g.read(BASE+0x904,4))[0]>0)
        sleep(1.6)
        s=state(g)
        assert a<=s[0][8]<=a+3 and s[1][5]==0,s
        check(g,(disk(0,a,3),disk(1,b)))
        g.capture('pair56-paused')
        g.key('a')
        wait(g,'DONE','DONE',7)
        s=state(g)
        assert b<=s[1][8]<=b+3 and [x[5] for x in s]==[1,1],s
        check(g,(disk(0,a,3),disk(1,b,3)))
        clean(g)
        g.capture('pair56-complete')
        print('ordinary RTC deadline/admitted',[(x[1],x[8]) for x in s])
        saved=g.readback()
    with run(saved,wall=True) as g:
        wait(g,'DONE','DONE')
        check(g,saved)
        assert not any(x[5] for x in state(g))
        clean(g)
        print('ordinary RTC both restored')


if __name__=='__main__':
    groups=(timing,permissions,faults,guards,cuts,damage,keyboard,live)
    chosen=sys.argv[1:] or [fn.__name__ for fn in groups]
    for name in chosen:
        old=N
        next(fn for fn in groups if fn.__name__==name)()
        assert Path('build/pair.img').read_bytes()==PAIR
        print(name,N-old,'boots passed')
    print('total',N,sha256(PAIR).hexdigest())
