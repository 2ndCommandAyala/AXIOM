"""Seed 9: compare three independent saved frames and the actual recipient input."""
from struct import unpack, pack
from rule_test import Probe, SINGLE, DOUBLE

ACCEPT = {'default', 'max', 'low', 'equivalent', 'nested'}
NO_REVIEW = {'syntax', 'last', 'TRAP', 'HANG', 'EARLY', 'MISMATCH', 'SELF_REVIEW'}
INVALID = {'SELF_REVIEW','SKIP_REVIEW','WIDE_POS','WIDE_REVIEW','STALE',
           'WIDE_RUN','WRONG_BYTE','REPLAY_REVIEW'}
FAULT = {'REVIEW_FAULT': (6,0), 'REVIEW_MASK': (13,0),
         'REVIEW_READ': (14,5), 'REVIEW_WRITE': (14,7), 'REVIEW_HANG': (40,0)}


def run(session):
    session('default')
    session('max', cpu='max', memory=128)
    session('low', memory=8)
    session('equivalent', probe=Probe('(+ x x)'))
    session('nested', probe=Probe('(- (* 3 x) x)'))
    # All samples pass kernel policy AND reference. Only the independently
    # compiled fixed reviewer (recurrence by two) disagrees with this table.
    session('single', probe=Probe('x', SINGLE))
    session('syntax', probe=Probe('(+ x)'))
    session('last', probe=Probe(contract=DOUBLE[:-1]+b'c'))
    for kind in ('BLIND','PARTIAL','COPY','REVIEW_VETO','REVIEW_HANG','REVIEW_FAULT',
                 'REVIEW_READ','REVIEW_WRITE','REVIEW_MASK','REVIEW_SEND','REVIEW_STACK',
                 'WRONG_RUN','REPLAY_REVIEW','SKIP_REVIEW','WIDE_POS','WIDE_REVIEW',
                 'STALE','WIDE_RUN','WRONG_BYTE','SWAP','REPLACE','REBIND','LATE_REVOKE',
                 'LATE_EXPIRE','CHANGED_ROUTE','SELF_REVIEW','TRAP','HANG','EARLY',
                 'MISMATCH','ARM_REVIEW','IRQ_A','IRQ_REVIEW'):
        session(kind, inject=kind)


