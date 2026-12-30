"""Keyboard driven incident qualification on temporary Seed 67 media only."""
from contextlib import contextmanager
import csv,os,sqlite3,subprocess,sys
from hashlib import sha256
from pathlib import Path
from struct import pack,unpack
from tempfile import TemporaryDirectory
from time import monotonic,sleep

import compile68_test as b
from compile68_test import desk,e,t,preview,storage,BASE,append,wait,inspect
from bootstrap import tree,emit
from audit import as_source

assert __debug__
ROOT=Path('workflows/triage')
RULE=(ROOT/'transition.lisp').read_bytes()
IMAGE=Path('build/policy70.img').read_bytes()
CODE=emit(tree(RULE))
assert RULE not in IMAGE and CODE not in IMAGE and CODE==as_source(e.SOURCE,RULE)
SIGNALS='verified failed critical finished'.split()
ACTIONS='quiet replay hold open escalate recover update'.split()
LEVELS='CLEAR FAILED CRITICAL UNKNOWN'.split()
N=0


def fixture(flags):
    if flags.startswith("C:"):
        return c_fixture(flags[2:])
    with TemporaryDirectory() as tmp:
        path=Path(tmp)/'guest.img'
        subprocess.run(['nasm',*t.FLAGS,'-DEDIT67=1','-DCOMPILE68=1','-DPOLICY70=1',
                        *['-DTEST_'+v for v in flags.split()],'-f','bin','-Werror',
                        '-w-reloc-abs-word','-o',path,'x64/boot.asm'],check=True)
        blob=path.read_bytes()
        assert blob!=IMAGE and len(blob)==len(IMAGE) and blob[0x2400:]==IMAGE[0x2400:]
        return blob


@contextmanager
def boot(doc=RULE,flag='',body=None):
    global N
    d=t.Drive()
    d.body,d.serial,d.clock=body if body is not None else append(BASE,1,doc),e.SERIAL,False
    with desk.boot(fixture(flag) if flag else IMAGE,scratch_disk=d) as g:
        g.file=d.p
        g.stale=False
        g.snap=lambda:g.file.read_bytes()
        g.expected=d.body
        g.doc=doc
        limit=monotonic()+60
        while g.read(0x7c00,32)!=IMAGE[:32]:
            assert monotonic()<limit
            sleep(.04)
        wait(g,1,'Select')
        inspect(g)
        storage(g,d.body,0)
        yield g
        storage(g,g.expected,0)
    N+=1


def observe(g):
    return unpack('<11I',g.read(0x100258,44))


def build(g):
    preview(g,g.doc)
    g.key('y')
    wait(g,4,'BUILT')
    f=inspect(g,1)
    code=emit(tree(g.doc))
    assert g.read(0x115000+1968,1312)==(pack('<H',len(code))+code).ljust(656,b'\0')*2
    for i in (3,4):
        desk.trace(f[i],result=len(code))
    g.key('f9')
    wait(g,5,'TEST')
    inspect(g,1)


def match(g):
    build(g)
    g.key('y')
    wait(g,9,'MATCHED')
    assert observe(g)[:2]==(0,32)
    assert g.read(0x117620,32)==bytes([3])*32
    assert int.from_bytes(g.read(0x100234,4),'little')==33
    print('table',g.read(0x117600,32).hex())


def select(g):
    match(g)
    g.key('f5')
    wait(g,10,'SELECT')
    g.key('y')
    wait(g,6,'CHECKED')
    assert observe(g)[:10]==(1,32,0,3,0,3,0,0,7,32)


SQL=(ROOT/'reference.sql').read_text()


class Oracle:
    """SQL gets no labels. Reconstruct levels and watermarks separately."""
    def __init__(self):
        self.db=sqlite3.connect(':memory:')
        self.db.execute('CREATE TABLE events(arrival INTEGER,job TEXT,seq INTEGER,signal TEXT)')
        self.history=[]
        self.used=set()

    def states(self):
        a=[]
        for target in ('a','b'):
            high=-1
            level=3
            for job,seq,signal in self.history:
                if job==target and seq>high:
                    high=seq
                    if signal!=3:
                        level=signal
            a.extend((high+1,level))
        return a

    def add(self,job,seq,signal):
        status=self.states()
        mark,prior=status[0:2] if job=='a' else status[2:4]
        cell=prior*4+signal+16*(seq<mark)
        self.used.add(cell)
        self.history.append((job,seq,signal))
        self.db.execute('INSERT INTO events VALUES(?,?,?,?)',(len(self.history),job,seq,SIGNALS[signal]))
        answers=[v for _,v in self.db.execute(SQL)]
        assert len(answers)==len(self.history)
        state=self.states()
        return (*state,len(answers),sum(ACTIONS.index(a)>=3 for a in answers),ACTIONS.index(answers[-1]),cell)


