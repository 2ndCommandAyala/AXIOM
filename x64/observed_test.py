"""Seed 30: boot before sending evidence, score only after retrieving output."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
from struct import pack, unpack
import sys
from tempfile import TemporaryDirectory

TRIAL = Path('workflows/triage/backup_trial').resolve()
sys.path.insert(0, str(TRIAL))
from trial import Case, materialize, schedule, score
from adapter import restorable

ORIGINAL = 3499638060
ACTIONS = {ord('3'): 'open', ord('4'): 'escalate', ord('5'): 'recover'}


def encode(rows):
    data = b'AX30' + pack('<H',len(rows)) + b''.join(bytes(row) for row in rows)
    return data + bytes([sum(data) % 256, 10])


class Exchange:
    """One frame. No label, injection name or expected decision in this object."""
    ready = 'OBS READY'
    prefix = 'ACTIONS '

    def __init__(self, message):
        self.message = message
        self.sent = False
        self.reply = None
        self.reason = None

    def drive(self, pipe, data):
        if not self.sent and data.endswith(self.ready.encode()+b'\r\n'):
            assert pipe.write(self.message) == len(self.message)
            pipe.flush()
            self.sent = True

    def verify(self, lines, field, mem):
        assert self.sent and lines[4] == self.ready, lines[:5]
        assert field('RSP') == 0x20000 and field('CR0') & 8
        assert mem(0x110000,4096) == mem(0x112000,4096) == bytes(4096)
        assert mem(0x100000,8) == pack('<Q',0x4158494f4d363421)
        assert mem(0x100200,1) == b'\0'
        gates = mem(0xa000, 41*16)
        assert [i for i in range(41) if gates[16*i+5] & 0x60] == [32]
        assert gates[40*16+5] == 0x8e
        if lines[-1] == 'HALT TASK':
            assert len(lines) in (6,7) and not any(s.startswith(('ACTIONS','GRADES')) for s in lines)
            assert mem(0x100208,1) == b'\0'
            assert mem(0x100500,1680) == bytes(1680)
            if len(lines) == 6:
                assert mem(0x100300,128) == bytes(128)
                self.reason = 'intake'
                return
            self.reason = lines[5].split()[1]
        else:
            assert lines[-1] == 'KERNEL READY64' and len(lines)==8, lines[:6]
            assert lines[5] == 'USER FRAME VECTOR=0000000000000020 ERROR=0000000000000000'
            assert lines[6].startswith(self.prefix) and mem(0x100208,1) == b'\1'
            result = lines[6][len(self.prefix):].encode('ascii')
            count = int.from_bytes(self.message[4:6], 'little')
            assert 1 <= count <= 400 and len(result) == count and set(result) <= set(b'012345')
            assert mem(0x100500,len(self.message)-2) == self.message[:-2]
            assert mem(0x100a00,400) == result.ljust(400,b'\0')
            self.reply = result
        frame = unpack('<16Q',mem(0x100300,128))
        assert frame[0] == {'DENIED':6, 'TIMEOUT':40, 'REJECT':32, None:32}[self.reason]
        assert frame[1] == 0 and 0x110000 <= frame[2] < 0x111000
        assert frame[3] == 0x33 and frame[4]&0x3200 == 0x200
        assert frame[5:7] == (0x113000,0x3b)
        assert frame[8:10] == (0x110005, (1<<63)|0x112007)
        if self.reply is not None:
            assert frame[7] == len(self.reply)


def exchange(session,name,message,control=None,refusal=None):
    link = Exchange(message)
    session(name,disk=link,inject=control)
    assert link.reason == refusal, (name,link.reason,refusal)
    assert (link.reply is None) == (refusal is not None)
    return link.reply


def controls(session):
    row = (0,1,1)
    data = encode([row])
    assert exchange(session,'single',data)==b'3'
    assert exchange(session,'limit',encode([row]*400)) == b'3'+b'1'*399
    mixed = [row,(0,2,2),(0,3,0),(0,4,1),(0,5,3),row]
    assert exchange(session,'mixed',encode(mixed)) == b'302451'
    for name,packet in [('no-data',b''), ('partial',data[:-3]), ('empty',encode([])),
                        ('excess',encode([row]*401)), ('magic',b'Z'+data[1:]),
                        ('check',data[:-2]+bytes([data[-2]^1,10])),
                        ('end',data[:-1]+b'!')]:
        exchange(session,name,packet,refusal='intake')
    for name,tail in [('job',(8,1,1)),('zero',(0,0,1)),('run',(0,33,1)),
                      ('outcome',(0,2,4)),('skip',(0,3,1)),('conflict',(0,1,2))]:
        exchange(session,name,encode([row,tail]),refusal='REJECT')
    for control,refusal in [('OBS_LEN','REJECT'),('OBS_BAD','REJECT'),
                            ('OBS_SPIN','TIMEOUT'),('OBS_FAULT','DENIED')]:
        exchange(session,control,data,control,refusal)
    wrong = exchange(session,'plausible-but-wrong',data,'OBS_VALID')
    result = score([Case('A',1,'failed','open')],[ACTIONS.get(wrong[0])],0)
    assert wrong == b'0' and result['matched']==0 and result['missed_open']==1
    print('external scorer caught wrong but well-formed output',flush=True)


def observe(obs, path):
    # Do not pass a Case to this observer. It receives no injection metadata.
    rc = obs.exit_code
    if rc is None:
        return 0
    if rc:
        return 1
    return 3 if restorable(path, obs.job, obs.seq) else 2


def collect(cases):
    with TemporaryDirectory() as work:
        root = Path(work).resolve()
        cache = {}
        rows = []
        for case in cases:
            key = case.job, case.seq
            if key not in cache:
                obs,path = materialize(root/str(len(cache)),case)
                assert (obs.job,obs.seq)==key
                cache[key] = (ord(obs.job)-65,obs.seq,observe(obs,path))
            rows.append(cache[key])
        counts = Counter(r[2] for r in cache.values())
        assert counts == {0:16,1:24,2:48,3:48} and len(rows) == 200
        return rows


def evaluate(session,seed):
    cases = schedule(seed)
    rows = collect(cases)
    results = {}
    for mode in ('exit','proof'):
        evidence = rows if mode == 'proof' else [(j,n,3 if o==2 else o) for j,n,o in rows]
        data = encode(evidence*2)
        out = exchange(session, f'{seed}-{mode}', data)
        decisions = [ACTIONS.get(a) for a in out[:200]]
        extra = sum(a in ACTIONS for a in out[200:])
        result = score(cases, decisions, extra)
        print(json.dumps({'seed':seed,'mode':mode,'score':result,
                          'input':sha256(data).hexdigest(),'output':sha256(out).hexdigest()},
                         sort_keys=True), flush=True)
        assert out[200:] == b'1'*200
        assert all((a==ord('1')) == c.replay for a,c in zip(out[:200],cases,strict=True))
        results[mode] = result
    proof = results['proof']
    assert proof['matched']==80 and not any(v for k,v in proof.items() if k!='matched')
    return results


def run(session,original,only_checks):
    assert original.count(Path('build/observed.bin').read_bytes())==1
    assert all(m not in original for m in (b'AXRT27:x',b'AXRS28:x',b'AXRS29:x'))
    controls(session)
    if only_checks:
        return
    fresh = int(Path('workflows/triage/observed.order').read_text())
    assert 0 <= fresh < 2**32 and fresh != ORIGINAL
    for seed in (ORIGINAL,fresh):
        evaluate(session,seed)
