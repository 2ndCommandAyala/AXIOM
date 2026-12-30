"""Use emulated keys only. No serial, network or QMP writes to guest memory."""
from hashlib import sha256
import json
from pathlib import Path
from struct import unpack_from
import subprocess
import sys
from tempfile import TemporaryDirectory
from time import monotonic,sleep
from desk_test import boot,trace,RECORD

sys.path.insert(0,str(Path('workflows/window').resolve()))
from fixture import CODE,TABLE,block
from score import ORDERS,ROOT,evaluate,samples

IMAGE=Path('build/select.img')
DISK=IMAGE.read_bytes()
assert DISK[0x3400:0x4400]==Path('build/selection.dat').read_bytes()
assert not any(DISK[0x4800:])
BASE,ASK,USE,LOCK=0,0x39,0xcc,0xf0
TITLE={BASE:'ARRIVAL   /',ASK:'PREVIEW   /',USE:'PROTECTED   /',LOCK:'ARRIVAL ONLY   /'}
RULE=(len(CODE).to_bytes(2,'little')+CODE).ljust(656,b'\0')


def build(flag):
    with TemporaryDirectory() as tmp:
        out=Path(tmp)/'fault.img'
        subprocess.run(['nasm','-DUSER_TASK=1','-DTIMER_TASK=1','-DOBS_TASK=1',
                        '-DLISP_LAB=1','-DDESK_LAB=1','-DSELECT_LAB=1',
                        '-DTEST_'+flag+'=1','-f','bin','-Werror','-w-reloc-abs-word',
                        '-o',out,'x64/boot.asm'],check=True)
        return out.read_bytes()


def fixture(rows,disk=DISK):
    return disk[:0x3a00]+block(rows)+disk[0x4400:]


def mutate(pos):
    return DISK[:pos]+bytes([DISK[pos]^1])+DISK[pos+1:]


def clean(g,valid=True):
    assert all(g.read(p,4096)==bytes(4096) for p in (0x110000,0x112000,0x114000))
    assert g.read(0x100900,1024)==bytes(1024)
    pages=unpack_from('<2048Q',g.read(0x1000,0x4000))
    assert all(not e&4 for e in pages)
    assert all(not pages[1536+j] for j in (272,274,276))
    for j in (12,13,14):
        assert pages[1536+j]&~0x60==(1<<63)+4096*j+1
    if valid:
        assert g.read(0x115000,3280)==RECORD*3+RULE*2
    return [unpack_from('<16Q',g.read(0x115d00+i*128,128)) for i in range(6)]


def await_mode(g,mode,published=False):
    limit=monotonic()+35
    while True:
        # VGA and supervisor state are separate QMP reads. Never pair an
        # in-progress screen with a later read of the completion byte.
        state=g.read(0x100230,16)
        rows=g.screen()
        if (rows[6].startswith(TITLE[mode]) and state[:3]==bytes([mode,0,published])
            and g.read(0x100230,16)==state
            and rows[9]==('Batch complete.' if published else 'No batch output.')):
            break
        if rows[6].startswith('STOPPED') or monotonic()>limit:
            raise AssertionError((mode,rows,state.hex(),g.read(0x100100,32).hex()))
        sleep(.02)
    if not published:
        assert not any(state[4:]) and g.read(0x100500,2048)==bytes(2048)
        assert not rows[11] and not rows[13]
    return rows,state


def initial(g):
    await_mode(g,BASE)
    frames=clean(g)
    for i,t in enumerate(frames[:5]):
        trace(t,result=int.from_bytes(RECORD[:2],'little') if i<3 else len(CODE))
    assert not any(frames[-1])


def choose(g):
    g.key('p')
    await_mode(g,ASK)
    g.key('y')
    await_mode(g,USE)


def run(g,mode,rows,valid=True):
    g.key('ret')
    screen,state=await_mode(g,mode,True)
    n=len(rows)
    result=g.read(0x100500,1024)
    wanted=bytearray()
    for r in rows:
        jobs=list(zip(r[:8:2],r[1:8:2]))
        if mode!=USE:
            wanted+=bytes(4)
        elif r[8]!=1:
            wanted+=bytes([0,2,0,0])
        else:
            wanted+=bytes([evaluate(jobs)[0],1,0,0])
    assert result==wanted.ljust(1024,b'\0')
    changed=sum(i!=0 for i in wanted[::4])
    skipped=wanted[1::4].count(2)
    assert unpack_from('<III',state,4)==(n if mode==USE else 0,changed,skipped)
    assert screen[11]=='First order: '+' '.join(str(j+1) for j in ORDERS[result[0]])
    assert screen[13].split()==['Queues:',str(n),'Changed:',str(changed),'Bound','fallback:',str(skipped)],(screen,state.hex())
    frames=clean(g,valid)
    if mode==USE and skipped<n:
        last=max(i for i,r in enumerate(rows) if r[8]==1)
        trace(frames[5],result=(1<<32)+wanted[4*last])
    return bytes(wanted),changed


