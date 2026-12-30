"""Count host relaunches in the fixed Seed 85 experiment, not guest resets.

The grouping is the explicit lifetime of each multi-boot rig in
x64/roles85_test.py. Equal hashes alone cannot establish file identity.
"""
import json
import sys
from pathlib import Path

assert __debug__


def count(path):
    start, *body, end = map(json.loads, Path(path).read_text().splitlines())
    assert len(body) == 176 and end == {'kind':'passed', 'boots':176}
    assert start['pin'] == '02d659b0581ffd5dfbb47ed4182b90e9656269b0bbe47843831ae79337259bdb'
    assert [r['id'] for r in body] == list(range(1,177))
    roles = {r['case']:r for r in body if r['kind'] == 'role'}
    assert len(roles) == 114
    shifts = [k[:-8] for k in roles if k.endswith('/dispatch')]
    assert len(shifts) == 16 and len({roles[p+'dispatch']['tag'] for p in shifts}) == 16
    seen = set()

    def sequence(prefix, steps, expected):
        names = [prefix+k for k in steps.split()]
        rows = [roles[k] for k in names]
        assert seen.isdisjoint(names) and len(set(names)) == len(names)
        seen.update(names)
        assert [r['role'] for r in rows] == expected
        assert all(r['overlay'] == (prefix == 'overlay/') for r in rows)
        for left,right in zip(rows,rows[1:]):
            assert left['id']+1 == right['id'] and left['tag'] == right['tag']
            assert len(left['after']) == 4 and left['after'] == right['before']
        return rows

    def controls(prefix):
        seq = sequence(prefix, 'blank hidden incomplete locked pending withdrawn review known',
                       [2,0,1,0,1,1,1,0])
        assert not any(seq[4]['writes'] + seq[5]['writes'])
        return [seq] + [sequence(prefix, f'paused{i} repair{i} verified{i}', [0,2,1])
                        for i in range(1,4)]

    common = [sequence(p,'dispatch review repeat sealed',[0,1,1,2]) for p in shifts]
    common += controls('common/')
    overlay = controls('overlay/')
    assert set(roles)-seen == {p+'older' for p in shifts}
    for label, groups, expected in [('common',common,(20,81,61,43)),
                                    ('overlay',overlay,(4,17,13,11))]:
        changes = sum(a['role'] != b['role'] for g in groups for a,b in zip(g,g[1:]))
        boots = sum(map(len,groups))
        result = (len(groups),boots,boots-len(groups),changes)
        assert result == expected
        print(label, '%d rigs, %d boots, %d host relaunches, %d role changes' % result)


if __name__ == '__main__':
    count(sys.argv[1])
