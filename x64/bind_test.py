"""Scoped names: reference trees, lexical addresses and boundary controls."""
from dataclasses import dataclass
from struct import pack,unpack
import random
from branch_test import render,check_branch
from dual_test import ERROR

DEFAULT=('let','a',('+','x',1),('*','a','a'))
DENY=('FREE','MISSING_INIT','NO_BODY','TWO_BODIES','OPEN_NAME','ORPHAN_CLOSE',
      'TOO_FAR','HIGH_LOAD','STALE','HIDDEN_FREE','CROSS_ARM','CROSS_CLOSE',
      'NAME_BORROW','NAME_DEPTH')


def encode(t,names=()):
    if isinstance(t,int):
        return [t]
    if isinstance(t,str):
        return [65536 if t=='x' else 0x70000+names.index(t)]
    if t[0]=='let':
        return encode(t[2],names)+[0x60000]+encode(t[3],(t[1],)+names)+[0x80000]
    if t[0]=='if0':
        return encode(t[1],names)+[0x30000]+encode(t[2],names)+[0x40000]+encode(t[3],names)+[0x50000]
    return encode(t[1],names)+encode(t[2],names)+[0x20000+ord(t[0])]


def evaluate(t,env,ops):
    if isinstance(t,int):
        return t
    if isinstance(t,str):
        return env[t]
    if t[0]=='let':
        value=evaluate(t[2],env,ops)
        return evaluate(t[3],{**env,t[1]:value},ops)
    a=evaluate(t[1],env,ops)
    if t[0]=='if0':
        return evaluate(t[2] if a==0 else t[3],env,ops)
    b=evaluate(t[2],env,ops)
    ops[0]+=1
    value={'+':a+b,'-':a-b,'*':a*b}[t[0]]
    if not 0<=value<=65535:
        raise ArithmeticError
    return value


@dataclass(frozen=True)
class Binding:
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
                    out.append(evaluate(self.tree,{'x':x},ops))
                except ArithmeticError:
                    out.append(ERROR)
        return out,ops[0]

    def expected(self):
        return self.outcomes()[0]


