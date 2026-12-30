"""Cold starts with synthetic disks only. No path argument or external media."""
from struct import pack, unpack
from receipt_test import traces, vector
from resume_test import reference
from vault_test import change, pair

SERIAL = 'AXIOM29-TEST-0000001'
MARK = b'AXIOM29 DISPOSABLE QEMU ONLY'.ljust(512, b'\0')
EMPTY = MARK + bytes(4*512) + b'\xa5' * (1048576-5*512)
MAGIC = b'AXRS29:x'


class Trace:
    def __init__(self, name, frame, labels):
        self.name, self.frame, self.labels = name, frame, labels

    def checkpoint(self, n):
        labels = self.labels[:n]
        return pack('<Q', vector(labels)) + reference(self.frame, labels)

    def record(self, n):
        assert 0 < n <= len(self.labels)
        return (pack('<8sQI4x', b'AX29JOB1', n, n) + self.checkpoint(n) +
                self.frame).ljust(512, b'\0')

    def image(self, original):
        assert original.count(MAGIC) == 1
        i = original.index(MAGIC) + len(MAGIC)
        table = b''.join(self.checkpoint(n) for n in range(len(self.labels)+1))
        blob = self.frame + table.ljust(384, b'\0')
        assert len(blob) == 445 and i + len(blob) <= 0x2400
        return original[:i] + blob + original[i+len(blob):]


class Disk:
    def __init__(self, trace, media, position, control, status, serial):
        self.trace, self.media, self.n = trace, media, position
        self.serial, self.control, self.status = serial, control, status
        self.cut = int(control[-1]) if control in ('CUT1','CUT2','CUT3') else 0
        self.expected = media
        if status == 'commit' or self.cut or control in ('BAD_READBACK','BUSY'):
            cut = 1 if control in ('BAD_READBACK','BUSY') else self.cut
            self.expected = pair(media, position+1, None, cut, trace.record(position+1))

    def attach(self, root, cmd):
        if self.media is None:
            return
        self.path = root/'cold.raw'
        assert self.serial in (SERIAL, 'WRONG', 'AXIOM11-TEST-0000001')
        with self.path.open('xb') as f:
            f.write(self.media)
        cmd.extend(['-drive', f'file={self.path},format=raw,if=none,id=cold,cache=writethrough',
                    '-device', f'ide-hd,drive=cold,bus=ide.0,unit=0,serial={self.serial}'])

    def compare(self):
        self.after = self.path.read_bytes() if self.media is not None else None
        assert self.after == self.expected, self.control

    def verify(self, lines, field, mem):
        n = self.n
        assert mem(0x110000,4096) == mem(0x112000,4096) == bytes(4096)
        assert field('RSP') == 0x20000 and field('CR0') & 8
        assert lines[4] == ('RECOVERY OFFLINE' if self.status == 'offline'
                            else f'RECOVERY GEN={n:016X}'), lines
        finish = {'commit':'KERNEL READY64', 'done':'HALT COMPLETE'}
        diagnostic = mem(0xda50, 8)
        assert lines[-1] == ('HALT CUT' if self.cut else finish.get(self.status, 'HALT TASK')), (lines, diagnostic.hex())
        if self.control == 'BUSY':
            assert diagnostic == bytes([4,4,0x80,0,0,0,0,0]), diagnostic
        if self.control == 'BAD_READBACK':
            assert diagnostic[:2] == bytes([6,4]), diagnostic
        committed = self.status == 'commit' and not self.cut
        assert mem(0xda00,8) == pack('<Q', n + int(committed))
        assert mem(0x100432,1) == bytes([int(committed)])
        if self.status in ('done', 'offline', 'invalid'):
            assert len(lines) == 6 and mem(0x100300,256) == bytes(256), lines
            assert mem(0x100400,56) == bytes(56)
            if self.status != 'done':
                return
        prior = self.trace.checkpoint(n)
        assert mem(0xda20,16) == prior[8:] and mem(0xda30,8) == prior[:8]
        if self.status == 'done':
            return
        assert len(lines) == 7, lines
        name = {'BAD_STATE':'REJECT', 'BAD_VECTOR':'REJECT',
                'LATE_FAULT':'DENIED', 'LATE_SPIN':'TIMEOUT'}.get(self.control, 'SEGMENT')
        v = {'DENIED':6, 'TIMEOUT':40}.get(name, 32)
        assert lines[5] == f'USER {name} VECTOR={v:016X} ERROR={0:016X}', lines
        frame = unpack('<16Q',mem(0x100300,128))
        assert frame[:2] == (v,0) and frame[3] == 0x33 and frame[6] == 0x3b
        assert frame[4] & 0x3200 == 0x200 and frame[5] == 0x113000
        assert frame[8:10] == (0x110005, (1<<63)|0x112007)
        value = vector(self.trace.labels[n]) if v == 32 else 0
        assert frame[7] == (value ^ int(self.control == 'BAD_VECTOR'))
        if committed or self.cut:
            output = self.trace.checkpoint(n+1)
            assert mem(0x100400,16) == output[8:]
            assert mem(0xda40,8) == output[:8]
            assert mem(0x100430,2) == bytes([1,1])
        else:
            assert mem(0x100400,56) == bytes(56)