def stopped(g):
    # A prefix of the VGA message can precede the final stores. Compare
    # post-halt frames only, and require the entire expected text.
    g.wait(lambda r:r[6].startswith('STOPPED'))
    limit=monotonic()+6
    while 'HLT=1' not in g.call('human-monitor-command',**{'command-line':'info registers'}):
        assert monotonic()<limit,g.screen()
        sleep(.01)
    rows=g.screen()
    assert rows[6]=='STOPPED   /   no further output; reboot to restart',rows
    assert g.read(0x100500,2048)==bytes(2048) and not g.read(0x100232,1)[0]
    clean(g,False)
    g.type('py\n')
    sleep(.05)
    assert rows==g.screen()


def demo():
    rows=[DISK[0x3a02+9*i:0x3a0b+9*i] for i in range(4)]
    with boot(DISK) as g:
        initial(g)
        for text in ('y','pp','p\x1b','pa','p\n','pr','ry'):
            g.type(text)
            sleep(.04)
            await_mode(g,BASE)
        g.key('p+y')
        sleep(.04)
        await_mode(g,BASE)
        original,_=run(g,BASE,rows)
        choose(g)
        proposal,count=run(g,USE,rows)
        assert count==2 and proposal[0]==15 and proposal[5]==2
        g.capture('selection-on')
        g.key('r')
        await_mode(g,BASE)
        restored,_=run(g,BASE,rows)
        assert original==restored
        g.capture('selection-off')
        g.key('f10')
        stopped(g)
    with boot(DISK) as g:
        initial(g)
        choose(g)
        run(g,USE,rows)
    with boot(DISK) as g:
        initial(g)
        assert run(g,BASE,rows)[0]==original
        for _ in range(200):
            g.key('r')
            await_mode(g,BASE)
            assert run(g,BASE,rows)[0]==original
        print('200 fresh screen/result checks passed',flush=True)
    print('activation, rollback, local stop and cold restart passed',flush=True)


def controls():
    first=bytes([3,20,8,12,1,5,4,9,1])
    second=bytes([4,15,4,11,4,8,1,7,1])
    mixed=[second[:-1]+bytes([limit]) for limit in (0,1,2,255)]
    with boot(fixture(mixed)) as g:
        initial(g)
        choose(g)
        out,changed=run(g,USE,mixed)
        assert changed==1 and list(out[1::4])==[2,1,2,2]
    print('missing/qualified/excessive/unknown bounds checked',flush=True)
    for name,vec,err in [('SPIN',40,0),('FAULT',6,0),('STATE',14,7),
                         ('WRONG',32,0),('RANGE',32,0),('DAMAGE',32,0)]:
        rows=[first,second]
        with boot(fixture(rows,build('SELECT_'+name))) as g:
            initial(g)
            choose(g)
            g.key('ret')
            await_mode(g,LOCK)
            last=clean(g,name!='DAMAGE')[5]
            trace(last,vec,err)
            if name=='DAMAGE':
                assert last[7]==(1<<32)+15
            elif name=='WRONG':
                assert last[7]==(1<<32)+(evaluate(list(zip(second[:8:2],second[1:8:2])))[0]^1)
            elif name=='RANGE':
                assert last[7]==(1<<32)+24
            elif name=='STATE':
                assert last[10]==0x100230
            g.type('rpy')
            sleep(.05)
            await_mode(g,LOCK)
            assert run(g,LOCK,rows,name!='DAMAGE')[0]==bytes(8)
        print(name,'reverted and locked',flush=True)
    for label,blob in [('bootstrap',build('LISP_REBUILD')),('compile',build('LISP_PROGRAM')),
                       ('source',mutate(0x3400)),('pin',mutate(0x3802)),
                       ('order table',mutate(0x3940)),('duration',fixture([b'\0'+first[1:]])),
                       ('deadline',fixture([bytes([3,21])+first[2:]])),
                       ('count',DISK[:0x3a00]+b'\x01\x01'+DISK[0x3a02:])]:
        with boot(blob) as g:
            stopped(g)
        print(label,'stopped',flush=True)


def replay():
    digest=sha256()
    for case,seed in json.loads((ROOT/'seeds.json').read_text()).items():
        data=[bytes(v for job in jobs for v in job)+b'\1' for jobs,_ in samples(seed,case)]
        total=0
        for start in (0,256):
            rows=data[start:start+256]
            with boot(fixture(rows)) as g:
                initial(g)
                before,_=run(g,BASE,rows)
                choose(g)
                results,changed=run(g,USE,rows)
                total+=changed
                g.key('r')
                await_mode(g,BASE)
                after,_=run(g,BASE,rows)
                assert before==after
                digest.update(before+results+after)
                print(case,start,'changed',changed,flush=True)
        assert total=={'A':173,'B':106}[case]
    print('1024 queues x 3 passes',digest.hexdigest())


if __name__=='__main__':
    demo()
    controls()
    replay()
    assert IMAGE.read_bytes()==DISK
    print('22 selection boots passed',sha256(DISK).hexdigest())
