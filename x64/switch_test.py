"""Serial protocol and supervisor evidence checks for volatile activation."""
import struct
from rule_test import Probe, SINGLE, DOUBLE

NO_STAGE = {'syntax','last','single','REVIEW_HANG','REVIEW_VETO','PARTIAL',
            'LATE_REVOKE','SWAP','HANG','CONTROL_WRITE','SECOND_FAULT','BOTH'}
CANCEL = {'DAMAGED','OLD_VERSION','LOST_RECEIPT','CHANGED_TRIAL'}


def run(session):
    session('sweep')
    session('active', cpu='max', memory=128)
    session('pending', memory=8)
    session('malformed')
    session('split')
    session('equivalent', probe=Probe('(+ x x)'))
    session('single', probe=Probe('x',SINGLE))
    session('syntax', probe=Probe('(+ x)'))
    session('last', probe=Probe(contract=DOUBLE[:-1]+b'c'))
    for kind in sorted((NO_STAGE - {'syntax','last','single'}) | CANCEL |
                       {'LIVE_DAMAGE','PRIOR_DAMAGE'}):
        session(kind, inject=kind)
    session('fresh')


class Dialogue:
    def __init__(self, case):
        self.case = case
        self.commands = []
        self.replies = []
        self.sent = 0
        self.roles = '100' if case in NO_STAGE else '120'
        self.queries = self.changes = self.denials = 0
        self.add('S00','OK')
        if case == 'malformed':
            for text in ('','A','A2','A02x','AA02','R02A02','Q51','Q99',
                         'Q-1','Q0:', 'A02\r','a02','\x00A02','x'*80+'A02'):
                self.add(text,'NO')
        full = range(51) if case == 'sweep' else [0,34,50]
        for x in full:
            self.query(x)
        self.add('R02','NO')
        self.add('A01','NO')
        self.add('A03','NO')
        if case not in ('pending','fresh'):
            if case in NO_STAGE or case in CANCEL:
                self.roles = '100'
                self.add('A02','NO')
            else:
                self.roles = '201'
                self.changes += 1
                self.add('A02','OK')
            self.add('A02','NO')
            self.add('R01','NO')
            if case == 'LIVE_DAMAGE':
                self.roles = '100'
                self.changes += 1
            for x in full:
                self.query(x)
            if case != 'active':
                if self.roles == '201' and case != 'PRIOR_DAMAGE':
                    self.roles = '100'
                    self.changes += 1
                    self.add('R02','OK')
                else:
                    self.add('R02','NO')
                self.add('R02','NO')
                self.add('A02','NO')
                for x in full:
                    self.query(x)
        self.add('S00','OK')
        self.commands.append(b'X00\n')

    def query(self,x):
        self.add(f'Q{x:02}','Y',int(self.roles[0])*x)
        self.queries += 1

    def add(self,command,result,answer=0):
        self.denials += int(result=='NO')
        self.commands.append((command+'\n').encode())
        self.replies.append(f'{result} {self.roles} {answer:03}')

    def drive(self,pipe,data):
        _, marker, body = data.partition(b'CONTROL\r\n')
        if not marker or self.sent == len(self.commands) or (body and not body.endswith(b'\r\n')):
            return
        lines = body.decode('ascii').splitlines()
        assert lines == self.replies[:len(lines)], (self.case,lines[-1:],self.replies[len(lines)-1:len(lines)])
        if len(lines) == self.sent:
            command = self.commands[self.sent]
            if self.case == 'split' and command == b'A02\n':
                # Delay the end-of-line marker. The next byte makes this
                # a malformed request, not a valid prefix followed by junk.
                import time
                pipe.write(b'A02')
                pipe.flush()
                time.sleep(.025)
                pipe.write(b'!\n')
                pipe.flush()
                self.replies.insert(self.sent,'NO 120 000')
                self.commands.insert(self.sent,b'A02!\n')
                self.denials += 1
                self.case = 'split-done'
            else:
                pipe.write(command)
                pipe.flush()
            self.sent += 1

    def verify(self,lines,field,mem):
        assert self.sent == len(self.commands)
        assert lines[lines.index('CONTROL')+1:] == self.replies+['KERNEL READY64']
        assert field('RSP') == 0x20000 and field('CR0') & 8
        assert mem(0x110000,4096) == mem(0x112000,4096) == bytes(4096)
        assert mem(0x100000,8) == struct.pack('<Q',0x4158494f4d363421)
        assert mem(0x100700,8) == bytes(map(int,self.roles))+bytes(5)
        assert struct.unpack('<3Q',mem(0x100708,24)) == (self.queries,self.changes,self.denials)
        assert mem(0x100740,51) == (SINGLE[:-1]+b'3' if self.case=='PRIOR_DAMAGE' else SINGLE)
        table = bytes(51) if self.case in NO_STAGE else DOUBLE
        if self.case in ('LIVE_DAMAGE','DAMAGED'):
            table = DOUBLE[:-1]+b'c'
        assert mem(0x100780,51) == table
        # Deny activation if the shadow receiver failed, even after an
        # approved transfer. The transfer itself is NOT an activation.
        delivered = self.case not in NO_STAGE or self.case in ('SECOND_FAULT','BOTH')
        audit = struct.unpack('<14Q',mem(0x100400,112))
        assert (audit[2],audit[3],audit[5],audit[10],audit[11],audit[12]) == (
            2,0,0,int(delivered),68 if delivered else 21,3)
        receiver = struct.unpack('<16Q',mem(0x100380,128))
        assert receiver[15] == audit[11]
        assert receiver[0] == {'SECOND_FAULT':6,'BOTH':40}.get(self.case,32)
        if receiver[0] == 32:
            assert receiver[7] == 2*audit[11]+int(self.case=='CHANGED_TRIAL')
        if delivered:
            assert struct.unpack('<Q',mem(0x100638,8))[0] == 2
            assert struct.unpack('<Q',mem(0x100690,8))[0] == (1 if self.case=='OLD_VERSION' else 2)
        if self.case == 'CONTROL_WRITE':
            assert struct.unpack('<2Q',mem(0x100600,16)) == (14,7)
            assert field('CR2') == 0x100700
