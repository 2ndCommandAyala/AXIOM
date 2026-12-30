"""Split Seed 27 at every boundary. Derive checkpoint bytes from frozen labels."""
from collections import Counter
from ctypes import CDLL, POINTER, c_uint8, c_uint64
from pathlib import Path
from struct import pack, unpack

from receipt_test import traces, vector, Frame

Slot = c_uint8 * 16
INITIAL = bytes([1, 0, 0, 0] + [0, 0, 0, 0, 0, 3] * 2)
MARKER = b'AXRS28:x'


def part(frame, start, end):
    return (bytes([end-start]) + frame[1+4*start:1+4*end]).ljust(61, b'\0')


def reference(frame, labels):
    # The label fixes whether a result was conclusive. Do not import the
    # policy or ask the implementation what it meant to retain.
    state = bytearray(INITIAL)
    for i, label in enumerate(labels):
        tick, job, seq, op = frame[1+4*i:5+4*i]
        state[1:3] = bytes((i+1, tick))
        if label == 'R':
            continue
        k = 4 + job * 6
        if op in b'PF':
            state[k:k+3] = bytes((seq, tick, int(op == ord('P'))))
        if label == 'H':
            continue
        state[k+2] = 0
        if label == 'X':
            continue
        assert op in b'FBG'
        count = 0 if op == ord('G') else min(3, state[k+3] + 1)
        state[k+3:k+6] = bytes((count, seq, (0, 1, 1, 2)[count]))
    return bytes(state)


class Split:
    def __init__(self, frame, labels, cut):
        self.frames = (part(frame, 0, cut), part(frame, cut, len(labels)))
        self.vectors = (vector(labels[:cut]), vector(labels[cut:]))
        self.slots = (reference(frame, labels[:cut]), reference(frame, labels))

    def image(self, original):
        assert original.count(MARKER) == 1
        i = original.index(MARKER) + len(MARKER)
        blob = b''.join(self.frames) + pack('<QQ', *self.vectors) + b''.join(self.slots)
        assert len(blob) == 170 and i + len(blob) <= 0x2400
        return original[:i] + blob + original[i+len(blob):]


def hosted():
    lib = CDLL(str(Path('build/resume.so').resolve()))
    lib.resume_batch.argtypes = [POINTER(c_uint8), POINTER(c_uint8)]
    lib.resume_batch.restype = c_uint64
    lib.receipt_batch.argtypes = [POINTER(c_uint8)]
    lib.receipt_batch.restype = c_uint64

    def evaluate(frame, state):
        slot = Slot.from_buffer_copy(state)
        result = lib.resume_batch(Frame.from_buffer_copy(frame), slot)
        return result, bytes(slot)

    cases = []
    stats = Counter()
    for name, frame, labels in traces():
        assert lib.receipt_batch(Frame.from_buffer_copy(frame)) == vector(labels)
        for cut in range(len(labels) + 1):
            probe = Split(frame, labels, cut)
            slot = INITIAL
            for n in (0, 1):
                value, slot = evaluate(probe.frames[n], slot)
                assert (value, slot) == (probe.vectors[n], probe.slots[n]), (name, cut, n)
            cases.append((f'{name}-{cut}', probe))
            stats['events'] += len(labels)
            stats['pending'] += bool(probe.slots[0][6] or probe.slots[0][12])
            stats['notices'] += sum(x in 'OEC' for x in labels)
            stats['recoveries'] += labels.count('C')
            stats['interior'] += 0 < cut < len(labels)
            stats['nonempty'] += cut > 0
    assert len(cases) == 121 and stats['interior'] == 89 and stats['nonempty'] == 105
    # Resume one tick before expiry. Refuse a backward clock, invalid suffix
    # after a valid event, overflow of the combined limit, and malformed slots.
    _, frame, labels = next(x for x in traces() if x[0] == 'delay3')
    state = reference(frame, labels[:3])
    bad = []
    for index, byte in [(0, 2), (1, 16), (3, 1), (5, 9), (6, 2), (7, 4),
                        (8, 2), (9, 0), (11, 3), (12, 1), (13, 1), (15, 0)]:
        broken = bytearray(state)
        broken[index] = byte
        assert broken != state
        bad.append((part(frame, 3, 5), broken))
    for index, byte in [(0, 13), (1, 1), (6, 2), (7, 0), (8, 63)]:
        tail = bytearray(part(frame, 3, 5))
        tail[index] = byte
        bad.append((tail, state))
    assert len(bad) == 17
    for tail, before in bad:
        assert evaluate(tail, before) == (0, before)
    print(len(cases), 'host splits', dict(stats), len(bad), 'atomic refusals', flush=True)
    return cases


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('assertions required')
    hosted()


