"""Read-only in-guest fallback. Inspect both attempt records via QMP."""
from dataclasses import dataclass
from struct import unpack
from retry_image import MANAGER,PRIOR,OFFSET,PAGE,module
from module_test import ALT,RULE
from order_test import check_order
from nested_test import Tree,DEFAULT,shapes,numeric,label,render

LAST=ALT.replace(b'(+ t 1)',b'(if0 u t (+ t 1))')
BAD=ALT.replace(b'b) 48)',b'b) 32)')


@dataclass(frozen=True)
class Pair:
    first: bytes=ALT
    second: bytes=RULE
    winner: int=1
    tree: object=DEFAULT
    damage: tuple=()

    def image(self,original):
        data=Tree(self.tree).image(original)
        for slot,rule in ((OFFSET,self.first),(PRIOR,self.second)):
            data[slot:slot+PAGE]=module(rule) if rule else bytes(PAGE)
        for pos in self.damage:
            data[pos]^=1
        return data


@dataclass(frozen=True)
class Damage:
    address: int
    def image(self,original):
        data=bytearray(original)
        data[self.address]^=1
        return data


# phase, timer arms, samples in the rejected output, offending vector.
FAULTS={'RETRY_DIRECT':(2,3,0,40),'RETRY_CRASH':(2,3,0,6),
        'RETRY_SPIN':(5,4,34,40),'RETRY_FAULT':(5,4,34,14),
        'RETRY_WRONG':(4,4,51,32),'GEN_SPIN':(5,4,0,40),
        'EMIT_STALL':(2,3,0,40)}


def run(session,full,original):
    assert Pair().image(original)==original
    if full:
        for i,(shape,n) in enumerate(shapes(4)[1:]):
            session(f'candidate-{i}',probe=Pair(tree=label(shape,i)))
        for i,(shape,n) in enumerate(shapes(4)[1:]):
            session(f'retry-{i}',probe=Pair(LAST,RULE,2,numeric(shape,i)))
        print('485 mixed candidate and 485 numeric fallback shapes; 49,470 outcomes')
        return
    session('candidate')
    session('fallback',probe=Pair(BAD,winner=2))
    session('last',probe=Pair(LAST,winner=2))
    session('stop',probe=Pair(BAD,b'(',0))
    for kind in (*FAULTS,'RETRY_DIRTY','ARM_B'):
        session(kind,inject=kind)
    for addr in (MANAGER,PRIOR-1,0x23ac,0x4c10):
        session(f'corrupt-{addr}',probe=Damage(addr))
    session('bad-input',probe=Tree(invalid=b'(+ 2)'))
    for name,changes,win in (
            ('damaged-candidate',(OFFSET+19,),2),
            ('damaged-checksum',(OFFSET+8,),2),
            ('damaged-padding',(OFFSET+PAGE-1,),2),
            ('damaged-prior',(PRIOR+19,),1),
            ('both-damaged',(OFFSET+19,PRIOR+19),0),
            ('prior-as-code',(OFFSET+8,PRIOR+4),0)):
        session(name,probe=Pair(winner=win,damage=changes))
    # All 36 pairs: either the candidate wins without consulting the
    # prior, the prior wins after exactly one refusal, or neither wins.
    rules=(ALT,RULE,b'',b'(',BAD,LAST)
    for i,a in enumerate(rules):
        for j,b in enumerate(rules):
            win=1 if i<2 else 2 if j<2 else 0
            session(f'pair-{i}-{j}',probe=Pair(a,b,win))
    for i,s in enumerate((b'65536',b'(at '*13+b'x'+b')'*13,b'(: 1 0)',b'x'*512)):
        session(f'language-{i}',probe=Pair(s,winner=2))


def check_retry(image,probe,kind,lines,field,mem):
    p=probe or Pair(winner=0 if kind in ('GEN_SPIN','EMIT_STALL') else
                    2 if kind in FAULTS else 1)
    assert mem(0x10000,PAGE)==image[MANAGER:PRIOR]
    assert mem(0x11000,PAGE)==image[PRIOR:PRIOR+PAGE]
    assert mem(0xf000,PAGE)==image[OFFSET:OFFSET+PAGE]
    assert field('RSP')==0x20000
    for addr in (0x110000,0x112000,0x114000,0x115000):
        expected=bytearray(PAGE)
        if addr==0x112000 and kind=='RETRY_DIRTY':expected[1]=1
        assert mem(addr,PAGE)==expected
    audit=unpack('<40I',mem(0x100f00,160))
    first,last=audit[8:24],audit[24:40]
    if isinstance(p,(Damage,Tree)) or kind in ('RETRY_DIRTY','ARM_B'):
        halt='COMPONENT' if isinstance(p,Damage) else 'EXPRESSION' if isinstance(p,Tree) else (
             'CLEANUP' if kind=='RETRY_DIRTY' else 'TASK')
        assert lines[-1]=='HALT '+halt and 'TRY PRIOR' not in lines,(lines,audit)
        assert not audit[2] and 'GENERATED MATCH 51' not in lines
        if kind!='RETRY_DIRTY':assert mem(0x100500,256)==bytes(256)
        return
    attempts=1 if p.winner==1 else 2
    slot=0xf000 if attempts==1 else 0x11000
    assert audit[:3]==(slot,attempts,p.winner),(lines,audit)
    assert lines.count('TRY CANDIDATE')==1 and lines.count('TRY PRIOR')==attempts-1
    assert lines.count('GENERATED MATCH 51')==int(bool(p.winner))
    assert first[0]==0xf000
    if attempts==1:
        assert not any(last)
    else:
        assert last[0]==0x11000 and first[1]!=3
    raw=render(p.tree)
    if kind in FAULTS:
        phase,arms,count,vector=FAULTS[kind]
        for rec in (first,last) if not p.winner else (first,):
            assert rec[1:4]==(phase,arms,count) and rec[8]==vector,(kind,lines,rec)
            assert rec[4]==(50 if kind=='RETRY_WRONG' else 0xffffffff)
    for rec,rule,base in zip((first,last)[:attempts],(p.first,p.second),(OFFSET,PRIOR)):
        if not rule or any(base<=pos<base+PAGE for pos in p.damage):
            assert not any(rec[1:]),rec
        elif rule==b'(':
            assert rec[1:4]==(2,2,0) and rec[9]==rec[11]==2,rec
    if p.first in (BAD,LAST):
        prefix=4 if p.first==BAD else len(raw)-1
        assert first[1:4]==(2,3,0) and first[10:12]==(6,6) and first[-2:]==(prefix,prefix),(p,first)
    if p.winner:
        offset=OFFSET if p.winner==1 else PRIOR
        win=first if p.winner==1 else last
        assert win[1:5]==(3,4,51,0xffffffff) and win[5:9]==(32,)*4,(lines,win)
        assert win[-2:]==(len(raw),len(raw))
        flags=unpack('<4Q',mem(0x100680,32))
        read=(1<<63)|slot|0x25
        assert flags==(0,read,read,0),(flags,lines)
        check_order(image,Tree(p.tree),None,lines,field,mem,module_offset=offset)
        cost={' ':3,'(':4,')':8,'*':8,'+':9,'-':10,'x':10}
        alt=(p.first if p.winner==1 else p.second)==ALT
        expected=sum(cost.get(ch,11)+int(alt) for ch in raw)
        assert win[12:14]==(expected,expected),(win,expected)
    else:
        assert lines[-1]=='HALT NO_RULE' and last[1]!=3
        assert mem(0x100100,0xe00)==bytes(0xe00)
