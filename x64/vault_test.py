"""Only synthesize raw files inside the VM harness's temporary directory."""
import struct
from rule_test import Probe, SINGLE, DOUBLE

SERIAL = 'AXIOM11-TEST-0000001'
MARK = b'AXIOM11 DISPOSABLE QEMU ONLY'.ljust(512,b'\0')
EMPTY = MARK + bytes(4*512) + b'\xa5'*(1048576-5*512)
LIVE = 0x10002
BASE = 1
STAGED = 0x201


def record(gen,choice):
    data = bytearray(512)
    struct.pack_into('<8sQI',data,0,b'AX11TAB1',gen,choice)
    data[32:83] = SINGLE
    if choice == LIVE:
        data[96:147] = DOUBLE
    return bytes(data)


def pair(media,gen,choice,cut=0,raw=None):
    start = 512 if gen & 1 else 1536
    data = raw or record(gen,choice)
    out = bytearray(media)
    if cut != 1:
        out[start:start+512] = data
    seal = bytes(512) if cut in (1,2) else bytes(255-i for i in data)
    out[start+512:start+1024] = seal
    return bytes(out)


def change(data,pos):
    return data[:pos]+bytes([data[pos]^1])+data[pos+1:]


class Disk:
    def __init__(self,media,gen,role,commands='',serial=SERIAL,cut=0,deny=False,io_error=False):
        self.media,self.gen,self.role = media,gen,role
        self.serial,self.cut = serial,cut
        self.initial = gen
        self.expected = media
        self.commands = []
        self.replies = []
        self.sent = 0
        self.io_error = io_error
        if io_error:
            self.expected = pair(media,gen+1,BASE,cut=1)
        for command in ['S00','Q34',*commands.split()]:
            self.commands.append(command)
            result,answer = 'OK',0
            if command=='A02':
                assert self.role==STAGED
                self.role = LIVE
            elif command=='R02':
                assert self.role==LIVE
                self.role = BASE
            elif command=='C00':
                if deny or gen is None:
                    result = 'NO'
                else:
                    self.gen += 1
                    self.expected = pair(self.expected,self.gen,LIVE if self.role==LIVE else BASE,cut)
                    if cut:
                        break
            elif command.startswith('Q'):
                result,answer = 'Y',int(command[1:])*(self.role & 255)
            elif command!='S00':
                result = 'NO'
            digits = {STAGED:'120',BASE:'100',LIVE:'201'}[self.role]
            self.replies.append(f'{result} {digits} {answer:03}')
        if not cut:
            self.commands.append('X00')

    def attach(self,root,cmd):
        self.path = root/'disposable.raw'
        if self.media is not None:
            with self.path.open('xb') as f:
                f.write(self.media)
            assert self.serial in (SERIAL,'WRONG')
            cmd.extend(['-drive',f'file={self.path},format=raw,if=none,id=lab,cache=writethrough',
                        '-device',f'ide-hd,drive=lab,bus=ide.0,unit=0,serial={self.serial}'])

    def drive(self,pipe,data):
        _,tag,body = data.partition(b'CONTROL\r\n')
        if not tag or self.sent==len(self.commands) or (body and not body.endswith(b'\r\n')):
            return
        replies = body.decode().splitlines()
        assert replies==self.replies[:len(replies)], (data[-440:],self.replies)
        if self.sent==len(replies):
            pipe.write((self.commands[self.sent]+'\n').encode())
            pipe.flush()
            self.sent+=1

    def verify(self,lines,field,mem):
        assert self.sent==len(self.commands)
        i = lines.index('CONTROL')
        wanted = 'OFFLINE' if self.initial is None else f'GEN={self.initial:016X}'
        assert lines[i-2]=='RECOVERY '+wanted,lines
        assert lines[i+1:-1]==self.replies
        assert lines[-1]==('HALT CUT' if self.cut else 'KERNEL READY64')
        assert mem(0x100700,4)==struct.pack('<I',self.role)
        assert mem(0x110000,4096)==mem(0x112000,4096)==bytes(4096)
        gen = self.initial if self.cut else self.gen
        assert mem(0xda00,8)==struct.pack('<Q',gen or 0)
        assert mem(0xda10,1)==bytes([int(self.initial is not None and not self.io_error)])
        if not self.cut:
            assert field('RSP')==0x20000

    def compare(self):
        self.actual = None if self.media is None else self.path.read_bytes()
        assert self.actual==self.expected, 'unexpected media bytes'


