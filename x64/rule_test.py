"""Independent Seed 1 tree oracle; vary data without rebuilding the VM."""
from dataclasses import dataclass
from pathlib import Path
from struct import unpack, pack
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from oracle import source, evaluate

DOUBLE = bytes(range(0, 101, 2))
SINGLE = bytes(range(51))


@dataclass(frozen=True)
class Probe:
    text: str = '(* x 2)'
    contract: bytes = DOUBLE
    matched: int = 51
    gate: int = 0
    vm: int = 0
    last: int = 100

    def image(self, original):
        data = bytearray(original)
        assert data[0x2300:0x2308] == b'\x07(* x 2)'
        assert data[0x23c0:0x23f3] == DOUBLE
        raw = self.text.encode('latin1')
        assert len(raw) <= 128 and len(self.contract) == 51
        data[0x2300:0x2381] = bytes([len(raw)]) + raw.ljust(128, b'\x00')
        data[0x23c0:0x23f3] = self.contract
        return data


def reference(tree, contract):
    last = 0
    for x in range(51):
        try:
            value = evaluate(tree, x)
        except ArithmeticError:
            return Probe(source(tree), contract, x, 0, 5, last)
        gate = (2 if value > 100 else 3 if value < x else
                4 if x == 0 and value else 5 if value < last else
                6 if value != contract[x] else 0)
        if gate:
            return Probe(source(tree), contract, x, gate, 6, value)
        last = value
    return Probe(source(tree), contract, last=last)


def run(session):
    session('default')
    session('arm-a', inject='ARM_A')
    session('arm-b', inject='ARM_B')
    session('max', cpu='max', memory=128)
    session('low', memory=8)
    for name, tree, contract in [
        ('single', 'x', SINGLE),
        ('equivalent', ('+', 'x', 'x'), DOUBLE),
        ('nested', ('-', ('*', 3, 'x'), 'x'), DOUBLE),
        ('order', ('-', 65535, ('-', 65535, 'x')), SINGLE),
        ('ceiling', ('*', 3, 'x'), bytes(range(0, 151, 3))),
        ('idle', ('+', 'x', 1), SINGLE),
        ('short', 0, SINGLE),
        ('decrease', ('*', 'x', ('-', 5, 'x')), bytes([0,4,6,6])+bytes(47)),
        ('different', 'x', DOUBLE),
        ('last-different', ('+', 'x', 'x'), DOUBLE[:-1]+b'c'),
        ('add-wrap', ('+', 65535, 1), DOUBLE),
        ('sub-wrap', ('-', 0, 1), DOUBLE),
        ('mul-wrap', ('*', 65535, 65535), DOUBLE),
        ('late-underflow', ('+', 'x', ('*', 0, ('-', 49, 'x'))), SINGLE),
        ('late-multiply', ('+', 'x', ('*', 0, ('*', 1311, 'x'))), SINGLE),
    ]:
        session(name, probe=reference(tree, contract))
    for n in range(0, 51, 5):
        tree = ('+', 'x', ('*', 0, ('+', 65535-n, 'x')))
        session('limit-'+str(n), probe=reference(tree, SINGLE))
    session('spaces', probe=Probe('  (  *   00002    x ) '))
    session('max-length', probe=Probe('(* x 2)'.ljust(127)))
    session('max-depth', probe=Probe('(+ 0 '*11+'(* x 2)'+')'*11))
    for name, text, code in [
        ('length', '(* x 2)'.ljust(128), 1),
        ('nest', '(+ 0 '*12+'(* x 2)'+')'*12, 3),
        ('large', '65536', 4), ('digits', '9'*127, 4),
    ]:
        session(name, probe=Probe(text, matched=0, vm=code, last=0))
    for i, text in enumerate(['', ' ', '(', '(+ x', '(+ x)', '(+ x 2 3)',
                              '(* x 2))', '(* x 2) x', '(foo x 2)', '(- -1 1)',
                              '(* 2x)', '(*x 2)', 'x0', '(* x\t2)', '(* x 2)\0',
                              '\xff', '1x', '(/ x 2)', '(+ x( * x 1))', '123(']):
        session('syntax-'+str(i), probe=Probe(text, matched=0, vm=2, last=0))
    for kind in ('SKIP','WIDE_X','WIDE_Y','EARLY','SPIN','FORGE','AFTER',
                 'HANG','TRAP','MISMATCH','LATE_REVOKE'):
        session(kind, inject=kind)


