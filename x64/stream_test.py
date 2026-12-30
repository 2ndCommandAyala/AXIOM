"""Seed 31: supply only new triples. Compare serial replies and the entire disk."""
from hashlib import sha256
from pathlib import Path
from struct import pack, unpack

from observed_test import ACTIONS, Exchange, collect, schedule, score
from vault_test import change, pair

SERIAL = 'AXIOM31-TEST-0000001'
MARK = b'AXIOM31 DISPOSABLE QEMU ONLY'.ljust(512, b'\0')
EMPTY = MARK + bytes(4*512) + b'\xa5' * (1048576-5*512)
PROOF_HASHES = {
    3499638060:'1b2155c84829aa9fc54eae472c8e7da4f8fe85e5fcbf9099b231aba8caa8a560',
    4174687340:'da477e25e92b7dadc6d59428ef813f8828684ce2e2c03502f17971de035b5804'
}


def request(key, start, rows):
    data = pack('<4sHIH', b'AX31', len(rows), key, start)
    data += b''.join(bytes(row) for row in rows)
    return data + bytes([sum(data) % 256, 10])


def record(key, gen, rows, actions):
    assert 1 <= gen <= len(rows) == len(actions) <= 200
    data = bytearray(pack('<8sQII', b'AX31SEQ1', gen, len(rows), key))
    for (job,seq,outcome),code in zip(rows,actions,strict=True):
        data.extend((job*32+seq-1, outcome*16+code-48))
    return bytes(data).ljust(512,b'\0')