def run(session, original):
    fixtures = {name:Trace(name,frame,labels) for name,frame,labels in traces()}
    assert fixtures['delay2'].image(original) == original

    def boot(name, trace, medium, n, control=None, status='commit', serial=SERIAL):
        disk = Disk(trace, medium, n, control, status, serial)
        session(name, probe=trace, disk=disk, inject=control)
        # Use only bytes actually read from the terminated guest's medium.
        return disk.after

    history = {}
    for trace in fixtures.values():
        media = EMPTY
        for n in range(len(trace.labels)):
            media = boot(f'{trace.name}-{n+1}', trace, media, n)
            history[trace.name,n+1] = media
        boot(trace.name+'-done', trace, media, len(trace.labels), status='done')
    assert len(history) == 105
    print('105 transitions; 16 completed histories reopened unchanged',flush=True)

    # Both parity slots, a recovery, a deadline expiry and an escalation.
    # A post-seal cut may have committed without a success acknowledgement.
    for key, n in [('delay2',3), ('silent',4), ('third',6)]:
        t = fixtures[key]
        for cut in (1,2,3):
            label = f'{key}-cut{cut}'
            after = boot(label, t, history[key,n], n, f'CUT{cut}')
            pos = n + int(cut == 3)
            done = pos == len(t.labels)
            recovered = boot(label+'-restart', t, after, pos, status='done' if done else 'commit')
            assert recovered == history[key,pos+int(not done)]
    print('9 interrupted saves with an earlier checkpoint; 9 fresh recoveries',flush=True)

    t = fixtures['delay2']
    media = history['delay2',4]
    for pos in (0, 8, 16, 24, 33, 37, 48, 55, 511):
        # Deliberately re-seal a changed record: a complementary pair alone
        # must not be enough. The prior record at 3 must remain sufficient.
        bad = pair(media,4,None,raw=change(t.record(4),pos))
        assert boot(f'resealed-{pos}', t, bad, 3) == media
    for pos in (1536, 1800, 2048, 2559):
        assert boot(f'damaged-{pos}', t, change(media,pos), 3) == media
    # A valid-looking record in the wrong slot has no authority.
    wrong_slot = pair(EMPTY,2,None,raw=t.record(1))
    boot('parity', t, wrong_slot, 0, status='invalid')
    boot('foreign-history', t, history['delay1',3], 0, status='invalid')
    boot('both-bad', t, change(change(media,512),1536), 0, status='invalid')
    boot('max-offset', t, pair(EMPTY,1,None,raw=t.record(1)[:8]+b'\xff'*8+t.record(1)[16:]),
         0, status='invalid')
    boot('no-disk', t, None, 0, status='offline')
    boot('serial', t, EMPTY, 0, status='offline', serial='WRONG')
    boot('other-lab', t, EMPTY, 0, status='offline', serial='AXIOM11-TEST-0000001')
    boot('short', t, EMPTY[:-512], 0, status='offline')
    boot('marker', t, change(EMPTY,511), 0, status='offline')

    # The first unsealed payload, unlike an erased all-zero disk, has no
    # trustworthy predecessor. Stop and preserve it instead of reformatting.
    torn = boot('first-unsealed', t, EMPTY, 0, 'CUT2')
    boot('first-stop', t, torn, 0, status='invalid')
    for control in ('BAD_STATE','BAD_VECTOR','LATE_FAULT','LATE_SPIN'):
        boot(control, t, history['delay2',3], 3, control, status='reject')
    boot('damaged-delivery', t, history['delay2',3], 3, 'RESTORED', status='invalid')
    for issue in ('BAD_READBACK','BUSY'):
        failed = boot(issue, t, history['delay2',3], 3, issue, status='reject')
        assert boot(issue+'-restart', t, failed, 3) == media
