"""Host check of the separately compiled reviewer. No proposer or policy calls."""
from ctypes import CDLL, POINTER, c_uint8, c_uint64, c_uint
from itertools import product
from pathlib import Path

if not __debug__:
    raise RuntimeError('assertions required')
review = CDLL(str(Path('build/witness.so').resolve())).witness_batch
review.argtypes = [POINTER(c_uint8), c_uint, POINTER(c_uint8)]
review.restype = c_uint64


def check(rows, expected):
    raw = b''.join(bytes(r) for r in rows)
    data = (c_uint8 * len(raw)).from_buffer_copy(raw)
    out = (c_uint8 * 202)(*([0xa5]*202))
    n = review(data, len(rows), out)
    assert bytes(data) == raw and bytes(out[len(rows):]) == b'\xa5'*(202-len(rows))
    if expected is None:
        assert n == 0
    else:
        assert n == len(rows) and bytes(out[:n]) == expected, rows


# Independent four-state transition table (clear, once, twice, escalated).
# Each tuple maps observation 0 gap, 1 bad exit, 2 bad copy, 3 good copy
# to the next state and action for a fresh event.
next_state = ((0,1,1,0), (1,2,2,0), (2,3,3,0), (3,3,3,0))
actions = (b'2330', b'2005', b'2445', b'2005')
for sequence in product(range(4), repeat=7):
    state = 0
    expected = bytearray()
    for outcome in sequence:
        expected.append(actions[state][outcome])
        state = next_state[state][outcome]
    check([(7,i+1,value) for i,value in enumerate(sequence)], expected)

# Exact maximum length, job range, run 32, repeats, and invalid suffix.
rows = [(job,run,1) for run in range(1,26) for job in range(8)]
check(rows, b'3'*8 + b'0'*8 + b'4'*8 + b'0'*176)
long_job = [(0,i+1,3) for i in range(32)]
check(long_job + [long_job[0]]*168, b'0'*32 + b'1'*168)
for bad in ([], rows+[rows[0]], [(8,1,1)], [(0,0,1)], [(0,1,4)], [(0,2,1)],
            long_job+[(0,33,1)], long_job+[(0,1,2)], rows[:-1]+[(3,4,3)]):
    check(bad, None)
print('16384 seven-event histories; 2 maximum-length cases; 9 invalid frames passed')
