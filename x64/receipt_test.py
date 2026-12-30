"""Compare the hosted function and ring-3 vector to frozen traces, not each other."""
from collections import Counter
import ctypes
from hashlib import sha256
from pathlib import Path
from struct import pack
import re

from budget_test import check_pair, complete, invalid, timeout

CASES = Path('workflows/triage/receipts.txt')
DIGEST = 'c8ff17a8d6dfee33d32089404f7aec814023362d77c016081da530cbf26d3a79'
MARKER = b'AXRT27:x'
SYMBOLS = 'QRHOECDX'
Frame = ctypes.c_uint8 * 61


def vector(actions):
    value = 1
    for a in actions:
        value = (value << 4) | SYMBOLS.index(a)
    return value


def traces():
    assert sha256(CASES.read_bytes()).hexdigest() == DIGEST
    for line in CASES.read_text().splitlines():
        if line.startswith('#'):
            continue
        name, events, expected = (cell.strip() for cell in line.split('|'))
        assert len(events.split()) == len(expected) <= 15
        frame = bytearray([len(expected)])
        for token in events.split():
            t, j, seq, op = re.fullmatch(r'(\d+)([AB])(\d+)([PFGUBT])', token).groups()
            frame.extend((int(t), 'AB'.index(j), int(seq), ord(op)))
        yield name, bytes(frame).ljust(61, b'\0'), expected


class Probe:
    def __init__(self, frame, expected):
        self.frame = frame
        self.want = expected

    def image(self, original):
        assert len(self.frame) == 61 and original.count(MARKER) == 1
        i = original.index(MARKER) + len(MARKER)
        assert i + 69 <= 0x2400
        return original[:i] + self.frame + pack('<Q', self.want) + original[i+69:]


def check_receipt(probe, inject, lines, field, mem):
    if inject in ('ARM_A', 'ARM_B', 'IRQ_A'):
        second = int(inject == 'ARM_B')
        assert lines[-1] == 'HALT TASK' and len(lines) == 5 + second, lines
        assert field('RSP') == 0x20000 and mem(0x100200, 1) == bytes([second])
        assert mem(0x100208, 1) == bytes([int(inject == 'IRQ_A')])
        assert mem(0x110000, 4096) == mem(0x112000, 4096) == bytes(4096)
        assert mem(0x100300 + second * 128, 128) == bytes(128)
        if second:
            assert lines[4].startswith('USER MATCH VECTOR=')
            assert mem(0x100300 + 56, 8) == pack('<Q', vector('OHHC'))
        return
    if inject:
        scenario = {'WRONG': ('REJECT', 32, 0, vector('OHHC') ^ 0x10),
                    'FAULT': invalid, 'SPIN': timeout,
                    'PRIVATE': ('DENIED', 14, 5, 0)}[inject]
        if inject == 'PRIVATE':
            # The boot loader maps these sectors at their origin, 0x7c00.
            data = mem(0x8000, 8192)
            assert data.count(MARKER) == 1
            address = 0x8000 + data.index(MARKER) + len(MARKER) + 61
            assert mem(address, 8) == pack('<Q', vector('OHHC'))
            assert field('CR2') == address
    elif not probe.want:
        scenario = ('REJECT', 32, 0, 0)
    else:
        scenario = ('MATCH', 32, 0, probe.want)
    check_pair(None, lines, field, mem, expected_pair=(scenario, complete))


def run(session, original):
    dll = ctypes.CDLL(str(Path('build/receipts.so').resolve()))
    evaluate = dll.receipt_batch
    evaluate.argtypes = [ctypes.POINTER(ctypes.c_uint8)]
    evaluate.restype = ctypes.c_uint64
    cases = list(traces())
    totals = Counter()
    delays = []
    for name, frame, actions in cases:
        want = vector(actions)
        assert evaluate(Frame.from_buffer_copy(frame)) == want, name
        probe = Probe(frame, want)
        if name == 'delay2':
            assert probe.image(original) == original
        session(name, probe=probe)
        totals.update(actions)
        if name.startswith('delay'):
            assert frame[8] == ord('P') and actions.endswith('C')
            delays.append(frame[1+4*(frame[0]-1)] - frame[5])
    assert delays == [0, 1, 2, 3]
    assert len(cases) == 16 and sum(totals.values()) == 105
    print(len(cases), 'traces;', sum(totals.values()), 'actions;', dict(totals),
          'delay ticks:', delays, flush=True)
    base = cases[2][1]
    # A malformed suffix must invalidate even a correctly processed prefix.
    for name, offset, bad in [('empty', 0, 0), ('overlong', 0, 16), ('clock', 13, 1),
                              ('job', 14, 2), ('generation', 15, 0), ('operation', 16, 0)]:
        frame = bytearray(base)
        frame[offset] = bad
        assert evaluate(Frame.from_buffer_copy(frame)) == 0, name
        session(name, probe=Probe(frame, 0))
    for control in ('WRONG', 'FAULT', 'SPIN', 'PRIVATE', 'ARM_A', 'ARM_B', 'IRQ_A'):
        session(control, inject=control)
