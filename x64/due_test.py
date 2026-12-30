"""Seed 54: read-only boot and two temporary marked drives. No host scheduler."""
from contextlib import contextmanager
from datetime import datetime,timedelta
from functools import lru_cache
from hashlib import sha256
from pathlib import Path
from struct import unpack,pack_into
from tempfile import TemporaryDirectory
from time import sleep,monotonic
import subprocess
import sys

import route_test as route
from route_test import l,t,w
assert __debug__
DUE=Path('build/due.img').read_bytes()
BASE=0x11a800
START=datetime(2000,1,1)
DATE='2028-02-29T23:59:55'
N=0
FLAGS=next(line.split(':=')[1].split() for line in Path('Makefile').read_text().splitlines()
           if line.startswith('LINK_FLAGS :='))+['-DROUTE_LAB=1','-DDUE_LAB=1']


@lru_cache(None)
def image(*extra):
    if not extra:
        return DUE
    with TemporaryDirectory() as tmp:
        f=Path(tmp)/'due.img'
        subprocess.run(['nasm',*FLAGS,*['-D'+v for v in extra],'-f','bin','-Werror',
                        '-w-reloc-abs-word','-o',f,'x64/boot.asm'],check=True)
        return f.read_bytes()


def media(q,n):
    return tuple(d[:512].replace(b'AXIOM53',b'AXIOM54')+d[512:] for d in route.expected(q,n))


class Drives(route.Device):
    def attach(self,root,args):
        super().attach(root,args)
        args.extend(['-rtc','base='+self.date+',clock=vm'])
        if not self.old:
            for i,value in enumerate(args):
                if value.startswith('ide-hd,'):
                    assert 'serial=AXIOM53-' in value
                    args[i]=value.replace('serial=AXIOM53-','serial=AXIOM54-')


@contextmanager
def boot(files,blob=None,date=DATE,old=False,wall=False):
    if blob is None:
        blob=DUE
    global N
    d=Drives(w.SEND,files,wall)
    d.date,d.old=date,old
    with t.boot(blob,scratch_disk=d) as g:
        g.medium,g.receipt=d.paths
        g.readback=lambda:tuple(p.read_bytes() for p in d.paths)
        limit=monotonic()+30
        while not g.screen()[1].startswith('AXIOM'):
            assert monotonic()<limit,g.screen()
            sleep(.02)
        g.side=w.SEND
        with w.socket.socket(w.socket.AF_UNIX,w.socket.SOCK_STREAM) as sock:
            sock.settimeout(6)
            sock.connect(str(d.uart))
            g.uart=sock
            yield g
    N+=1


def timer(g):
    return unpack('<BB2xIIII',g.read(BASE,20))


def wait(g,line,prefix,timeout=9):
    limit=monotonic()+timeout
    while True:
        rows=g.screen()
        if rows[line].startswith(prefix):
            return rows
        assert not rows[6].startswith('STOPPED') and monotonic()<limit,(prefix,rows[6:22],timer(g))
        sleep(.012)


def pending(g,files,q=2):
    t.ordinary(g,files,q)
    g.key('o')
    wait(g,6,'SAVED')


SAMPLE=int((datetime.fromisoformat(DATE)-START).total_seconds())
TARGET=SAMPLE+12


def fixed(at,*flags):
    return image('TEST_NOW54='+str(at),*flags)