def check_rule(probe, kind, lines, field, mem):
    if kind in ('ARM_A', 'ARM_B'):
        second = int(kind == 'ARM_B')
        assert len(lines) == 5+3*second and lines[-1] == 'HALT TASK', lines
        assert field('RSP') == 0x20000
        assert mem(0x100200, 1) == bytes([second])
        assert mem(0x100418,8) == mem(0x100428,8) == bytes(8)
        assert mem(0x100300+128*second,128) == bytes(128)
        assert mem(0x110000,4096) == mem(0x112000,4096) == bytes(4096)
        return
    assert len(lines) == 9 and lines[-1] == 'KERNEL READY64', lines
    assert field('RSP') == 0x20000 and field('CR0') & 8
    assert mem(0x100000, 8) == pack('<Q', 0x4158494f4d363421)
    assert mem(0x100200, 1) == b'\x01'
    p = probe or Probe()
    if kind in ('SKIP', 'WIDE_X'):
        p = Probe(matched=0, gate=1, vm=6, last=0)
    elif kind == 'WIDE_Y':
        p = Probe(matched=0, gate=2, vm=6, last=1 << 32)
    elif kind == 'EARLY':
        p = Probe(matched=35, last=68)
    elif kind == 'SPIN':
        p = Probe(matched=50, last=98)
    elif kind == 'AFTER':
        p = Probe(gate=1)
    shadow = mem(0x100500, 128)
    assert unpack('<3Q', shadow[:24]) == (p.matched, p.gate, p.last), (p, lines)
    assert shadow[32:] == p.contract[:p.matched].ljust(96, b'\0')
    assert lines[5] == f'RULE MATCHED={p.matched:016X} GATE={p.gate:016X} VM={p.vm:016X}'
    good = p.matched == 51 and not p.gate
    delivered = good and not kind
    wanted = p.contract[34] if delivered else 21
    assert mem(0x100204, 4) == pack('<I', wanted)
    assert lines[6] == f'IPC {"DELIVER" if delivered else "DEFAULT"} INPUT={wanted:016X}'
    offered = int((good and kind != 'FORGE') or kind == 'AFTER')
    denied = int(kind in ('EARLY', 'FORGE'))
    assert unpack('<14Q', mem(0x100400,112)) == (
        0,2,1,0,offered,0,offered+denied,offered,denied,7*denied,int(delivered),wanted,2,0)
    vector = 40 if kind in ('SPIN','HANG') else 6 if kind == 'TRAP' else 32
    state = ('TIMEOUT' if vector == 40 else 'DENIED' if vector == 6 else
             'ACCEPT' if good and kind != 'MISMATCH' else 'REJECT')
    result = (0 if vector != 32 else (1 << 64)-1 if p.vm else
              p.contract[34] + int(kind == 'MISMATCH'))
    for i, (status, vec, y) in enumerate([(state,vector,result), ('ACCEPT',32,wanted*2)]):
        assert lines[4+3*i] == f'USER {status} VECTOR={vec:016X} ERROR={0:016X}', lines
        frame = unpack('<16Q', mem(0x100300+128*i,128))
        v,err,ip,cs,flags,sp,ss,actual,code,stack,cr2,saved,used,page,r15,low = frame
        assert (v,err,actual) == (vec,0,y), frame
        assert 0x110000 <= ip < 0x111000 and sp == 0x113000
        assert (cs,ss,flags & 0x3200) == (0x33,0x3b,0x200)
        assert saved == (0x1d000 if vec == 6 else 0x20000)-56
        assert code == 0x110005 and stack == (1 << 63)|0x112007
        # Oversized source returns before the first parser CALL (no user push).
        access = 0x20 if not i and p.vm == 1 else 0x60
        assert used == code|0x20 and page == stack|access, (p, frame)
        assert (r15,low) == ((0x600d,wanted) if i else (p.vm,0))
        if i:
            assert unpack('<7Q', mem(saved,56)) == frame[:7]
    gates = mem(0xa000, 41*16)
    assert [i for i in range(41) if gates[i*16+5]&0x60] == [32,33,34]
    assert gates[40*16+5] == 0x8e
    assert mem(0x110000,4096) == mem(0x112000,4096) == bytes(4096)