def run(session):
    session('default')
    session('max',cpu='max',memory=128)
    session('low',memory=8)
    for kind in (*DENY,'SWAP_NAME','DIRTY_VM','DIRTY_DIRECT'):
        session(kind,inject=kind)
    bad=[('a',2),('(let a a a)',2),('(let a 1 b)',2),('(let x 3 x)',2),
         ('(let i 1 i)',2),('(let aa 1 aa)',2),('(let a 1 aa)',2),
         ('(+ (let a 1 a) a)',2),('(let a (let b 2 b) b)',2),
         ('(let a 1 (if0 0 a c))',2),('(if0 0 1 (let a b a))',2),
         ('(if0 0 (let a 1 a) a)',2),('(let a 1)',2),('(let a 1 2 3)',2),
         ('(l',2),('(le',2),('(let',2),('(let ',2),('(letx a 1 a)',2),
         ('(let a1 a)',2),('(let a 65536 a)',4),('(let a (- 0 1) b)',2),
         ('(let a 0 '*12+'(+ a 1)'+')'*12,3), (render(DEFAULT).ljust(128),1)]
    for i,(raw,code) in enumerate(bad):
        session(f'bad-{i}',probe=Binding(raw=raw,status=code))
    boom=('-',0,1)
    deep='a'
    for _ in range(11):
        deep=('let','b',2,deep)
    deep=('let','a','x',deep)
    tests=[deep,('let','h',65535,'h'),('let','a','x',('let','a',('+','a',1),'a')),
           ('let','a','x',('+',('let','a',7,'a'),'a')),
           ('let','a','x',('let','b',('+','a',1),('-', 'b','a'))),
           ('let','a',('let','a',5,'a'),('*','a','x')),
           ('let','a',boom,7),('let','a',('if0','x',boom,'x'),'a'),
           ('let','a','x',('if0','a',0,('-','a',1))),
           ('let','a',('-',1,'x'),('let','b',boom,'b')),
           ('if0',1,('let','a',boom,'a'),('let','a','x','a')),
           ('if0',0,7,('let','a',boom,('+','a',1))),
           ('let','a',('*',256,'x'),('*','a','a')),
           ('let','a',('+',1,2),('let','b',('if0','x',2,3),('*','a','b'))),
           ('let','a','x',('+',('let','a',('-',9,'a'),'a'),'a')),
           ('+',('let','a',7,'a'),('let','a',11,'a')),
           ('let','a',('+','x',1),7),('let','a',0,0),('if0','x',0,('-', 'x',1))]
    rng=random.Random(0xA15)
    def tree(n,names):
        if n==0 or rng.randrange(5)==0:
            return rng.choice([*names,'x',0,1,2,17,65535])
        op=rng.choice(['+','-','*','if0','let','let'])
        if op=='let':
            name=rng.choice('abc')
            return (op,name,tree(n-1,names),tree(n-1,names+[name]))
        return (op,*(tree(n-1,names) for _ in range(3 if op=='if0' else 2)))
    while len(tests)<51:
        t=('let','a',tree(2,[]),tree(3,['a']))
        if len(render(t))<=127 and t not in tests:
            tests.append(t)
    cases=[Binding(t) for t in tests]+[Binding(raw=' (  let  a ( + x 01 )  ( * a  a ) ) '),
                                        Binding(raw=render(DEFAULT).ljust(127))]
    for i,case in enumerate(cases):
        session(f'bind-{i}',probe=case)
    normal=[Binding()]*3+cases
    failures=sum(c.expected().count(ERROR) for c in normal)
    assert Binding().outcomes()==([(x+1)**2 for x in range(51)],102)
    print(f'{len(normal)} full vectors; {51*len(normal)} paired inputs; {failures} arithmetic rejects; {len(bad)} invalid sources')


def check_bind(probe,kind,lines,field,mem):
    case=probe or Binding()
    if kind not in ('SWAP_NAME','DIRTY_VM','DIRTY_DIRECT'):
        return check_branch(case,kind,lines,field,mem,encoder=encode,denied=DENY)
    assert field('RSP')==0x20000 and lines[-1]=='KERNEL READY64',lines
    assert mem(0x114000,4096)==mem(0x110000,4096)==mem(0x112000,4096)==bytes(4096)
    code=encode(DEFAULT)
    if kind=='SWAP_NAME':
        code[4]=65536
    checked,violation,n,peak,ran,flags=unpack('<6Q',mem(0x100b80,48))
    assert (checked,violation,n,peak,ran,flags)==(1,0,len(code),2,1,(1<<63)|0x114025)
    assert mem(0x100c00,512)==pack(f'<{n}I',*code).ljust(512,b'\0')
    for i,worker in enumerate(('DIRTY_VM','DIRTY_DIRECT')):
        buf=mem(0x100800+i*256,256)
        frame=unpack('<16Q',mem(0x100300+128*i,128))
        assert (frame[0],frame[3],frame[5])==(32,0x33,0x113000)
        if kind==worker:
            assert buf==pack('<QQ',0,1).ljust(256,b'\0') and frame[7]==6,(lines,frame)
        else:
            values=[x*(x+1) for x in range(51)] if i==0 and kind=='SWAP_NAME' else case.expected()
            assert unpack('<QQ',buf[:16])==(51,0) and frame[7]==0
            assert list(unpack('<51I',buf[16:220]))==values and buf[240]==1
    result,where=unpack('<2Q',mem(0x100a00,16))
    if kind=='SWAP_NAME':
        assert (result,where)==(3,0) and lines[-2]=='DUAL MISMATCH X=0000000000000000'
    else:
        assert result==0 and lines[-2]=='DUAL INCOMPLETE'
