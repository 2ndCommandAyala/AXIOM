"""Observe real guest IRQ0 and PIT read-back. No guest RAM edits or live jobs."""
from contextlib import contextmanager
from hashlib import sha256
from pathlib import Path
from struct import Struct
from tempfile import TemporaryDirectory
from time import monotonic,sleep
import json
import os
import signal
import subprocess
import sys
import twin_test as t
from select_test import trace,RECORD,CODE

IMAGE=Path('build/clock.img')
DISK=IMAGE.read_bytes()
BASE=0x100e00
RECORD47=Struct('<BBHBBHBBHB3x')
LIMIT=59659
assert len(DISK)==1474560 and DISK[0x2400:0x4400]==t.DISK[0x2400:0x4400]
assert Path('build/clock-vm.bin').read_bytes() in DISK
assert not any(DISK[0x6800:])
assert all(m in DISK[0x4800:] for m in t.MARK)
boots=0


def build(flag):
    flags=['USER_TASK','TIMER_TASK','OBS_TASK','LISP_LAB','DESK_LAB','SELECT_LAB',
           'KEEP_LAB','INBOX_LAB','TWIN_LAB','CLOCK_LAB']
    with TemporaryDirectory() as tmp:
        path=Path(tmp)/'clock-test.img'
        subprocess.run(['nasm',*['-D'+f+'=1' for f in flags],'-DTEST_'+flag,
                        '-f','bin','-Werror','-w-reloc-abs-word','-o',path,'x64/boot.asm'],check=True)
        return path.read_bytes()


class ClockDevices(t.Devices):
    def attach(self,root,args):
        super().attach(root,args)
        if self.marker:
            args.extend(['-debugcon','file:'+str(root/'stage')])


@contextmanager
def session(image=DISK,images=t.EMPTY,wall=False,marker=False):
    global boots
    t.WALL=wall
    device=ClockDevices(images,t.SERIAL)
    device.marker=marker
    with t.boot(image,scratch_disk=device) as g:
        g.medium,g.receipt=device.paths
        g.readback=lambda:tuple(p.read_bytes() for p in device.paths)
        yield g
    boots+=1


def records(g):
    return list(RECORD47.iter_unpack(g.read(BASE,6*16)))


def ok(row,index):
    phase,reason,limit,start,pending,initial,end,irq,left,vector=row
    assert (phase,reason,limit,start,pending,end,irq,vector)==(index,3,LIMIT,48,0,48,0,32),row
    assert 0<left<=initial<=LIMIT,row
    return LIMIT-left


def checked(g,images=t.EMPTY,n=0):
    t.ordinary(g,images,n)
    data=records(g)
    assert not any(data[5])
    return [ok(row,i) for i,row in enumerate(data[:5])]


def stop(g):
    limit=monotonic()+20
    while True:
        r=g.screen()
        if r[6].startswith('STOPPED') and 'HLT=1' in g.call(
                'human-monitor-command',**{'command-line':'info registers'}):
            break
        assert monotonic()<limit,(r[6:16],records(g))
        sleep(.02)
    return g.screen()


def refused(g,phase,reason):
    r=stop(g)
    rec=records(g)
    frame=t.clean(g,False)
    assert g.readback()==t.EMPTY
    assert not any(g.read(0x100500,2048)) and not g.read(0x100232,1)[0]
    assert r[11]==f'Stage: {phase+1} of 5     Timer limit in ticks: {LIMIT}',(r[6:16],rec)
    assert r[13]=='No startup result released. No journal write.'
    assert g.read(0x100df0,2)==bytes([0,{1:1,4:2,5:3}[reason]])
    for i in range(phase):
        ok(rec[i],i)
        trace(frame[i],result=int.from_bytes(RECORD[:2],'little') if i<3 else len(CODE))
    row=rec[phase]
    assert row[:3]==(phase,reason,LIMIT),row
    assert not any(any(v) for v in rec[phase+1:]+frame[phase+1:])
    assert not any(g.read(0x115000+656*phase,656*(5-phase)))
    if reason==1:
        assert 'preflight' in r[9] and not any(frame[phase]) and not any(row[3:])
        assert g.read(0x100208,1)==b'\1' # Latched pending IRQ in the preflight fixture.
    elif reason==4:
        assert 'interrupt' in r[9] and row[9]==40 and row[6]&128,row
        trace(frame[phase],40)
        assert frame[phase][7]==0
    else:
        assert 'Return refused' in r[9] and row[9]==32 and frame[phase][7]==0
        trace(frame[phase],result=0)
    assert g.read(0x100204,4)==phase.to_bytes(4,'little')
    return row