def reference():
    values=[]
    for cell in range(32):
        q=Oracle()
        q.add('a',4,(cell//4)%4)
        high,level,_,_,_,_,decision,seen=q.add('a',3 if cell>=16 else 5,cell%4)
        assert seen==cell and high==(5 if cell>=16 else 6)
        values.append(level*8+decision)
        q.db.close()
    return bytes(values)


TABLE=reference()


def no_pages(g):
    for a in (0x110000,0x112000,0x114000):
        assert not any(g.read(a,4096))
    pt=unpack('<2048Q',g.read(0x1000,16384))
    assert not any(x&4 for x in pt) and not any(pt[1536+i] for i in (272,274,276))
    assert g.read(0x115000,1968)==desk.RECORD*3


def cleared(g):
    no_pages(g)
    assert not any(g.read(0x115000+1968,1360))
    assert not any(g.read(0x116000,5*4096))


def original(g):
    g.key('f8')
    wait(g,6,'ORIGINAL')
    cleared(g)
    assert observe(g)[:10]==(0,0,0,3,0,3,0,0,7,32)


def push(g,q,job,seq,signal,selected=True,expected=None):
    prefix='CHECKED' if selected else 'ORIGINAL'
    g.key(job)
    wait(g,7,prefix)
    g.key(str(seq))
    wait(g,8,prefix)
    g.key('vfcd'[signal])
    _,rows=wait(g,6,prefix)
    want=q.add(job,seq,signal)
    mask=(1,32) if selected else (0,0)
    assert observe(g)[:10]==mask+want,(observe(g),mask+want,rows)
    decision=ACTIONS[want[6]]
    if expected is not None:
        assert decision==expected
    fields=rows[12].split()
    assert fields==['Decision:',decision.upper(),'Events:',str(want[4]),'Proposals:',str(want[5])],fields
    for j in range(2):
        high,level=want[2*j:2*j+2]
        assert rows[7+2*j].split()[-2:]==[str(high-1) if high else '-',LEVELS[level]]
    return decision


def rollback(g):
    old=observe(g)
    g.key('f4')
    wait(g,6,'ORIGINAL')
    cleared(g)
    assert observe(g)[:10]==(0,0)+old[2:10]


def halt(g,reason):
    limit=monotonic()+12
    while 'HLT=1' not in g.call('human-monitor-command',**{'command-line':'info registers'}):
        assert monotonic()<limit,g.screen()
        sleep(.025)
    assert g.screen()[2].startswith('STOPPED') and g.screen()[5]==reason,g.screen()
    cleared(g)
    assert not any(g.read(0x100240,32))


def stop(g):
    g.key('f10')
    halt(g,'Session ended.')


def checked(g):
    no_pages(g)
    assert g.read(0x117600,64)==TABLE+bytes([3])*32
    assert g.read(0x100e50,2)==bytes([5,3])
    desk.trace(b.frames(g)[5],result=2**32+TABLE[-1])


def replay():
    events=list(csv.DictReader((ROOT/'events.csv').read_text().splitlines()))
    assert len(events)==16
    for scenario in ['original','selected','rollback']:
        q=Oracle()
        with boot() as g:
            selected=scenario!='original'
            if selected:
                select(g)
                checked(g)
            else:
                original(g)
            notices=[]
            for i,row in enumerate(events,1):
                if i==8 and scenario=='rollback':
                    # Discard an incomplete entry without clearing prior incidents.
                    g.key('b')
                    wait(g,7,'CHECKED')
                    g.key('9')
                    wait(g,8,'CHECKED')
                    rollback(g)
                    selected=False
                a=push(g,q,row['job'].lower(),int(row['sequence']),SIGNALS.index(row['signal']),
                       selected,row['expected'])
                if ACTIONS.index(a)>=3:
                    notices.append(i)
                if scenario=='selected' and i in (7,16):
                    sleep(.12)
                    g.capture(f'policy70-step{i}')
            assert notices==[2,6,7,10,11,14] and q.states()==[9,0,5,1]
            print('replay',scenario,notices,q.states())
            stop(g)
        q.db.close()


def transitions():
    coverage=set()
    for signal in range(4):
        with boot() as g:
            select(g)
            checked(g)
            q=Oracle()
            for j,prior in enumerate([3,0,1,2]):
                push(g,q,'a',2*j,prior)
                for old in range(4):
                    push(g,q,'a',0,old)
                push(g,q,'a',2*j+1,signal)
            assert len(q.history)==24
            coverage.update(q.used)
            stop(g)
            q.db.close()
    assert coverage==set(range(32))
    print('96 observations reached all 32 classes')


def rejected(g,cell,vector=32,error=0,disposition=3,result=None):
    build(g)
    g.key('y')
    _,rows=wait(g,6,'ORIGINAL')
    assert rows[4].startswith('Rule refused.')
    assert observe(g)==(0,0,0,3,0,3,0,0,7,32,cell+1)
    cleared(g)
    assert g.read(0x100234,4)==pack('<I',cell+2)
    f=b.frames(g)[5]
    desk.trace(f,vector,error,result)
    if vector==14:
        assert f[10]==0x117600
    clock=g.read(0x100e50,16)
    assert (clock[0],clock[1],clock[12])==(5,disposition,vector)
    q=Oracle()
    push(g,q,'b',1,1,False,'open')
    q.db.close()
    stop(g)


def mutated(cell,value):
    return b'(? (= x '+str(cell).encode()+b') '+str(value).encode()+b'\n'+RULE+b')'


def evaluate(expr,x):
    if type(expr)==int:
        return expr
    if expr=='x':
        return x
    op,a,y,*extra=expr
    test=evaluate(a,x)
    if op==b'?':
        return evaluate(y if test else extra[0],x)
    assert op in (b'=',b'<')
    return int(test==evaluate(y,x) if op==b'=' else test<evaluate(y,x))


def mutations(level):
    for cell,v in enumerate(TABLE):
        # One field at one index is wrong. Other answers stay exact.
        wrong=(v^8) if level else (v&~7)+((v%8+1)%7)
        doc=mutated(cell,wrong)
        expr=tree(doc)
        assert [evaluate(expr,i) for i in range(32)]==[wrong if i==cell else n for i,n in enumerate(TABLE)]
        with boot(doc) as g:
            rejected(g,cell,result=2**32+wrong)
        print('level' if level else 'action',cell,v,wrong)


def c_fixture(name):
    assert name in ('ADOPT','COPY','USE')
    with TemporaryDirectory() as tmp:
        p=Path(tmp)
        flags=next(z.split('=',1)[1].split() for z in Path('Makefile').read_text().splitlines()
                   if z.startswith('RECEIPT_CFLAGS '))
        more=['-fno-pie','-fno-asynchronous-unwind-tables','-fcf-protection=none',
              '-mgeneral-regs-only','-mno-red-zone']
        subprocess.run(['cc',*flags,*more,'-DEDIT67','-DCOMPILE68','-DPOLICY70',
                        '-DTEST_70_'+name,'-c','x64/note66.c','-o',p/'test.o'],check=True)
        subprocess.run(['ld','-T','x64/reconcile.ld','-o',p/'test.elf',p/'test.o'],check=True)
        subprocess.run(['objcopy','-O','binary','-j','.text',p/'test.elf',p/'test.bin'],check=True)
        body=(p/'test.bin').read_bytes()
        orig=Path('build/policy70.bin').read_bytes()
        assert body!=orig and len(body)<=8192 and IMAGE[0x4800:0x6800]==orig.ljust(8192,b'\0')
        return IMAGE[:0x4800]+body.ljust(8192,b'\0')+IMAGE[0x6800:]


def faults():
    for i in (0,15,31):
        for extra,vec,err,status in [(' 70_SPIN',40,0,4),('',14,5,6),('late',32,0,5)]:
            flag=f'CLOCK_LATE=5 70_LATE={i}' if extra=='late' else f'70_CELL={i}'+extra
            with boot(flag=flag) as g:
                rejected(g,i,vec,err,status)
            print('fault',i,vec,status)
    with boot(b'(? (= x 31) (f 1)\n'+RULE+b')') as g:
        rejected(g,31,result=0)
    for flag in ('ADOPT','COPY'):
        with boot(flag='C:'+flag) as g:
            match(g)
            g.key('f5')
            wait(g,10,'SELECT')
            g.key('y')
            halt(g,'Selection refused.')
    with boot(flag='C:USE') as g:
        select(g)
        lost(g)


def lost(g):
    q=Oracle()
    push(g,q,'a',1,1,True,'open')
    old=observe(g)
    g.type('a2v')
    _,rows=wait(g,6,'ORIGINAL')
    assert observe(g)[2:10]==old[2:10] and rows[4].startswith('Binding lost')
    cleared(g)
    push(g,q,'a',2,0,False,'recover')
    q.db.close()
    stop(g)


def hold(g):
    events=[dict(type='key',data=dict(down=d,key=dict(type='qcode',data='y')))
            for d in [True,True,False]]
    g.call('input-send-event',events=events)


def change(g):
    g.expected=append(g.expected,2,b'0')
    with g.file.open('r+b') as f:
        f.write(g.expected)
        f.flush()
        os.fsync(f.fileno())


def controls():
    for state in ['build','test','passed','select']:
        with boot() as g:
            if state=='build':
                preview(g,RULE)
                g.key('y')
                wait(g,4,'BUILT')
                g.key('y')
            elif state=='test':
                build(g)
                hold(g)
            else:
                match(g)
                if state=='passed':
                    g.key('y')
                else:
                    g.key('f5')
                    wait(g,10,'SELECT')
                    hold(g)
            halt(g,'Test cancelled.' if state in ('build','test') else 'Selection cancelled.')
    for state in ['test','select','after']:
        with boot() as g:
            if state=='test':
                build(g)
                change(g)
                g.key('y')
                halt(g,'Source changed.')
            elif state=='select':
                match(g)
                g.key('f5')
                wait(g,10,'SELECT')
                change(g)
                g.key('y')
                halt(g,'Selection refused.')
            else:
                select(g)
                change(g)
                g.type('a1v')
                wait(g,6,'ORIGINAL')
                assert observe(g)[:10]==(0,0,0,3,0,3,0,0,7,32)
                cleared(g)
                stop(g)
    with boot(body=append(BASE,1,RULE,4)) as g:
        g.key('f3')
        wait(g,1,'No such')
        original(g)
        stop(g)
    with boot() as g:
        match(g)
        g.key('f4')
        wait(g,6,'ORIGINAL')
        cleared(g)
        stop(g)
    with boot() as g:
        select(g)
        for keys in ['a2z','b9','a','f5']:
            if keys=='f5':
                g.key('f5')
            else:
                g.type(keys)
                if keys!='a2z':
                    g.key('esc')
            sleep(.07)
            wait(g,6,'CHECKED')
            assert observe(g)[:10]==(1,32,0,3,0,3,0,0,7,32)
        stop(g)


def editor():
    with e.run() as g:
        g.type(RULE.decode())
        e.verify(g,'Editing.',RULE,len(RULE))
        e.save(g,1,RULE,len(RULE))
        disk=g.snap()
        assert disk==append(BASE,1,RULE)
    print('keyboard-created',sha256(disk).hexdigest())
    with boot(body=disk) as g:
        select(g)
        q=Oracle()
        push(g,q,'a',0,2,True,'open')
        q.db.close()
        # Kill the test VM with an active selection.
    with boot(body=disk) as g:
        for k in ['y','f5','y','f9','y']:
            g.key(k)
            sleep(.06)
            wait(g,1,'Select')
            inspect(g)
        original(g)
        stop(g)


if __name__=='__main__':
    groups=dict(editor=editor,replay=replay,transitions=transitions,controls=controls,
                faults=faults,level=lambda:mutations(True),action=lambda:mutations(False))
    for name in sys.argv[1:] or groups:
        before=N
        groups[name]()
        print(name,N-before,'policy boots passed')
    print(N,'policy boots and',e.N,'editor boots;',sha256(IMAGE).hexdigest())