def run(session):
    def boot(name,media,gen,role,commands='',inject=None,probe=None,**kwargs):
        disk = Disk(media,gen,role,commands,**kwargs)
        session(name,inject=inject,probe=probe,disk=disk)
        return disk.actual

    one = boot('save-base',EMPTY,0,STAGED,'C00')
    two = boot('activate',one,1,STAGED,'A02 Q34 C00')
    three = boot('restore-revert',two,2,LIVE,'Q50 R02 Q34 C00')
    boot('restore-base',three,3,STAGED,'Q50')
    boot('no-implicit-save',two,2,LIVE,'R02 Q34')
    boot('bad-command',two,2,LIVE,'C01 c00 C000')
    for n in (1,2,3):
        changed = boot(f'interrupt-{n}',two,2,LIVE,'R02 C00',inject=f'CUT{n}',cut=n)
        boot(f'restart-{n}',changed,3 if n==3 else 2,STAGED if n==3 else LIVE)
    boot('missing',None,None,STAGED,'C00')
    boot('marker',change(EMPTY,511),None,STAGED,'C00')
    boot('serial',EMPTY,None,STAGED,'C00',serial='WRONG')
    boot('size',EMPTY+bytes(512),None,STAGED,'C00')
    for pos in (0,8,16,82,146,511,512,1023):
        boot(f'damage-{pos}',change(two,1536+pos),1,STAGED)
    for pos in (0,16,20,32,82,96,146,511):
        raw = change(record(2,LIVE),pos)
        boot(f'resealed-{pos}',pair(one,2,LIVE,raw=raw),1,STAGED)
    boot('both-invalid',change(change(two,512),1536),0,STAGED)
    boot('wrong-slot',pair(one,2,LIVE,raw=record(3,LIVE)),1,STAGED)
    boot('zero-generation',pair(one,2,LIVE,raw=record(0,LIVE)),1,STAGED)
    top = (1<<64)-1
    boot('no-wrap',pair(EMPTY,top,LIVE),top,LIVE,'C00',deny=True)
    boot('review-failure',two,1,BASE,inject='REVIEW_VETO')
    boot('receiver-failure',two,1,BASE,inject='SECOND_FAULT')
    boot('invalid-rule',two,1,BASE,probe=Probe('(+ x)'))
    boot('different-contract',two,1,BASE,probe=Probe('x',SINGLE))
    boot('bad-live-save',one,1,STAGED,'A02 C00',inject='LIVE_DAMAGE',deny=True)

    # Host-composed torn images, not a claim about physical write timing.
    cleared = pair(two,3,BASE,cut=1)
    written = pair(two,3,BASE,cut=2)
    for offset in (1,17,255,511):
        edge = 512+offset
        torn = written[:edge]+cleared[edge:]
        boot(f'torn-data-{offset}',torn,2,LIVE)
        edge = 1024+offset
        torn = three[:edge]+written[edge:]
        boot(f'torn-seal-{offset}',torn,2,LIVE)
    failed = boot('bad-readback',two,2,LIVE,'R02 C00 C00',inject='BAD_READBACK',
                  deny=True,io_error=True)
    boot('restart-after-error',failed,2,LIVE)
    boot('wrong-media-with-records',change(two,0),None,STAGED,'C00')
    boot('equivalent-rule',two,2,LIVE,probe=Probe('(+ x x)'))
    repeated = boot('multi-save',EMPTY,0,STAGED,'C00 A02 C00 C00 R02 C00')
    boot('multi-restore',repeated,4,STAGED)
