"""Synthetic keyboard workflow; private temporary QEMU files only.
No serial input, memory writes, network, real jobs or message transport.
"""
from collections import Counter
from hashlib import sha256
from itertools import product
from pathlib import Path
from random import Random
from struct import unpack_from
from tempfile import TemporaryDirectory
from time import sleep
import subprocess
import sys
import clock_test as c
import twin_test as t
from select_test import trace
from score import ORDERS

IMAGE=Path('build/flow.img').read_bytes()
assert len(IMAGE)==1474560 and not any(IMAGE[0x7c00:])
for worker,digest in [('observed','5dc353e54a83828ea78aa9fa36c4d7e6081524ffd1b5764b92293ee5c801247c'),
                      ('witness','1700645cb7fd7ead7cdb08a9eb44c1b9c770d69af235dc2722be3701f0598487')]:
    blob=Path('build/'+worker+'.bin').read_bytes()
    assert sha256(blob).hexdigest()==digest and IMAGE[0x6c00:0x7c00].count(blob)==1
BASE=0x118000
LONG='1130'*3+'3333'*5
TALLY=Counter()


def variant(flag,*extra):
    flags='USER_TASK TIMER_TASK OBS_TASK LISP_LAB DESK_LAB SELECT_LAB KEEP_LAB INBOX_LAB TWIN_LAB CLOCK_LAB FLOW_LAB'
    with TemporaryDirectory() as tmp:
        image=Path(tmp)/'test.img'
        subprocess.run(['nasm',*['-D'+f+'=1' for f in flags.split()],'-DTEST_'+flag,*['-DTEST_'+s for s in extra],
                        '-f','bin','-Werror','-w-reloc-abs-word','-o',image,'x64/boot.asm'],check=True)
        return image.read_bytes()


def reference(raw,cases):
    # Work by job in ORIGINAL order, not by guest event or delivery order.
    assert len(raw)==4*len(cases)
    actions={}
    for job in range(4):
        fails=0
        for turn,digit in enumerate(raw[job::4],1):
            if digit=='0':
                code='2'
            elif digit=='3':
                code='5' if fails else '0'
                fails=0
            else:
                assert digit in '12'
                fails+=1
                code={1:'3',3:'4'}.get(fails,'0')
            actions[turn,job]=code
    order=[(turn,j) for turn,case in enumerate(cases,1)
           for j in ORDERS[t.score(*case)&255]]
    triples=bytes(v for turn,j in order for v in (j,turn,int(raw[(turn-1)*4+j])))
    return triples,''.join(actions[k] for k in order),actions


def grouped(s):
    return ' '.join(s[i:i+4] for i in range(0,len(s),4))


def inspect(g):
    t.clean(g)
    for j,entry in [(18,0x12001),(0x118,0x8000000000118003)]:
        assert int.from_bytes(g.read(0x4000+8*j,8),'little')&~0x60==entry
    assert not any(g.read(0x116000,640)) and g.read(0x100230,3)==bytes(3)
    data=g.read(BASE,4096)
    frames=[unpack_from('<16Q',data,k) for k in (256,384)]
    timers=list(c.RECORD47.iter_unpack(g.read(c.BASE+96,32)))
    return data,frames,timers


def reset(g,media):
    g.key('esc')
    g.wait(lambda r:r[15].startswith('Finished:') and 'O Outcomes' in r[21])
    assert g.read(BASE,4096)==bytes(4096) and g.readback()==media