def control():
    with session(build('IRQ_A=1')) as g:
        refused(g,0,1)
    print('preflight refused',flush=True)
    for kind,why in [('SPIN',4),('LATE',5)]:
        for phase in range(6):
            image=build(f'CLOCK_{kind}={phase}')
            if phase<5:
                with session(image) as g:
                    row=refused(g,phase,why)
                    if phase==2:
                        g.capture('clock-'+kind.lower())
            else:
                pending=t.history(1)
                with session(image,pending) as g:
                    checked(g,pending,1)
                    t.submit(g,1)
                    t.state(g,pending[0],1,t.A,mode=t.LOCK)
                    row=records(g)[5]
                    assert row[:3]==(5,why,LIMIT) and t.clean(g)[5][7]==0
                    assert g.readback()==pending and g.read(0x100df0,1)==bytes(1)
                    g.type('rpy')
                    sleep(.04)
                    t.state(g,pending[0],1,t.A,mode=t.LOCK)
                    g.key('g')
                    expected=tuple(t.put(d,1,t.pair(1,t.A)) for d in pending)
                    t.state(g,expected[0],2,t.A,0,mode=t.LOCK,published=True)
                    assert g.readback()==expected
            if why==5:
                assert row[6]&128 and row[7]==1 and row[9]==32,row
            else:
                assert row[6]&128 and row[9]==40,row
            print(kind,phase+1,row,flush=True)
    for flag,image in [('size',build('CLOCK_SIZE=1')),('speed',DISK)]:
        with session(image) as g:
            ticks=checked(g)
            t.submit(g,0)
            t.state(g,t.history(1)[0],1,t.A)
            t.submit(g,1)
            t.state(g,t.history(2)[0],2,t.A,t.score(t.A),published=True)
            ticks.append(ok(records(g)[5],5))
            assert g.readback()==t.history(2)
            print(flag,ticks,sum(ticks[:5]),flush=True)
            if flag=='size':
                baseline=ticks
            else:
                assert all(a<b for a,b in zip(ticks,baseline,strict=True))


def startup(g):
    limit=monotonic()+20
    while True:
        r=g.screen()
        if r[15].startswith('Finished:') or r[6].startswith('STOPPED'):
            return r
        assert monotonic()<limit,(r[6:16],records(g))
        sleep(.015)


def marker_probe():
    # Only touch the newly started test process owned by this harness.
    # The debugging port is output-only and absent in the release image.
    for phase in (0,2,4):
        image=build(f'CLOCK_MARK={phase}')
        for pause in (False,True):
            with session(image,wall=True,marker=True) as g:
                path=g.root/'stage'
                limit=monotonic()+15
                while not path.exists() or path.stat().st_size==0:
                    assert g.proc.poll() is None and monotonic()<limit,(g.screen()[6:16],records(g))
                    sleep(.0004)
                if pause:
                    p=g.proc
                    assert p.poll() is None
                    started=monotonic()
                    try:
                        p.send_signal(signal.SIGSTOP)
                        while True:
                            fields=Path(f'/proc/{p.pid}/status').read_text().splitlines()
                            if any(l.startswith('State:') and 'T (stopped)' in l for l in fields):
                                break
                            assert monotonic()-started<1
                            sleep(.001)
                        sleep(.12)
                    finally:
                        p.send_signal(signal.SIGCONT)
                    duration=round(1000*(monotonic()-started),2)
                else:
                    duration=0
                assert path.read_bytes()==b'!'
                r=startup(g)
                if r[6].startswith('STOPPED'):
                    reason=records(g)[phase][1]
                    assert reason in (4,5),(r[6:16],records(g))
                    row=refused(g,phase,reason)
                    print('hold ms',duration,'stage',phase+1,'stopped',row,flush=True)
                    assert pause
                else:
                    ticks=checked(g)
                    print('hold ms',duration,'stage',phase+1,'admitted',ticks,flush=True)
                assert g.readback()==t.EMPTY


def series():
    output=Path('build/clock-series.jsonl')
    digest=sha256(DISK).hexdigest()
    accepted=0
    with output.open('w') as f:
        for run in range(40):
            with session(wall=True) as g:
                r=startup(g)
                stopped=r[6].startswith('STOPPED')
                if stopped:
                    phase=int.from_bytes(g.read(0x100204,4),'little')
                    reason=records(g)[phase][1]
                    assert reason in (1,4,5),(r[6:16],records(g))
                    refused(g,phase,reason)
                    print('stop',run+1,phase+1,reason,flush=True)
                else:
                    checked(g)
                    accepted+=1
                assert g.readback()==t.EMPTY
                item=dict(boot=run+1,image=digest,accepted=not stopped,records=records(g))
                f.write(json.dumps(item,separators=(',',':'))+'\n')
                f.flush()
            if (run+1)%10==0:
                print(run+1,'boots observed,',accepted,'accepted',flush=True)
    assert boots==40 and IMAGE.read_bytes()==DISK
    print('series',sha256(output.read_bytes()).hexdigest(),flush=True)


if __name__=='__main__':
    if sys.argv[1:]==['--series']:
        series()
    elif sys.argv[1:]==['--controls']:
        control()
        marker_probe()
        assert boots==21 and IMAGE.read_bytes()==DISK
        print(boots,'control boots',sha256(DISK).hexdigest())
    else:
        raise SystemExit('choose --controls or --series')