def check_resume(probe, inject, lines, field, mem):
    # test.py has already checked the full final page map, CPL and CRs.
    assert field('RSP') == 0x20000 and field('CR0') & 8
    assert mem(0x110000, 4096) == mem(0x112000, 4096) == bytes(4096)
    status = mem(0x100400, 56)
    assert mem(0x100000, 8) == pack('<Q', 0x4158494f4d363421)
    gates = mem(0xa000, 41*16)
    assert [i for i in range(41) if gates[16*i+5] & 0x60] == [32]
    assert gates[40*16+5] == 0x8e
    vectors = probe.vectors if probe else (0x132, 0x125)
    events = [('SEGMENT', 32, 0, v) for v in vectors]
    if not inject:
        assert lines[-1] == 'KERNEL READY64', lines
        assert status == b''.join(probe.slots) + bytes(16) + bytes([2,2,1]) + bytes(5)
        assert mem(0x100200, 1) == b'\1'
    else:
        assert lines[-1] == 'HALT TASK' and status == bytes(56), (inject, lines, status)
        if inject in ('ARM_A', 'IRQ_A'):
            events = []
        elif inject in ('FLIP', 'DELIVERY', 'RESIDUE', 'ARM_B'):
            events = events[:1]
        elif inject in ('CLOCK', 'OVERFULL', 'TAIL'):
            events[1] = ('REJECT', 32, 0, 0)
        elif inject == 'BAD_SECOND':
            events[1] = ('REJECT', 32, 0, 0x125)
        else:
            events = [{'BAD_VECTOR': ('REJECT', 32, 0, 0x133),
                       'BAD_STATE': ('REJECT', 32, 0, 0x132),
                       'LATE_FAULT': ('DENIED', 6, 0, 0),
                       'LATE_SPIN': ('TIMEOUT', 40, 0, 0),
                       'READ_SLOT': ('DENIED', 14, 5, 0)}[inject]]
        if inject == 'READ_SLOT':
            assert field('CR2') == 0x100400
        assert mem(0x100208, 1) == bytes([int(inject == 'IRQ_A')])
        current = inject in ('FLIP', 'DELIVERY', 'RESIDUE', 'ARM_B', 'BAD_SECOND',
                             'CLOCK', 'OVERFULL', 'TAIL')
        assert mem(0x100200, 1) == bytes([int(current)])
        if len(events) < 2:
            missing = 128 * (2 - len(events))
            assert mem(0x100300 + 128*len(events), missing) == bytes(missing)
    assert len(lines) == 5 + len(events), lines
    for i, (result, vector_no, err, want) in enumerate(events):
        assert lines[4+i] == f'USER {result} VECTOR={vector_no:016X} ERROR={err:016X}', lines
        frame = unpack('<16Q', mem(0x100300 + i*128, 128))
        v, error, ip, cs, flags, sp, ss, value, code, stack, cr2, saved, used, dirty, reg, low = frame
        assert (v, error, value) == (vector_no, err, want), frame
        assert (cs, ss, flags & 0x3200) == (0x33, 0x3b, 0x200)
        assert 0x110000 <= ip < 0x111000 and sp == 0x113000
        assert saved == (0x20000 if v in (32,40) else 0x1d000) - 56
        assert (code, stack) == (0x110005, (1 << 63) | 0x112007)
        assert used == code | 0x20 and dirty == stack | 0x60
        assert reg == low == 0x6255444745543036


def run(session, original):
    cases = hosted()
    assert dict(cases)['delay2-2'].image(original) == original
    for name, probe in cases:
        session(name, probe=probe)
    for control in ('BAD_VECTOR', 'BAD_STATE', 'BAD_SECOND', 'READ_SLOT',
                    'FLIP', 'DELIVERY', 'RESIDUE', 'LATE_FAULT', 'LATE_SPIN',
                    'ARM_A', 'ARM_B', 'IRQ_A', 'CLOCK', 'OVERFULL', 'TAIL'):
        session(control, inject=control)