def check_review(case, probe, kind, lines, field, mem):
    assert field('RSP') == 0x20000 and field('CR0') & 8
    assert mem(0x100000,8) == pack('<Q',0x4158494f4d363421)
    assert mem(0x110000,4096) == mem(0x112000,4096) == bytes(4096)
    gates = mem(0xa000,41*16)
    assert [i for i in range(41) if gates[i*16+5]&0x60] == [32,33,34,35]
    assert gates[40*16+5] == 0x8e
    mailbox = unpack('<14Q',mem(0x100400,112))
    owner,target,epoch,active,used,staged,calls,offers,drops,why,commits,value,stamp,_ = mailbox
    assert active == staged == 0
    if kind in ('ARM_REVIEW','IRQ_A','IRQ_REVIEW'):
        first = kind == 'IRQ_A'
        assert lines[-1] == 'HALT TASK' and len(lines) == (5 if first else 7), lines
        assert mem(0x100208,1) == bytes([int(kind != 'ARM_REVIEW')])
        assert used == offers == int(not first)
        if first:
            assert mem(0x100300,128) == bytes(128)
        assert mem(0x100600,128) == mem(0x100380,128) == bytes(128)
        assert mem(0x100200,1) == bytes([0 if first else 2]) and commits == value == 0
        return
    ok = case in ACCEPT
    ran = case not in NO_REVIEW
    wanted = 68 if ok else 21
    assert lines[-1] == 'KERNEL READY64' and len(lines) == 10+ran, lines
    assert mem(0x100200,1) == b'\x01'
    assert mem(0x100204,4) == pack('<I',wanted)
    assert (owner,target,epoch) == (0,3 if kind == 'CHANGED_ROUTE' else 2,
                                   2 if kind == 'REBIND' else 1)
    assert stamp == (3 if kind in ('REBIND','LATE_EXPIRE') else 2)
    assert used == offers == int(case not in ('syntax','last','EARLY'))
    assert (calls,drops,why) == ((2,1,1) if kind == 'REVIEW_SEND' else
                                 (1,1,7) if kind == 'EARLY' else (offers,0,0))
    assert (commits,value) == (int(ok),wanted), mailbox
    assert lines[-3] == f'IPC {"DELIVER" if ok else "DEFAULT"} INPUT={wanted:016X}'
    table = (probe or Probe()).contract
    n = {'syntax':0,'last':50,'EARLY':35}.get(case,51)
    assert unpack('<QQ',mem(0x100500,16)) == (n,6 if case == 'last' else 0)
    source = table[:n].ljust(51,b'\0')
    if kind == 'SWAP':
        source = source[:-1]+b'c'
    assert mem(0x100520,51) == source
    seen = 0
    if ran:
        seen = 51
        if case in (INVALID-{'REPLAY_REVIEW'}) | {'BLIND','REVIEW_SEND','REVIEW_READ',
                                                 'REVIEW_WRITE','REVIEW_MASK'}:
            seen = 0
        elif case in ('COPY','PARTIAL'):
            seen = 50
        elif case == 'single':
            seen = 1
    invalid = int(case in INVALID)
    assert unpack('<3Q',mem(0x100680,24)) == (seen,invalid,int(ran)), (case,lines)
    assert mem(0x1006a0,96) == table[:seen].ljust(96,b'\0')
    assert lines[-4] == f'REVIEW CHECKED={seen:016X} INVALID={invalid:016X}'

    def frame(addr, line, state, result, vec=32, err=0, sp=0x113000):
        f = unpack('<16Q',mem(addr,128))
        v,e,ip,cs,flags,rsp,ss,actual,code,stack,cr2,saved,used,page,r15,low = f
        assert (v,e,actual,rsp) == (vec,err,result,sp), (case,f,lines)
        assert (cs,ss,flags & 0x3200) == (0x33,0x3b,0x200)
        assert 0x110000 <= ip < 0x111000
        assert saved == (0x20000 if vec in (32,40) else 0x1d000)-56
        assert code == 0x110005 and stack == (1<<63)|0x112007
        assert used == code|0x20 and page == stack|0x60
        if vec == 14:
            assert cr2 == field('CR2') == 0x100520
        assert lines[line] == f'USER {state} VECTOR={vec:016X} ERROR={err:016X}', lines
        return f

    author = ('ACCEPT',table[34])
    if case in ('syntax','last'):
        author = ('REJECT',(1<<64)-1)
    elif kind == 'EARLY':
        author = ('REJECT',68)
    elif kind == 'MISMATCH':
        author = ('REJECT',69)
    elif kind == 'TRAP':
        author = ('DENIED',0,6)
    elif kind == 'HANG':
        author = ('TIMEOUT',0,40)
    frame(0x100300,4,*author)
    if ran:
        vec,err = FAULT.get(case,(32,0))
        verdict = 1
        if case in ('single','COPY','REVIEW_VETO','REVIEW_SEND') or vec != 32 or (
                invalid and kind != 'REPLAY_REVIEW'):
            verdict = 0
        if case == 'WRONG_RUN':
            verdict = 2
        sp = 0x112ff8 if kind == 'REVIEW_STACK' else 0x113000
        state = ('TIMEOUT' if vec == 40 else 'DENIED' if vec != 32 else
                 'ACCEPT' if seen == 51 and verdict == 1 and not invalid and
                 sp == 0x113000 else 'REJECT')
        assert frame(0x100600,6,state,verdict,vec,err,sp)[15] == 0x909
    else:
        assert mem(0x100600,128) == bytes(128)
    receiver = frame(0x100380,-2,'ACCEPT',2*wanted)
    assert receiver[14:] == (0x600d,wanted)
    assert unpack('<7Q',mem(receiver[11],56)) == receiver[:7]
