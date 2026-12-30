"""Independent source-tree semantics, exact token and lazy-operation checks."""
from dataclasses import dataclass
from struct import pack,unpack
import random
from dual_test import ERROR,NONE,check_dual

DEFAULT = ('if0','x',0,('-','x',1))
DENY = ('NO_TEST','NO_END','NO_ELSE','DOUBLE_ELSE','ORPHAN','WIDE_MARK',
        'EMPTY_YES','EXTRA_NO','BAD_HIDDEN','BORROW')


def render(t):
    if not isinstance(t,tuple):
        return str(t)
    return '('+' '.join(map(render,t))+')'


def encode(t):
    if t=='x':
        return [65536]
    if isinstance(t,int):
        return [t]
    if t[0]=='if0':
        return encode(t[1])+[0x30000]+encode(t[2])+[0x40000]+encode(t[3])+[0x50000]
    return encode(t[1])+encode(t[2])+[0x20000+ord(t[0])]


def evaluate(t,x,ops):
    if t=='x':
        return x
    if isinstance(t,int):
        return t
    a=evaluate(t[1],x,ops)
    if t[0]=='if0':
        return evaluate(t[2] if a==0 else t[3],x,ops)
    b=evaluate(t[2],x,ops)
    ops[0]+=1
    value={'+':a+b,'-':a-b,'*':a*b}[t[0]]
    if not 0<=value<=65535:
        raise ArithmeticError
    return value


@dataclass(frozen=True)
class Branch:
    tree: object = DEFAULT
    raw: str | None = None
    status: int = 0

    def image(self,original):
        data=bytearray(original)
        assert data[0x2301:0x2301+data[0x2300]]==render(DEFAULT).encode()
        src=(self.raw if self.raw is not None else render(self.tree)).encode()
        assert len(src)<=128
        data[0x2300:0x2381]=bytes([len(src)])+src.ljust(128,b'\0')
        return data

    def outcomes(self):
        ops=[0]
        out=[]
        if not self.status:
            for x in range(51):
                try:
                    out.append(evaluate(self.tree,x,ops))
                except ArithmeticError:
                    out.append(ERROR)
        return out,ops[0]

    def expected(self):
        return self.outcomes()[0]


def run(session):
    session('default')
    session('max',cpu='max',memory=128)
    session('low',memory=8)
    for kind in (*DENY,'INVERT'):
        session(kind,inject=kind)
    bad=[('(if0 x 1)',2),('(if0 x 1 2 3)',2),('(if0x 0 1)',2),
         ('(if0 0 1 (/ x 2))',2),('(if0 1 65536 2)',4),
         ('(if0 0 x (+ 1))',2),('(if0 1 (- 0 1) 3) x',2),
         ('(i',2),('(if',2),('(if1 0 1 2)',2),('(if0 x 1 2',2),
         ('(if0 0 1 2)'.ljust(128),1),('(+ 0 '*12+'(if0 x 1 2)'+')'*12,3)]
    for i,(raw,code) in enumerate(bad):
        session(f'bad-{i}',probe=Branch(raw=raw,status=code))
    boom=('-',0,1)
    deep='x'
    for _ in range(12):
        deep=('if0',0,deep,1)
    trees=[deep,('if0',0,'x',boom),('if0',1,boom,'x'),('if0',65535,boom,0),
           ('if0','x',boom,17),('if0','x',17,boom),('if0',boom,1,2),
           ('if0',('-',50,'x'),65535,'x'),('if0',('*','x',0),1,('+',65535,1)),
           ('if0','x',('if0',1,boom,9),('if0',0,7,boom)),
           ('if0',('if0','x',0,1),11,22),
           ('+',5,('if0','x',3,('*',2,'x'))),
           ('-',('if0','x',50,45),('if0','x',3,4)),
           ('if0',0,('if0',0,9,boom),('if0',boom,boom,boom)),
           ('if0',1,('if0',boom,boom,boom),('if0',1,boom,9)),
           ('if0','x',0,('+',65535,'x')),
           ('if0',0,1,('*',65535,65535)),('if0',0,('*',65535,65535),1)]
    rng=random.Random(0xA14)
    def tree(level):
        if not level or rng.randrange(4)==0:
            return rng.choice(['x','x',0,1,2,17,256,65535])
        op=rng.choice(['+','-','*','if0','if0'])
        return (op,*(tree(level-1) for _ in range(3 if op=='if0' else 2)))
    trees.extend(('if0',tree(2),tree(2),tree(2)) for _ in range(24))
    cases=[Branch(t) for t in trees]+[Branch(raw=' (  if0   x  00 ( - x 01 ) ) '),
                                      Branch(raw=render(DEFAULT).ljust(127))]
    for i,case in enumerate(cases):
        session(f'branch-{i}',probe=case)
    normal=[Branch()]*3+cases
    failures=sum(c.expected().count(ERROR) for c in normal)
    print(f'{len(normal)} full vectors; {51*len(normal)} paired inputs; {failures} arithmetic rejects; {len(bad)} invalid sources')


def check_branch(probe,kind,lines,field,mem,*,encoder=encode,denied=DENY):
    case=probe or Branch()
    assert field('RSP')==0x20000
    assert mem(0x114000,4096)==mem(0x110000,4096)==mem(0x112000,4096)==bytes(4096)
    checked,violation,n,peak,ran,flags=unpack('<6Q',mem(0x100b80,48))
    assert not violation and checked==(0 if kind in denied else 2 if case.status else 1),(case,lines)
    compiler=unpack('<16Q',mem(0x100b00,128))
    assert compiler[0]==32 and compiler[3]==0x33 and compiler[5]==0x113000
    assert ran==int(checked==1) and lines[-1]=='KERNEL READY64'
    expected,ops=case.outcomes()
    direct=list(unpack('<51I',mem(0x100910,204)))
    assert direct==expected+[0]*(51-len(expected)),(case,lines,direct[:5])
    assert unpack('<Q',mem(0x1003b8,8))[0]==case.status
    result,where=unpack('<2Q',mem(0x100a00,16))
    if not ran:
        assert flags==0 and mem(0x100300,128)==bytes(128)
        if kind in denied:
            assert result==0 and lines[-2]=='DUAL INCOMPLETE'
        else:
            assert compiler[7]==compiler[14]==case.status
            assert (result,where)==(2,NONE)
            assert lines[-2]==f'DUAL MATCH REJECTION={case.status:016X}'
        return
    code=encoder(case.tree)
    assert n==compiler[7]==len(code) and 1<=peak<=13
    assert mem(0x100c00,512)==pack(f'<{n}I',*code).ljust(512,b'\0')
    assert flags==(1<<63)|0x114025
    if kind=='INVERT':
        assert (result,where)==(3,0)
        assert lines[-2]=='DUAL MISMATCH X=0000000000000000'
        return
    check_dual(case,kind,lines[:4]+lines[5:],field,mem)
    vm_ops=unpack('<Q',mem(0x100370,8))[0]
    direct_ops=unpack('<Q',mem(0x1003f0,8))[0]
    assert vm_ops==ops,(case,vm_ops,ops)
    assert direct_ops==ops,(case,direct_ops,ops)
