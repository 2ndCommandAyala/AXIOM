"""Check source-order rule steps and independent supervisor dispatch."""
from dataclasses import dataclass
from struct import pack,unpack
from nested_test import (Tree,DEFAULT,render,shapes,numeric,check_nested,
                         run as mixed,run_values)
from dual_test import NONE

OFFSET=0x22d0
RULE=b'(let a (at x) (+ (* 256 (+ x 1)) (if0 (- a 32) 0 (if0 (- a 40) 15 (if0 (- a 41) 16 (if0 (- a 42) 4 (if0 (- a 43) 2 (if0 (- a 45) 3 (if0 (- 120 a) 1 (- a 43))))))))))'
SYMBOLS=" x+-*0123456789()"


def receipt(raw):
    steps=[256*(i+1)+SYMBOLS.index(ch) for i,ch in enumerate(raw)]
    return pack('<I'+'H'*len(steps),len(steps),*steps).ljust(128,b'\0')


@dataclass(frozen=True)
class Probe:
    rule: bytes
    prefix: int=0
    status: int=0
    length: int|None=None
    valid: bool=False

    def image(self,original):
        assert 0<len(self.rule)<=191
        data=bytearray(original)
        n=len(self.rule) if self.length is None else self.length
        data[OFFSET:0x2390]=bytes([n])+self.rule.ljust(191,b'\0')
        assert data[:OFFSET]==original[:OFFSET] and data[0x2390:]==original[0x2390:]
        return data


INVALID_STREAM=('AT_EMPTY','AT_BORROW','AT_WIDE','RETIRED_POSITION','RETIRED_COUNT')
CONTROLS={'CURSOR_EARLY':6,'CURSOR_SPIN':6,'CURSOR_WIDE':0,
          'CURSOR_INDEX':0,'CURSOR_REPLAY':6,'CURSOR_LATE':13}


def run(session,full):
    if full:
        mixed(session)
        run_values(session)
        return
    session('reference')
    for kind in (*INVALID_STREAM,'LATE_AT',*CONTROLS):
        session(kind,inject=kind)
    session('max-rule',probe=Probe(RULE.ljust(191),valid=True))
    session('oversized',probe=Probe(RULE,status=1,length=192))
    session('oversized-header',probe=Probe(RULE,status=1,length=255))
    session('lazy-read',probe=Probe(RULE.replace(b'(at x)',b'(if0 0 (at x) (at n))'),valid=True))
    for name,atom in [('prepared-position',b'p'),('prepared-count',b'r'),
                      ('prepared-kind',b'q'),('missing-index',b'(at)')]:
        session(name,probe=Probe(atom,status=2))
    for name,index in [('end',b'n'),('past',b'(+ n 1)'),('wide',b'65535'),
                       ('underflow',b'(- x 1)'),('last',b'(- n 1)'),
                       ('same-character',b'3'),('next',b'(+ x 1)')]:
        session(name,probe=Probe(RULE.replace(b'(at x)',b'(at '+index+b')')))
    for name,step,n in [('zero',b'0',0),('stall',b'x',0),('skip',b'(+ x 2)',0),
                        ('jump',b'n',0),('overshoot',b'255',0),('wrap',b'256',0),
                        ('late-stall',b'(if0 (- 12 x) x (+ x 1))',12),
                        ('late-skip',b'(if0 (- 12 x) 14 (+ x 1))',12)]:
        session(name,probe=Probe(RULE.replace(b'(+ x 1)',step),n))
    session('unread',probe=Probe(b'271'))   # correct proposal for ( but no read
    session('twice',probe=Probe(b'(let a (at x) (let b (at x) 271))'))
    session('wrong-token',probe=Probe(RULE.replace(b'40) 15',b'40) 16')))
    session('wrong-space',probe=Probe(RULE.replace(b'32) 0',b'32) 1'),2))
    session('wrong-close',probe=Probe(RULE.replace(b'41) 16',b'41) 0'),9))
    for n in range(1,11):
        shape=next(t for t,k in shapes(4) if k==n)
        session(f'length-{6*n+1}',probe=Tree(numeric(shape,n)))


def check_cursor(image,probe,kind,lines,field,mem):
    rule=RULE
    if isinstance(probe,Probe) and probe.valid:
        rule=probe.rule
        probe=None
    if isinstance(probe,Probe) or kind in (*INVALID_STREAM,'LATE_AT',*CONTROLS):
        refused(probe,kind,lines,field,mem)
        return
    assert image[OFFSET+1:OFFSET+1+len(rule)]==rule
    raw=render(probe.tree if probe else DEFAULT)
    if kind is None and (probe is None or probe.invalid is None):
        for i in (0,1):
            trail=mem(0x100400+i*128,128)
            assert trail==receipt(raw),(lines,i,trail.hex(),mem(0x100300+i*128,128).hex())
            assert unpack('<Q',mem(0x100370+i*128,8))[0]>>32==len(raw)
        assert unpack('<Q',mem(0x100170,8))[0]>>32==0
    check_nested(image,probe,kind,lines,field,mem,rule_size=len(rule),rule_offset=OFFSET)


def refused(probe,kind,lines,field,mem,*,history=receipt,controls=CONTROLS):
    assert lines[4]=='COMPONENTS 3 OK' and lines[-2:]==['GENERATED REFUSED','KERNEL READY64'],lines
    assert field('RSP')==0x20000
    for page in (0x110000,0x112000,0x114000,0x115000):
        assert mem(page,4096)==bytes(4096)
    assert mem(0x100500,256)==bytes(256) and mem(0x100b80,640)==bytes(640)
    assert unpack('<QQ',mem(0x100600,16))==(2,NONE)
    result=unpack('<3Q',mem(0x100a00,24))
    if kind in INVALID_STREAM or kind=='LATE_AT':
        # A malformed compiler result prevents the VM from starting.
        # A late injected AT is refused after both translators succeeded.
        full=history(render(DEFAULT))
        first=kind=='LATE_AT'
        assert mem(0x100400,256)==(full if first else bytes(128))+full
        meta=unpack('<6Q',mem(0x100610,48))
        assert result[0]==meta[0]==meta[4]==int(first)
        if not first:
            assert mem(0x100300,128)==bytes(128)
        return
    if probe and probe.status:
        assert result[:2]==(2,NONE) and mem(0x100400,256)==bytes(256)
        for frame in (0x100b00,0x100380):
            assert unpack('<Q',mem(frame+56,8))[0]==probe.status
        return
    n=probe.prefix if probe else controls[kind]
    assert result[0]==0,(probe,lines,result)
    stalled=kind=='CURSOR_SPIN'
    for i in (0,1):
        frame=unpack('<16Q',mem(0x100300+i*128,128))
        trail=mem(0x100400+i*128,128)
        assert trail==history(render(DEFAULT)[:n]),(probe,kind,i,trail.hex())
        assert frame[3]==0x33 and frame[0]==(40 if stalled else 32),(probe,i,frame)
        if not stalled:
            assert frame[7]==6
        buf=mem(0x100800+i*256,256)
        assert unpack('<QQ',buf[:16])==(0,int(not stalled)) and not any(buf[16:]),(probe,i,buf)
