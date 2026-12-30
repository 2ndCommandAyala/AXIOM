"""A Python list of operators is the independent history oracle."""
from dataclasses import dataclass
from itertools import product
from struct import pack,unpack
from nested_test import (Tree,DEFAULT,render,shapes,numeric,check_nested,
                         run as mixed,run_values)
from cursor_test import CONTROLS,INVALID_STREAM,refused

OFFSET=0x22a0
RULE=b'(let a (at x) (let b (* 16 s) (: (+ x 1) (if0 (- a 32) b (if0 (- a 40) b (if0 (- a 41) (+ (* 16 u) (+ t 1)) (if0 (- a 42) (+ (* 4 b) 48) (if0 (- a 43) (+ (* 4 b) 16) (if0 (- a 45) (+ (* 4 b) 32) (+ b (if0 (- 120 a) 1 (- a 43))))))))))))'


def receipt(raw):
    saved=[]
    words=[]
    for ch in raw:
        emit=0
        if ch in '+-*':
            saved.append('+-*'.index(ch)+1)
        elif ch==')':
            emit=saved.pop()+1
        elif ch=='x':
            emit=1
        elif ch.isdigit():
            emit=int(ch)+5
        else:
            assert ch in ' ('
        assert len(saved)<=4
        state=sum(k*4**j for j,k in enumerate(reversed(saved)))
        words.append(16*state+emit)
    return pack('<I'+'H'*len(words),len(words),*words).ljust(128,b'\0')


@dataclass(frozen=True)
class Probe:
    rule: bytes
    prefix: int=0
    status: int=0
    length: int|None=None
    valid: bool=False

    def image(self,original):
        data=bytearray(original)
        assert 0<len(self.rule)<=239
        n=self.length if self.length is not None else len(self.rule)
        data[OFFSET:0x2390]=bytes([n])+self.rule.ljust(239,b'\0')
        assert data[:OFFSET]==original[:OFFSET] and data[0x2390:]==original[0x2390:]
        return data


FAULTS={**CONTROLS,'ORDER_STALE':0,'ORDER_MID':6,'ORDER_OVERSIZE':0,
        'ORDER_HIGH':0,'ORDER_RESIDUE':13}
LATE=('LATE_AT','LATE_STATE','LATE_PAIR')


def run(session,full):
    if full:
        mixed(session)
        run_values(session)
        return
    session('reference')
    session('left',probe=Tree(('-',('-',9,2),1)))
    session('right',probe=Tree(('-',9,('-',2,1))))
    session('max-rule',probe=Probe(RULE.ljust(239),valid=True))
    for kind in (*INVALID_STREAM,*FAULTS,*LATE):
        session(kind,inject=kind)
    for n in (240,255):
        session(f'oversized-{n}',probe=Probe(RULE,status=1,length=n))
    for i,source in enumerate((b'(: 1)',b'(: 1 2 3)',b'(: 1 2',b'(: 1 v)',b'(:1 2)')):
        session(f'syntax-{i}',probe=Probe(source,status=2))
    for name,old,new,n in [
            ('no-pair',b'(:',b'(+',0),('skip',b'(+ x 1)',b'(+ x 2)',0),
            ('stall',b'(+ x 1)',b'x',0),('wrong-read',b'(at x)',b'(at n)',0),
            ('underflow',b'32) b',b'32) 0',2),('wrong-first',b'b) 32)',b'b) 16)',1),
            ('wrong-inner',b'b) 48)',b'b) 32)',4),('lost-parent',b'16 u',b'16 0',9),
            ('wrong-pop',b'(+ t 1)',b'(+ t 0)',9),('outer-instead',b'(+ t 1)',b'(+ u 1)',9),
            ('stale-stack',b'16 u',b'16 s',9),('early-output',b'a 40) b',b'a 40) 1',0),
            ('silent-x',b'120 a) 1',b'120 a) 0',6),('bad-digit',b'(- a 43))))',b'(- a 44))))',8),
            ('bad-parent',b'(* 4 b) 48',b'(* 3 b) 48',4)]:
        assert RULE.count(old)==1,(name,old)
        session(name,probe=Probe(RULE.replace(old,new),n))
    session('double-pair',probe=Probe(b'(let a (at x) (: 1 (: 1 0)))'))
    session('silent-read',probe=Probe(b'(: 1 0)'))
    session('pair-overflow',probe=Probe(b'(let a (at x) (: 1 4096))'))
    states={0}
    for ops in product('+-*',repeat=4):
        tree='x'
        for i,op in enumerate(reversed(ops)):
            tree=(op,tree,i+1)
        raw=render(tree)
        words=unpack('<61H',receipt(raw)[4:126])
        states.update(w>>4 for w in words[:len(raw)])
        session('ops-'+''.join(ops),probe=Tree(tree))
    assert len(states)==121
    print('81 four-operator sequences; 121 distinct pending stacks including empty')


def check_order(image,probe,kind,lines,field,mem,*,module_offset=None):
    rule=RULE
    if isinstance(probe,Probe) and probe.valid:
        rule=probe.rule
        probe=None
    if isinstance(probe,Probe) or kind in (*INVALID_STREAM,*FAULTS,*LATE):
        refused(probe,'LATE_AT' if kind in LATE else kind,lines,field,mem,
                history=receipt,controls=FAULTS)
        return
    offset,width=OFFSET,1
    if module_offset is not None:
        offset,width=module_offset+14,2
        size=int.from_bytes(image[offset:offset+width],'little')
        assert 0<size<=512
        rule=image[offset+width:offset+width+size]
    else:
        assert image[OFFSET+1:OFFSET+1+len(rule)]==rule
    raw=render(probe.tree if probe else DEFAULT)
    if kind is None and (probe is None or probe.invalid is None):
        for i in (0,1):
            trail=mem(0x100400+i*128,128)
            assert trail==receipt(raw),(lines,i,trail.hex(),mem(0x100300+i*128,128).hex())
            assert unpack('<Q',mem(0x100370+i*128,8))[0]>>32==len(raw)
        assert unpack('<Q',mem(0x100170,8))[0]>>32==0
    check_nested(image,probe,kind,lines,field,mem,rule_size=len(rule),rule_offset=offset,rule_width=width)
