"""Operator keyboard and untrusted serial batches use separate emulator paths."""
from hashlib import sha256
import json
from pathlib import Path
import socket
from struct import unpack

from stream_test import (Disk, request, record, pair, change, SERIAL as LEGACY,
                         EMPTY as OLD, PROOF_HASHES, collect, schedule, score, ACTIONS)

SERIAL = 'AXIOM34-TEST-0000001'
MARK = b'AXIOM34 DISPOSABLE QEMU ONLY'.ljust(512,b'\0')
BLANK = MARK + bytes(6*512) + b'\xa5'*(1048576-7*512)
LEFT = b'AX34RUN5'*64
RIGHT = b'AX34RUN6'*64
PROMPT = 'CONTROL P=PAUSE R=RESUME C=CHECK'


def state(media, on, first_only=False):
    first = LEFT if on else bytes(512)
    second = media[3072:3584] if first_only else RIGHT if on else bytes(512)
    return media[:2560]+first+second+media[3584:]


def keys(path, events):
    # Private local QMP. Send make and break codes on the emulated keyboard,
    # not text to COM1. The guest cannot open this management endpoint.
    with socket.socket(socket.AF_UNIX) as s:
        s.settimeout(3)
        s.connect(str(path))
        with s.makefile('rwb',buffering=0) as f:
            assert 'QMP' in json.loads(f.readline())
            def call(cmd,**args):
                s.sendall(json.dumps(dict(execute=cmd,arguments=args)).encode()+b'\n')
                while True:
                    reply = json.loads(f.readline())
                    if 'event' not in reply:
                        assert 'return' in reply,reply
                        return
            call('qmp_capabilities')
            call('input-send-event',events=[
                dict(type='key',data=dict(down=down,key=dict(type='qcode',data=k)))
                for k in events for down in (True,False)])


class Operator(Disk):
    def attach(self,root,cmd):
        super().attach(root,cmd)
        self.keyboard = root/'keyboard'
        cmd.extend(['-qmp',f'unix:{self.keyboard},server=on,wait=off'])
        self.prompt = self.confirmed = False

    def drive(self,pipe,data):
        if not self.prompt and (PROMPT+'\r\n').encode() in data:
            self.prompt = True
            if self.early:
                assert pipe.write(self.early)==len(self.early)
                pipe.flush()
            if self.command:
                keys(self.keyboard,self.command)
        if not self.confirmed and b'CONFIRM Y\r\n' in data:
            self.confirmed = True
            if self.confirm:
                keys(self.keyboard,self.confirm)
        if self.kind and data.endswith(b'OBS READY\r\n'):
            super().drive(pipe,data)

    def verify(self,lines,field,mem):
        assert self.prompt == (not self.offline),lines
        assert self.confirmed == self.expect_confirmation,lines
        extras = [] if self.offline else [PROMPT]
        if self.confirmed:
            extras.append('CONFIRM Y')
        assert lines[4:4+len(extras)]==extras,lines
        if self.kind:
            assert self.prompt and not self.confirmed
            super().verify(lines[:4]+lines[4+len(extras):],field,mem)
            if self.control=='GATE_IO':
                assert unpack('<2Q',mem(0x100380,16))==(13,0)
            return
        assert not self.sent and lines[4:]==extras+['HALT '+self.halt],lines
        assert field('RSP')==0x20000 and field('CR0')&8
        for addr,size in [(0x110000,4096),(0x112000,4096),(0x100300,256),
                          (0x100500,1480),(0x100b00,216),(0xda68,1)]:
            assert mem(addr,size)==bytes(size),(hex(addr),lines)
        if self.write_sector:
            stage = 4 if self.control=='BUSY' else 6
            assert mem(0xda50,2)==bytes((stage,self.write_sector))
        else:
            assert mem(0xda50,2)==bytes(2)