def run(g,media,raw,cases=None,typed=None,leave=False):
    n=len(raw)
    triples,vector,jobs=reference(raw,cases or t.CASES[:n//4])
    g.type('o'+(typed or raw)+'v')
    g.wait(lambda r:r[6].startswith('STOPPED') or g.read(BASE+3,1)==b'\1')
    data,frames,timers=inspect(g)
    rows=g.screen()
    count=sum(ch in '345' for ch in vector)
    assert data[:8]==bytes([3,n,n,1,count,0,0,0]),(data[:8],rows[6:16],timers)
    assert data[32:64]==bytes(map(int,raw)).ljust(32,b'\0')
    assert data[64:160]==triples.ljust(96,b'\0')
    assert data[160:224]==vector.encode().ljust(32,b'\0')*2
    for phase in (6,7):
        trace(frames[phase-6],result=n)
        c.ok(timers[phase-6],phase)
    assert rows[6].startswith('AGREED') and 'No messages sent.' in rows[21]
    assert rows[9]=='Observed:   '+grouped(raw),rows[9]
    assert rows[11]=='Job order:  '+grouped(''.join(str(j+1) for j in triples[::3]))
    assert rows[13]=='Decisions:  '+grouped(''.join('-?HOER'[int(ch)] for ch in vector))
    assert rows[15]=='Proposed notices: '+str(count) and g.readback()==media
    if not leave:
        reset(g,media)
    return vector,jobs


def exhaustive():
    media=t.history(2)
    with t.session(media,IMAGE) as g:
        t.ordinary(g,media,2)
        for i,keys in enumerate(product('0123',repeat=4),1):
            TALLY.update(run(g,media,''.join(keys))[0])
            if i%64==0:
                print('short',i,TALLY,flush=True)
    random=Random(48)
    trials=[LONG]+[''.join(random.choices('0123',k=32)) for _ in range(31)]
    assert len(set(trials))==32
    results=[t.score(*case) for case in t.CASES]
    assert {0,256,512}<=set(results) and any(x&255 for x in results)
    media=t.history(16)
    with t.session(media,IMAGE) as g:
        t.ordinary(g,media,16)
        for raw in trials[1:]+trials[:1]:
            TALLY.update(run(g,media,raw,leave=raw==LONG)[0])
        sleep(.1)
        g.capture('flow-review')
        assert g.readback()==media
    assert set(TALLY)==set('02345') and sum(TALLY.values())==2048
    print('matrix',TALLY,'notices',sum(TALLY[k] for k in '345'),'orders',results,flush=True)


def live():
    results=[]
    for protected in (True,False):
        with c.session(IMAGE,wall=True) as g:
            c.checked(g)
            g.key('o')
            sleep(.05)
            assert not any(g.read(BASE,4096))
            t.submit(g,0)
            pending=t.history(1)
            t.state(g,pending[0],1,t.A)
            g.key('o')
            sleep(.05)
            t.state(g,pending[0],1,t.A)
            assert not any(g.read(BASE,4096)) and g.readback()==pending
            if protected:
                t.choose(g)
            g.key('g')
            score=t.score(t.A,protected)
            media=tuple(t.put(d,1,t.pair(1,t.A,score)) for d in pending)
            t.state(g,media[0],2,t.A,score,published=True)
            if protected:
                c.ok(c.records(g)[5],5)
            results.append(run(g,media,'1310',[(t.A,protected)],'1313\b0',leave=True))
            if protected:
                sleep(.1)
                g.capture('flow-first')
                saved=g.readback()
            else:
                g.key('f10')
                c.stop(g)
                assert not any(g.read(BASE,4096)) and g.readback()==media
    t.WALL=False
    assert results[0][0]!=results[1][0] and results[0][1]==results[1][1]
    print('keyboard, corrected entry and F10',results,flush=True)
    with t.session(saved,IMAGE) as g:
        t.ordinary(g,saved,2)
        assert not any(g.read(BASE,4096)) and not any(g.read(c.BASE+96,32))
        for bad in ('v','123v','11111','p','4','1111\n','1111g'):
            g.type('o'+bad)
            g.wait(lambda r:r[6].startswith('Invalid outcomes.'))
            assert g.read(BASE,4096)==b'\4'+bytes(4095)
            g.type('vpyg')
            reset(g,saved)
        g.type('o123')
        g.wait(lambda r:r[9]=='Observed:   123_')
        reset(g,saved)
        assert run(g,saved,'1310')==results[0]
    print('cold restart, malformed input, cancellation and replay passed',flush=True)


def gates():
    dirty=(t.put(t.history(2)[0],2,t.record(2)[:512]),t.history(2)[1])
    with t.session(dirty,IMAGE) as g:
        t.ordinary(g,dirty,2,dirty=True)
        g.type('o1111v')
        sleep(.05)
        t.ordinary(g,dirty,2,dirty=True)
        assert not any(g.read(BASE,4096))
    pending=(t.history(3)[0],t.history(2)[1])
    with t.session(pending,IMAGE) as g:
        t.gate(g,pending,3)
        g.type('o1111v')
        sleep(.04)
        assert t.screen(g)[6].startswith('RECOVERY ONLY') and g.readback()==pending
        assert not any(g.read(BASE,4096))
    mismatch=(t.history(2)[0],t.history(4)[1])
    with t.session(mismatch,IMAGE) as g:
        t.halted(g,7,1,'Record beyond work history')
        assert g.readback()==mismatch and not any(g.read(BASE,4096))
    print('dirty, recovery-only and mismatched histories blocked',flush=True)


def fault(kind,phase):
    flag=('CLOCK_' if kind=='LATE' else 'FLOW_')+kind+'='+str(phase)
    media=t.history(2)
    with t.session(media,variant(flag)) as g:
        t.ordinary(g,media,2)
        g.type('o1111v')
        rows=c.stop(g)
        assert 'No proposals released.' in rows[6] and not any(rows[7:22]),rows[6:22]
        data,frames,timers=inspect(g)
        assert not any(data[3:8]+data[160:224]) and g.readback()==media
        for i in (6,7):
            frame,timer=frames[i-6],timers[i-6]
            if kind!='BOTH' and i==phase and kind in ('SPIN','FAULT','PRIVATE','WRITE','LATE'):
                vector,error,why={'SPIN':(40,0,4),'FAULT':(6,0,6),'PRIVATE':(14,5,6),
                                  'WRITE':(14,7,6),'LATE':(32,0,5)}[kind]
                trace(frame,vector,error)
                assert timer[:3]==(i,why,c.LIMIT) and timer[9]==vector,(frame,timer)
                if vector==14:
                    assert frame[10]==(BASE+160 if kind=='PRIVATE' else 0x114004)
                if kind=='LATE':
                    assert frame[7]==0 and timer[6]&128 and timer[7]==1
            elif i>phase and kind not in ('WRONG','BOTH'):
                assert not any(frame+timer)
            else:
                trace(frame,result=3 if i==phase and kind=='LENGTH' else 4)
                c.ok(timer,i)
        if kind=='WRONG' and phase==7:
            sleep(.1)
            g.capture('flow-refused')
        g.type('ovpyg')
        sleep(.03)
        assert rows==g.screen() and g.readback()==media
    print('withheld',flag,flush=True)


def edges():
    media=t.history(2)
    for unit in (0,1):
        # The only mutation is in one freshly created simulator file, with
        # the VM stopped. No live disks, QMP memory writes or guest code edits.
        with t.session(media,IMAGE) as g:
            t.ordinary(g,media,2)
            g.type('o1111')
            g.wait(lambda r:r[9]=='Observed:   1111 _')
            g.call('stop')
            expected=list(media)
            expected[unit]=t.put(media[unit],2,t.record(2)[:512])
            path=(g.medium,g.receipt)[unit]
            assert path.parent==g.root and path.name==f'journal-{unit}.raw'
            with path.open('r+b') as f:
                f.seek(512+2*1024)
                assert f.write(t.record(2)[:512])==512
            assert g.readback()==tuple(expected)
            g.call('cont')
            g.key('v')
            rows=c.stop(g)
            assert not any(g.read(BASE,4096)+g.read(c.BASE+96,32)),rows
            assert g.readback()==tuple(expected)
            print('refused new dirty tail',unit,rows[9],flush=True)
    # First try exactly the shared error that passed in the original
    # integration. Then change other action classes and later positions.
    for raw,at,wrong in [('1111',0,'0'),('0000',0,'3'),('3333',0,'5'),
                         ('1111'*3,8,'0'),('1111'*3+'3333',12,'0'),(LONG,31,'3')]:
        n=len(raw)
        media=t.history(n//2)
        vector=reference(raw,t.CASES[:n//4])[1]
        assert vector[at]!=wrong
        with t.session(media,variant('FLOW_BOTH='+str(ord(wrong)),'FLOW_AT='+str(at))) as g:
            t.ordinary(g,media,n//2)
            g.type('o'+raw+'v')
            rows=c.stop(g)
            data,frames,timers=inspect(g)
            assert 'No proposals released.' in rows[6] and not any(rows[7:22])
            for phase in (6,7):
                trace(frames[phase-6],result=n)
                c.ok(timers[phase-6],phase)
            assert not any(data[3:8]+data[160:228]) and g.readback()==media
            print('shared error refused',at,vector[at],wrong,flush=True)


if __name__=='__main__':
    assert __debug__
    if '--matrix' not in sys.argv:
        live()
        gates()
        edges()
        for kind in ('WRONG','LENGTH','SPIN','FAULT','PRIVATE','WRITE','LATE'):
            for phase in (6,7):
                fault(kind,phase)
        for illegal in (ord('1'),ord('6')):
            fault('BOTH',illegal)
    if '--controls' not in sys.argv:
        exhaustive()
    print('flow boots',t.boots+c.boots,'sha256',sha256(IMAGE).hexdigest())