class Disk(Exchange):
    def __init__(self, media, message, kind, generation, count, serial, cut):
        super().__init__(message)
        self.media, self.kind, self.serial = media, kind, serial
        self.generation, self.count, self.cut = generation, count, cut

    def attach(self, root, cmd):
        if self.media is None:
            return
        assert self.serial in (SERIAL,'AXIOM29-TEST-0000001','AXIOM34-TEST-0000001')
        self.path = root/'stream.raw'
        with self.path.open('xb') as f:
            f.write(self.media)
        cmd.extend(['-drive', f'file={self.path},format=raw,if=none,id=stream,cache=writethrough',
                    '-device', f'ide-hd,drive=stream,bus=ide.0,unit=0,serial={self.serial}'])

    def compare(self):
        self.after = self.path.read_bytes() if self.media is not None else None

    def verify(self, lines, field, mem):
        assert self.sent and lines[4] == 'OBS READY'
        assert field('RSP') == 0x20000 and field('CR0') & 8
        assert mem(0x110000,4096) == mem(0x112000,4096) == bytes(4096)
        assert mem(0x100000,8) == pack('<Q',0x4158494f4d363421)
        current = mem(0x100200,1)[0]
        if not self.witness:
            assert current == 0
        elif self.kind != 'stop':
            assert current == 1
        else:
            assert current in (0,1)
        diagnostic = mem(0xda50,8)
        if self.kind in ('BUSY','BAD_READBACK'):
            sector = 2 if self.generation == 2 else 4
            if self.kind == 'BUSY':
                assert diagnostic == bytes([4,sector,0x80,0,0,0,0,0]), diagnostic
            else:
                assert diagnostic[:2] == bytes([6,sector]), diagnostic
            assert mem(0xda00,8) == pack('<Q',self.generation)
        if self.kind in ('stop','BUSY','BAD_READBACK'):
            assert lines[-1]=='HALT TASK' and not any(
                line.startswith(('ACTIONS ', 'RECEIPT ')) for line in lines), lines
            assert mem(0xda68,1)==b'\0' and mem(0x100500,1480)==bytes(1480)
            if self.witness:
                assert mem(0x100b00,216) == bytes(216)
                if self.kind == 'stop':
                    assert diagnostic[:2] == bytes(2), (self.control,diagnostic)
                if self.control in ('WIT_PRIVATE','WIT_ARCHIVE','WIT_SPIN','WIT_FAULT'):
                    v,err = unpack('<2Q',mem(0x100380,16))
                    if self.control in ('WIT_PRIVATE','WIT_ARCHIVE'):
                        address = 0x100a00 if self.control == 'WIT_PRIVATE' else 0xdb00
                        assert (v,err,field('CR2')) == (14,5,address)
                    else:
                        assert (v,err) == (40 if self.control=='WIT_SPIN' else 6, 0)
                if self.control in ('WIT_HANDOFF','ARM_B'):
                    assert current == 1 and mem(0x100380,128) == bytes(128)
                if self.control in ('OBS_VALID','NEW_LAST','MIDDLE_ACTION','FALSE_RECOVER',
                                    'WIT_LAST','PACK_ACTION','PACK_INPUT','PACK_COUNT','POST_COMPARE'):
                    assert current == 1
                    assert all(mem(addr,8)==pack('<Q',32) for addr in (0x100300,0x100380))
                    assert lines[6] == lines[7] == 'USER FRAME VECTOR=0000000000000020 ERROR=0000000000000000'

            return
        assert lines[5] == f'RECOVERY GEN={self.generation:016X}', lines[:7]
        assert lines[6] == 'USER FRAME VECTOR=0000000000000020 ERROR=0000000000000000'
        frame = unpack('<16Q',mem(0x100300,128))
        assert frame[0:2] == (32,0) and frame[3] == 0x33 and frame[6] == 0x3b
        assert frame[4]&0x3200 == 0x200 and frame[5] == 0x113000
        assert frame[7] == self.count
        assert frame[8:10] == (0x110005,(1<<63)|0x112007)
        assert mem(0x100500,len(self.message)-2) == self.message[:-2]
        if self.witness:
            assert lines[7] == lines[6]
            review = unpack('<16Q',mem(0x100380,128))
            assert (review[0:2],review[3],review[4]&0x3200,review[5:10]) == (
                (32,0),0x33,0x200,(0x113000,0x3b,self.count,0x110005,(1<<63)|0x112007))
            assert mem(0x100bd0,1) == b'\1'
            assert mem(0x100b00,self.count) == mem(0x100a00,self.count)
            lines = lines[:7]+lines[8:]
        if self.cut:
            assert lines[-1] == 'HALT CUT' and len(lines)==8, lines
            assert mem(0xda68,1)==b'\0'
            return
        assert lines[-1]=='KERNEL READY64' and len(lines)==9, (lines[:8],diagnostic.hex())
        assert mem(0xda68,1)==b'\1'
        assert mem(0xda00,8)==pack('<Q',self.generation+int(self.kind=='ACTIONS'))
        assert mem(0xda08,4)==pack('<I',self.count)
        label,actions = lines[7].split()
        assert label == self.kind
        self.reply = actions.encode('ascii')
        n,_,base = unpack('<HIH',self.message[4:12])
        assert len(self.reply)==n and set(self.reply)<=set(b'012345')
        assert mem(0x100a00+base,n)==self.reply
        self.full = mem(0x100a00,self.count)