def run(session, original, only_checks):
    assert MARK in original and SERIAL.encode() in original
    for worker in ['observed','witness']:
        assert original.count(Path(f'build/{worker}.bin').read_bytes())==1

    def boot(name,media,command='c',confirm='',halt='PAUSED',expected=None,
             control=None,serial=SERIAL,offline=False,early=b'',prompt2=False,
             sector=0,msg=None,kind=None,gen=0,count=0):
        cut = control in ('CUT1','CUT2','CUT3','GATE_CUT1','GATE_CUT2')
        d = Operator(media,msg,kind,gen,count,serial,cut)
        d.witness,d.control = True,control
        d.command,d.confirm,d.halt = command,confirm,halt
        d.early,d.expect_confirmation,d.offline,d.write_sector = early,prompt2,offline,sector
        session(name,disk=d,inject=control)
        assert d.after==(media if expected is None else expected),name
        return d

    def resume(name,media):
        return boot(name,media,'r','y','RESUMED',state(media,True),prompt2=True,sector=6).after

    def pause(name,media):
        return boot(name,media,'p',expected=state(media,False),sector=6).after

    def append(name,media,key,gen,rows,actions,base,control=None,command='c'):
        cut = int(control[-1]) if control else 0
        target = pair(media,gen+1,None,cut,record(key,gen+1,rows,actions))
        d = boot(name,media,command=command,control=control,expected=target,
                 msg=request(key,base,rows[base:]),kind='ACTIONS',gen=gen,count=len(rows))
        if not cut:
            assert d.full==actions and d.reply==actions[base:]
        return d

    def receipt(name,media,key,gen,rows,actions,base,end):
        d = boot(name,media,kind='RECEIPT',gen=gen,count=len(rows),
                 msg=request(key,base,rows[base:end]))
        assert d.full==actions and d.reply==actions[base:end]
        return d

    boot('new-media',BLANK)
    active = resume('enable',BLANK)
    rows = [(0,1,1),(0,2,2),(0,3,0),(0,4,1),(0,5,3),(0,1,1)]
    codes = b'302451'
    one = append('start',active,34,0,rows[:2],codes[:2],0).after
    stopped = pause('pause',one)
    boot('still-paused',stopped)
    assert resume('resume',stopped)==one
    two = append('backlog',one,34,1,rows,codes,2).after
    receipt('retry',two,34,2,rows,codes,2,6)

    # Use the actual timeout path, not just the C shortcut. COM1 bytes,
    # even an exact replay or staged command, cannot answer the keyboard.
    pending = request(34,2,rows[2:])
    boot('restart-no-key',stopped,command='',early=pending)
    boot('serial-resume',stopped,command='',early=b'ry\r\n')
    boot('blocked-receipt',stopped,early=request(34,0,rows[:2]))
    boot('bad-key',stopped,'y',halt='CONTROL')
    boot('wrong-confirm',stopped,'r','n','CONTROL',prompt2=True)
    boot('serial-confirm-only',stopped,'r','','CONTROL',early=b'y',prompt2=True)
    boot('prequeued-confirm',stopped,'ry',halt='CONTROL')
    boot('redundant-resume',one,'r',halt='CONTROL')
    assert append('enabled-no-key',one,34,1,rows,codes,2,command='').after==two

    # No control success until the driver has flushed and read both sectors.
    for mode,source,dest in [('p',one,stopped),('r',stopped,one)]:
        enable = mode=='r'
        for issue in ('GATE_CUT1','GATE_CUT2','BAD_READBACK','BUSY'):
            name = f'{mode}-{issue}'
            last = issue=='GATE_CUT2'
            half = state(source,enable,first_only=True)
            d = boot(name,source,mode,'y' if enable else '',
                     'CUT' if issue.startswith('GATE') else 'CONTROL',
                     dest if last else half,control=issue,prompt2=enable,
                     sector=6 if last else 5)
            if last and enable:
                receipt(name+'-restart',d.after,34,1,rows[:2],codes[:2],0,2)
            elif last:
                boot(name+'-restart',d.after)
            else:
                boot(name+'-restart',d.after,halt='LOCKED')
                boot(name+'-no-resume',d.after,'r',halt='LOCKED')
                assert pause(name+'-repair',d.after)==stopped
    print('two control cuts per direction; six mixed states required pause repair',flush=True)

    for m in (2560,3071,3072,3583):
        boot(f'changed-{m}',change(one,m),halt='LOCKED')
    swapped = one[:2560]+RIGHT+LEFT+one[3584:]
    boot('swapped',swapped,halt='LOCKED')
    for name,media,serial in [('absent',None,SERIAL),('wrong-size',one[:-512],SERIAL),
                              ('wrong-marker',change(one,511),SERIAL),
                              ('older-serial',one,LEGACY),('older-marker',OLD,SERIAL)]:
        boot(name,media,halt='CONTROL',serial=serial,offline=True)
    for fault in ('OBS_SPIN','WIT_FAULT','GATE_IO','WIT_LAST','ARM_B'):
        boot('worker-'+fault,one,msg=pending,kind='stop',control=fault,gen=1)
    boot('serial-is-not-control',one,msg=b'ry\r\n!!',kind='stop',gen=1)
    assert pause('stop-after-failures',one)==stopped

    for i in (1,2,3):
        cut = append(f'append-cut-{i}',one,34,1,rows,codes,2,'CUT'+str(i))
        paused = pause(f'pause-after-cut-{i}',cut.after)
        boot(f'pending-{i}',paused,early=pending)
        restored = resume(f'resume-after-cut-{i}',paused)
        if i==3:
            verified = receipt('lost-ack',restored,34,2,rows,codes,2,6)
        else:
            verified = append(f'recover-append-{i}',restored,34,1,rows,codes,2)
        assert verified.after==two
    print('backlog cuts: two completed appends, one read-only reconciliation',flush=True)
    if only_checks:
        return

    for identity,(seed,expected_hash) in enumerate(PROOF_HASHES.items(),1):
        cases = schedule(seed)
        data = collect(cases)
        expected = bytes(ord('1') if c.replay else ord('2') if c.action=='gap' else
                         {None:48,'open':51,'escalate':52,'recover':53}[c.expected] for c in cases)
        assert sha256(expected+b'1'*200).hexdigest()==expected_hash
        media = resume(f'{seed}-enable',BLANK)
        received = bytearray()
        pending_rows = list(data)
        for gen,end in enumerate((17,49,88,100,131,167,200)):
            start = len(received)
            if start==88:
                held = pause(f'{seed}-pause',media)
                waiting = request(identity,start,pending_rows[:end-start])
                for j,msg in enumerate((waiting,request(identity,0,data[:17]),waiting)):
                    check = boot(f'{seed}-hold-{j}',held,early=msg)
                    held = check.after
                assert len(pending_rows)==112 and resume(f'{seed}-resume',held)==media
            # Only the outstanding suffix is sent. Keep it on the host until
            # both committed output and a read-only check agree.
            assert pending_rows==data[start:]
            batch = append(f'{seed}-append-{end}',media,identity,gen,data[:end],
                           expected[:end],start)
            media = batch.after
            retry = receipt(f'{seed}-retry-{end}',media,identity,gen+1,data[:end],
                            expected[:end],start,end)
            assert batch.reply==retry.reply and len(batch.reply)==end-start
            received.extend(batch.reply)
            del pending_rows[:end-start]
        assert not pending_rows and bytes(received)==expected
        actual = [ACTIONS.get(a) for a in received]
        summary = score(cases,actual,0)
        assert summary['matched']==80 and sum(summary.values())==80
        receipt(f'{seed}-all',media,identity,7,data,expected,0,200)
        assert media[2560:]==active[2560:]
        print(seed,'200 matched; 80 notices;',sum(bool(a) for a in actual[88:]),
              'after resume; 8 read-only receipts; SHA256',sha256(media).hexdigest(),flush=True)