def journal(q,due,kind):
    # Reconstruct bytes directly from the host queue and observation model.
    body=bytearray(512)
    body[:8]=b'AX54TM01'
    pack_into('<BB2xI',body,8,kind,q-1,due)
    body[16:48]=sha256(DUE[0x3400:0x43e0]).digest()
    body[48:48+2*q]=bytes(map(int,l.RAW[:2*q]))
    actions=l.f.reference(l.RAW[:2*q],t.CASES[:q//2])[1]
    body[80:80+2*q-4]=actions[:-4].encode()
    for i,(line,protected) in enumerate(t.CASES[:q//2]):
        pack_into('<I24s',body,112+28*i,t.score(line,protected),line.encode())
    return t.seal(bytes(body))


def scheduled(q=2,due=TARGET,kinds=1,finished=False,partial=False):
    a,b=media(q,q if finished else q-1)
    for k in range(kinds):
        record=journal(q,due,k)
        b=t.put(b,32+q-2+k,record[:512] if partial and k==kinds-1 else record)
    return a,b


def equal(g,expected):
    for i,(actual,ref) in enumerate(zip(g.readback(),expected,strict=True)):
        if actual!=ref:
            j=next(j for j in range(len(ref)) if ref[j]!=actual[j])
            raise AssertionError((i,j,actual[j:j+10].hex(),ref[j:j+10].hex(),timer(g)))


def idle(g,files):
    assert timer(g)[4:]==(0,0)
    assert not any(g.read(l.f.BASE+256,192))
    equal(g,files)


def checked(g,q,due,when,kinds=1):
    wait(g,6,'RECORDED',120)  # host watchdog, not the guest admission window
    size=q*2
    data,frames,times=l.f.inspect(g)
    actions=l.f.reference(l.RAW[:size],t.CASES[:q//2])[1]
    assert data[192:224]==actions.encode().ljust(32,b'\0')
    assert data[4]==sum(c in '345' for c in actions)
    for i in (0,1):
        l.trace(frames[i],result=size)
        l.c.ok(times[i],6+i)
    arm,kind,saved,_,count,stamp=timer(g)
    assert (arm,kind,saved,count,stamp)==(0,kinds,due,int(bool(when)),when),timer(g)
    equal(g,scheduled(q,due,kinds,True))


def deadline(g):
    wait(g,21,'D save')
    g.key('d')
    wait(g,21,'A arm')
    arm,kind,due,now,count,stamp=timer(g)
    assert arm==count==stamp==0 and kind==1 and now<=due<=now+12
    return due


def real():
    # QEMU controls the time source. No wake, input, timer event or score
    # is injected by the test runner between arming and the result.
    with boot(media(0,0),wall=True) as g:
        t.ordinary(g,media(0,0),0)
        for i in range(2):
            t.submit(g,i)
            t.state(g,media(i+1,0)[0],i+1,t.CASES[0][0],
                    t.score(*t.CASES[0]) if i else None,published=bool(i))
        l.command(g,2,0)
        due=deadline(g)
        assert SAMPLE+12<=due<SAMPLE+90
        idle(g,scheduled(due=due))
        g.key('a')
        wait(g,18,'ARMED')
        checked(g,2,due,due)
        first=g.readback()
        print('live keyboard dispatch',due,timer(g))
    with boot(first,wall=True) as g:
        t.ordinary(g,first,2)
        g.key('o')
        wait(g,6,'RECORDED')
        g.type('adv')
        sleep(.12)
        idle(g,first)
    with boot(media(2,1),date='2027-12-31T23:59:58',wall=True) as g:
        pending(g,media(2,1))
        due=deadline(g)
        g.type('ap')
        wait(g,18,'PAUSED')
        # Wait for the guest RTC to advance past the latest permitted time.
        sleep(16.5)
        idle(g,scheduled(due=due))
        g.key('a')
        wait(g,6,'EXPIRED')
        idle(g,scheduled(due=due))
        print('ordinary clock paused through expiry',timer(g))
    # A different day boundary with a strictly checked start sample.
    with boot(media(2,1)) as g:
        pending(g,media(2,1))
        due=deadline(g)
        assert due==TARGET
        g.key('a')
        checked(g,2,due,due)
        print('icount leap-day rollover',timer(g))


def boundary():
    # Independent event-time oracle: represent the allowed set as datetime
    # values, not by testing a guest status or reading its deadline field.
    instant=START+timedelta(seconds=TARGET)
    allowed={instant+timedelta(seconds=i) for i in range(4)}
    counts=[0,0]
    for q in (2,16):
        for delta in (-1,0,1,2,3,4,90):
            now=TARGET+delta
            files=scheduled(q)
            with boot(files,fixed(now)) as g:
                pending(g,files,q)
                can_run=START+timedelta(seconds=now) in allowed
                wait(g,18,'PAUSED') if delta<=3 else wait(g,6,'EXPIRED')
                g.key('v')
                sleep(.06)
                idle(g,files)
                g.key('a')
                if can_run:
                    checked(g,q,TARGET,now)
                else:
                    if delta<0:
                        wait(g,18,'ARMED')
                        sleep(.2)
                        g.key('esc')
                        wait(g,15,'Finished')
                    else:
                        wait(g,6,'EXPIRED')
                    idle(g,files)
                counts[can_run]+=1
                print('offset',q//2,delta,'dispatch',timer(g)[4])
    assert counts==[6,8]


def stop(g,files,reason=''):
    rows=l.c.stop(g)
    assert reason in rows[6],rows[6:12]
    equal(g,files)
    assert timer(g)[4]==0
    g.type('adv')
    sleep(.04)
    assert rows==g.screen()
    equal(g,files)


def restart():
    before=media(2,1)
    with boot(before,fixed(SAMPLE)) as g:
        pending(g,before)
        assert deadline(g)==TARGET
        g.key('a')
        wait(g,18,'ARMED')
        sleep(.12)
        idle(g,scheduled())
        files=g.readback()
    with boot(files,fixed(TARGET)) as g:
        pending(g,files)
        wait(g,18,'PAUSED')
        g.type('vd')
        sleep(.15)
        idle(g,files)
        g.key('a')
        checked(g,2,TARGET,TARGET)
        done=g.readback()
    with boot(done,fixed(TARGET)) as g:
        t.ordinary(g,done,2)
        g.type('oavdc')
        wait(g,6,'RECORDED')
        idle(g,done)
    print('restart paused; explicit resume; replay read only')
    with boot(files,fixed(TARGET-1)) as g:
        pending(g,files)
        g.type('ac')
        wait(g,21,'Cancelled.')
        cancelled=g.readback()
        idle(g,scheduled(kinds=2))
    with boot(cancelled,fixed(TARGET)) as g:
        pending(g,cancelled)
        wait(g,21,'Cancelled.')
        g.type('da')
        sleep(.10)
        idle(g,cancelled)
        g.key('v')
        checked(g,2,TARGET,0,2)
    with boot(files,fixed(TARGET+4)) as g:
        pending(g,files)
        wait(g,6,'EXPIRED')
        g.type('av')
        sleep(.10)
        idle(g,files)
        g.key('c')
        wait(g,21,'Cancelled.')
        g.key('v')
        checked(g,2,TARGET,0,2)
    print('cancelled and expired timers required manual review')
    for k in (1,2):
        for partial in (True,False):
            orig=before if k==1 else files
            after=scheduled(kinds=k,partial=partial)
            flag='TEST_PAY54' if partial else 'TEST_SEAL54'
            with boot(orig,fixed(SAMPLE,flag)) as g:
                pending(g,orig)
                wait(g,21,'D save' if k==1 else 'A arm')
                g.key('d' if k==1 else 'c')
                stop(g,after,'Schedule')
                saved=g.readback()
            with boot(saved,fixed(TARGET)) as g:
                t.ordinary(g,saved,2)
                g.key('o')
                if partial:
                    stop(g,saved,'Schedule')
                else:
                    wait(g,21,'A arm' if k==1 else 'Cancelled.')
                    idle(g,saved)
            print('write stop',k,flag,'refused partial' if partial else 'recovered without grant')


def controls():
    before=media(2,1)
    files=scheduled()
    for label,body in [('wrong marker',route.expected(2,1)),('wrong serial',before)]:
        with boot(body,old=label=='wrong serial') as g:
            stop(g,body)
            print(label,'refused')
    for offset in (0,8,9,12,34,48,117,511,512,1023):
        data=bytearray(files[1])
        data[65*512+offset]^=1
        if offset<512 and offset!=12:  # restore the complement, but not the semantics
            data[66*512+offset]^=1
        bad=(files[0],bytes(data))
        with boot(bad,fixed(TARGET)) as g:
            t.ordinary(g,bad,2)
            g.key('o')
            stop(g,bad,'Schedule')
        print('bad schedule offset',offset,'refused')
    with boot(files,fixed(TARGET-1)) as g:
        pending(g,files)
        wait(g,18,'PAUSED')
        other=scheduled(due=TARGET+1)
        g.call('stop')
        assert g.receipt.parent==g.root
        with g.receipt.open('r+b') as handle:
            handle.seek(65*512)
            assert handle.write(other[1][65*512:67*512])==1024
        g.call('cont')
        g.key('a')
        stop(g,other,'Schedule')
    print('changed schedule refused')
    for blob in (image('TEST_BAD_BCD54'),fixed(SAMPLE-1)):
        with boot(files,blob) as g:
            t.ordinary(g,files,2)
            g.key('o')
            stop(g,files,'RTC')
    for at in (TARGET-1,TARGET+4):
        with boot(files,fixed(TARGET,'TEST_ADMIT54='+str(at))) as g:
            pending(g,files)
            wait(g,18,'PAUSED')
            g.key('a')
            if at<TARGET:
                stop(g,files,'RTC')
            else:
                wait(g,6,'EXPIRED')
                idle(g,files)
    print('malformed, before creation, backward and last-moment expiry refused')
    for flag in ('TEST_FLOW_SPIN=6','TEST_FLOW_PRIVATE=7','TEST_FLOW_BOTH=51'):
        with boot(files,fixed(TARGET,flag)) as g:
            pending(g,files)
            wait(g,18,'PAUSED')
            g.key('a')
            result=l.c.stop(g)
            assert timer(g)[4:]==(1,TARGET) and result[6].startswith('STOPPED'),result[6:11]
            equal(g,files)
            assert not any(g.read(l.f.BASE+3,5))
            print('worker stopped',flag)
    with boot(files,fixed(TARGET+1)) as g:
        pending(g,files)
        wait(g,18,'PAUSED')
        idle(g,files)
        g.key('a')
        checked(g,2,TARGET,TARGET+1)



def integrated():
    global N
    k=route.k
    with boot(media(0,0),wall=True) as g:
        t.ordinary(g,media(0,0),0)
        for q in range(2,17,2):
            for i in (q-2,q-1):
                t.submit(g,i)
                line,use=t.CASES[i//2]
                t.state(g,media(i+1,q-2)[0],i+1,line,t.score(line,use) if i%2 else None,
                        published=bool(i%2))
                equal(g,media(i+1,q-2))
            l.command(g,q,q-2)
            wait(g,21,'D save')
            if q==16:
                due=deadline(g)
                idle(g,scheduled(q,due))
                g.key('a')
                wait(g,18,'ARMED')
                checked(g,q,due,due)
                final=scheduled(q,due,finished=True)
            else:
                g.key('v')
                checked(g,q,0,0,0)
                final=media(q,q)
            w.quiet(g)
            l.f.reset(g,final)
            print('round',q//2,'timer dispatches',timer(g)[4])
        g.key('f2')
        w.status(g,'IDLE',0)
        assert g.read(w.BASE+1152,272)==b''.join(w.NOTICES)
        w.quiet(g)
        a,b=final
        with k.boot(k.pair(0)) as r:
            k.idle(r,0)
            for i,body in enumerate(w.NOTICES):
                packet=w.request(g,i)
                w.offer(r,i,packet)
                g.uart.sendall(k.reply(r,i,packet))
                w.status(g,'ACKNOWLEDGED',i+1)
                a=t.put(a,32+i,w.record(w.SEND,body))
                equal(g,(a,b))
            assert r.readback()==k.pair(17)
            g.key('t')
            w.status(g,'COMPLETE',17)
            w.quiet(g)
            equal(g,(a,b))
            assert timer(g)[4:]==(1,due)
            print('17 confirmed; no automatic send',timer(g))
        N+=1


if __name__=='__main__':
    groups={'real':real,'boundary':boundary,'restart':restart,'controls':controls,'integrated':integrated}
    for name in sys.argv[1:] or groups:
        old=N
        groups[name]()
        assert Path('build/due.img').read_bytes()==DUE
        print(name,N-old,'boots passed')
    print('total',N,sha256(DUE).hexdigest())