def run(session, original, only_checks, witness=False):
    if witness:
        assert original.count(Path('build/witness.bin').read_bytes()) == 1
        assert Path('build/observed.bin').read_bytes() != Path('build/witness.bin').read_bytes()
    assert original.count(Path('build/observed.bin').read_bytes()) == 1
    assert all(token not in original for token in (b'AXRT27:x',b'AXRS28:x',b'AXRS29:x'))

    def boot(name, media, msg, kind='stop', gen=0, count=0, control=None,
             serial=SERIAL, expected=None):
        cut = int(control[-1]) if control in ('CUT1','CUT2','CUT3') else 0
        disk = Disk(media,msg,kind,gen,count,serial,cut)
        disk.witness, disk.control = witness, control
        session(name,disk=disk,inject=control)
        assert disk.after == (media if expected is None else expected), name
        return disk

    def append(name, media, key, gen, rows, actions, base, control=None):
        raw = record(key,gen+1,rows,actions)
        cut = int(control[-1]) if control and control.startswith('CUT') else 0
        expected = pair(media,gen+1,None,cut,raw)
        disk = boot(name, media, request(key,base,rows[base:]), 'ACTIONS',gen,
                    len(rows),control,expected=expected)
        if not cut:
            assert disk.full == actions and disk.reply == actions[base:]
        return disk

    def receipt(name, media, key, gen, rows, actions, start, end):
        d = boot(name,media,request(key,start,rows[start:end]),'RECEIPT',gen,len(rows))
        assert d.reply == actions[start:end] and d.full == actions
        return d

    key = 31
    rows = [(0,1,1),(0,2,2),(0,3,0),(0,4,1),(0,5,3),(0,1,1)]
    actions = b'302451'
    one = append('first',EMPTY,key,0,rows[:2],actions[:2],0).after
    two = append('second',one,key,1,rows[:4],actions[:4],2).after
    three = append('third',two,key,2,rows,actions,4).after
    receipt('stale-match',three,key,3,rows,actions,0,2)
    receipt('all-match',three,key,3,rows,actions,0,6)
    for gen,base,media,end,want in [(1,2,one,4,two),(2,4,two,6,three)]:
        for i in (1,2,3):
            case = f'gen{gen+1}-cut{i}'
            cut = append(case,media,key,gen,rows[:end],actions[:end],base,'CUT'+str(i))
            if i==3:
                recovered = receipt(case+'-retry',cut.after,key,gen+1,rows[:end],actions[:end],base,end)
            else:
                recovered = append(case+'-retry',cut.after,key,gen,rows[:end],actions[:end],base)
            assert recovered.after == want
    print('six lost acknowledgments: four recovered appends, two read-only receipts',flush=True)

    # Force a bounded busy wait or an invalidation readback mismatch on
    # each parity. No acknowledgment, no further writes, trusted retry.
    for gen,base,media,end,want in [(1,2,one,4,two),(2,4,two,6,three)]:
        for issue in ('BUSY','BAD_READBACK'):
            name = f'gen{gen+1}-{issue}'
            interrupted = pair(media,gen+1,None,1,record(key,gen+1,rows[:end],actions[:end]))
            d = boot(name,media,request(key,base,rows[base:end]),issue,gen,end,
                     control=issue,expected=interrupted)
            retry = append(name+'-retry',d.after,key,gen,rows[:end],actions[:end],base)
            assert retry.after == want
    for pos in (512, 1024, 1535):
        assert append('repair-'+str(pos),change(three,pos),key,2,rows,actions,4).after == three
    msg = request(key,4,rows[4:])
    for name,bad in [
        ('gap',request(key,5,rows[4:])), ('partial',request(key,3,rows[3:])),
        ('changed',request(key,0,[(0,1,2)])), ('wrong-job',request(key,0,[(1,1,1)])),
        ('conflict',request(key,4,[(0,1,3)])), ('invalid',request(key,4,[(8,1,1)])),
        ('foreign',request(32,4,rows[4:])), ('no-key',request(0,4,rows[4:])),
        ('overflow',request(key,65535,rows[4:])), ('over-cap',request(key,4,[rows[0]]*197)),
        ('empty',request(key,4,[])), ('truncated',msg[:-4]), ('sum',change(msg,len(msg)-2))]:
        boot(name,two,bad)
    for name,bad in [
        ('both-invalid',change(change(two,512),1536)),
        ('marker',change(two,511)), ('short',two[:-512]), ('absent',None),
        ('history-conflict',pair(two,2,None,raw=change(record(key,2,rows[:4],actions[:4]),24))),
        ('order-conflict',pair(two,2,None,raw=record(key,2,rows[:2],actions[:2]))),
        ('wrong-generation',pair(two,2,None,raw=record(key,4,rows[:4],actions[:4]))),
        ('sealed-padding',pair(two,2,None,raw=change(record(key,2,rows[:4],actions[:4]),511))),
        ('bad-length',pair(two,2,None,raw=change(record(key,2,rows[:4],actions[:4]),19))),
        ('changed-action',pair(two,2,None,raw=change(record(key,2,rows[:4],actions[:4]),31))),
    ]:
        boot(name,bad,msg)
    boot('seed29-media',two,msg,serial='AXIOM29-TEST-0000001')
    for control in ('OBS_LEN','OBS_BAD','OBS_FAULT','OBS_SPIN'):
        boot(control,two,msg,control=control)
    if witness:
        # Older images must refuse even a single differing control identifier.
        boot('seed34-serial',two,msg,serial='AXIOM34-TEST-0000001')
        boot('seed34-marker',b'AXIOM34 DISPOSABLE QEMU ONLY'.ljust(512,b'\0')+two[512:],msg)
        # The first case is precisely the previously accepted bad opening.
        boot('wrong-but-shaped',EMPTY,request(key,0,rows[:1]),control='OBS_VALID')
        boot('false-recovery',EMPTY,request(key,0,rows[:2]),control='FALSE_RECOVER')
        boot('middle-of-new',one,request(key,2,rows[2:5]),control='MIDDLE_ACTION')
        tail = request(key,4,rows[4:5])
        for control in ('NEW_LAST','WIT_LAST','WIT_LENGTH','WIT_FORMAT','WIT_HANDOFF',
                        'WIT_SPIN','WIT_FAULT','WIT_PRIVATE','WIT_ARCHIVE','ARM_B',
                        'PACK_INPUT','PACK_ACTION','PACK_COUNT','POST_COMPARE'):
            boot(control,two,tail,control=control)
        boot('receipt-denied',three,request(key,0,rows),control='WIT_LAST')
        # A previously committed wrong opening from the original guest.
        legacy = pair(EMPTY,1,None,raw=record(key,1,rows[:1],b'0'))
        boot('refuse-wrong-prefix',legacy,request(key,1,rows[1:2]))
        # Ensure the unchanged good checkpoint is reusable after refusal.
        assert append('clean-retry',two,key,2,rows,actions,4).after == three
    else:
        # New output is not semantically certified by the supervisor. A legal
        # but wrong opening can be committed. External scoring must detect it;
        # an ordinary guest then refuses to extend the divergent prior prefix.
        wrong = append('wrong-but-shaped',EMPTY,key,0,rows[:1],b'0',0,'OBS_VALID')
        assert wrong.reply != actions[:1]
        boot('refuse-wrong-prefix',wrong.after,request(key,1,rows[1:2]))
    if only_checks:
        return

    for identity,(seed,expected_hash) in enumerate(PROOF_HASHES.items(),1):
        cases = schedule(seed)
        data = collect(cases)
        expected = bytes(ord('1') if c.replay else ord('2') if c.action=='gap' else
                         {None:48,'open':51,'escalate':52,'recover':53}[c.expected] for c in cases)
        assert sha256(expected+b'1'*200).hexdigest() == expected_hash
        media, start, actual = EMPTY, 0, b''
        for gen,end in enumerate([1,17,49,88,100,131,167,199,200]):
            batch = append(f'{seed}-{end}',media,identity,gen,data[:end],expected[:end],start)
            actual += batch.reply
            media = batch.after
            receipt(f'{seed}-{end}-retry',media,identity,gen+1,data[:end],expected[:end],start,end)
            start = end
        assert sha256(actual+b'1'*200).hexdigest() == expected_hash
        summary = score(cases, [ACTIONS.get(a) for a in actual], 0)
        assert summary['matched']==80 and sum(summary.values())==80
        receipt(f'{seed}-full',media,identity,9,data,actual,0,200)
        if witness:
            final = {3499638060:'332356915f1ddbe409b699b0fb401f7740dd10f8736bae0ddb5b390777f65540',
                     4174687340:'cfe40a5ec4e1c1b8cbb0e361c3a85c3ca6954848178e93f653626c39049f55c0'}
            assert sha256(media).hexdigest() == final[seed]
        print(seed,'200 decisions matched, 80 notices, 10 identical receipts; disk SHA256',
              sha256(media).hexdigest(),flush=True)
