"""Cross-check both guest implementations against a host tree oracle."""
from dataclasses import dataclass
from struct import unpack
import random
from rule_test import Probe, evaluate, source

ERROR = 65536
NONE = (1<<64)-1


@dataclass(frozen=True)
class Example:
    tree: object = ('*','x',2)
    raw: str | None = None
    status: int = 0

    def image(self, original):
        return Probe(self.raw if self.raw is not None else source(self.tree)).image(original)

    def expected(self):
        if self.status:
            return []
        results = []
        for x in range(51):
            try:
                results.append(evaluate(self.tree,x))
            except ArithmeticError:
                results.append(ERROR)
        return results


def run(session):
    session('default')
    session('max',cpu='max',memory=128)
    session('low',memory=8)
    trees = [
        'x', 0, 65535, ('+', 'x', 'x'), ('-', 50, 'x'),
        ('-', 'x', 25), ('*', 'x', 1311), ('*',65535,65535),
        ('+',65535,'x'), ('-',65535,('-',65535,'x')),
        ('*',0,('+',65486,'x')), ('+',65535,1), ('-',0,1),
        ('+',('*','x',20),('-',50,'x')),
    ]
    rng = random.Random(0xA12)
    def make(n):
        if not n or rng.random() < 0.25:
            return rng.choice(['x','x',0,1,2,9,50,127,256,65535])
        return (rng.choice(['+','-','*']),make(n-1),make(n-1))
    trees.extend((rng.choice(['+','-','*']),make(2),make(2)) for _ in range(24))
    nested = ('*','x',2)
    for _ in range(11):
        nested = ('+',0,nested)
    assert source(nested)=='(+ 0 '*11+'(* x 2)'+')'*11
    examples = [Example(t) for t in trees] + [
        Example(raw='  (  *   x    00002 )  '),
        Example(raw='(* x 2)'.ljust(127)),
        Example(nested),
    ]
    for i,e in enumerate(examples):
        session('tree-'+str(i),probe=e)
    bad = [('',2),('  ',2),('()',2),('(+ x)',2),('(* x 2 3)',2),
           ('x0',2),('(+x x)',2),('(+ x 2))',2),('(+ x 2) x',2),
           ('(/ x 1)',2),('(* 2x)',2),('(* x\t2)',2),('x\0',2),
           ('\xff',2),('(- 0 1) extra',2),('(+ (- 0 1) 65536)',4),
           ('65536',4),('9'*127,4),('(+ 0 '*13+'x'+')'*13,3),('x'.ljust(128),1)]
    for i,(raw,code) in enumerate(bad):
        session('invalid-'+str(i),probe=Example(raw=raw,status=code))
    for name in ('VM_WRONG','BAD_DIRECT','EMIT_ERROR','BAD_STATUS','SHORT',
                 'STUCK','READ_OTHER','SEND','BAD_INDEX','BAD_VALUE'):
        session(name,inject=name)
    valid = [Example()]*3+examples
    errors = sum(e.expected().count(ERROR) for e in valid)
    print(f'{len(valid)} full vectors, {len(valid)*51} input pairs, {errors} arithmetic rejections, {len(bad)} invalid sources')


def check_dual(probe,kind,lines,field,mem):
    assert len(lines)==8 and lines[-1]=='KERNEL READY64',lines
    assert field('RSP')==0x20000 and field('CR0')&8
    assert mem(0x110000,4096)==mem(0x112000,4096)==bytes(4096)
    gates=mem(0xa000,41*16)
    assert [i for i in range(41) if gates[16*i+5]&0x60]==[32,34]
    assert gates[33*16:34*16]==bytes(16) and gates[40*16+5]==0x8e
    case=probe or Example()
    left=case.expected()
    right=left.copy()
    status=[case.status]*2
    where=NONE
    traps={'STUCK':(40,0),'READ_OTHER':(14,5),'SEND':(13,266)}
    protocol=kind in ('BAD_INDEX','BAD_VALUE')
    if kind=='VM_WRONG':
        left[50]^=1
        where=50
    elif kind=='BAD_DIRECT':
        right[34]+=1
        where=34
    elif kind=='EMIT_ERROR':
        right=[ERROR]*51
        where=0
    elif kind=='BAD_STATUS':
        status[1]=2
        right=[]
    elif kind=='SHORT':
        right.pop()
    elif protocol or kind in traps:
        right=[]
        status[1]=6 if protocol else 0
    incomplete=protocol or kind=='SHORT' or kind in traps
    for i,values in enumerate((left,right)):
        buf=mem(0x100800+256*i,256)
        assert unpack('<QQ',buf[:16])==(len(values),int(i==1 and protocol)),(case,lines)
        assert list(unpack('<51I',buf[16:220]))==values+[0]*(51-len(values)),(case,i,lines)
        assert unpack('<Q',buf[240:248])[0]==int(not(i and incomplete))
        f=unpack('<16Q',mem(0x100300+128*i,128))
        v,err,ip,cs,flags,sp,ss,actual,code,stack,cr2,saved,used,page,_,_=f
        expected=traps.get(kind,(32,0)) if i else (32,0)
        assert (v,err)==expected and actual==status[i],(case,f,lines)
        assert (cs,ss,flags&0x3200,sp)==(0x33,0x3b,0x200,0x113000)
        assert 0x110000<=ip<0x111000 and saved==(0x20000 if v in (32,40) else 0x1d000)-56
        assert code==0x110005 and stack==(1<<63)|0x112007
        assert used==code|0x20 and page==stack|(0x20 if case.status==1 else 0x60)
        if v==14:
            assert cr2==field('CR2')==0x100810
        if i:
            assert unpack('<7Q',mem(saved,56))==f[:7]
    count=0
    if incomplete:
        result,message=0,'INCOMPLETE'
    elif where!=NONE:
        result,message=3,f'MISMATCH X={where:016X}'
    elif status[0]!=status[1]:
        result,message=3,'MISMATCH STATUS'
    elif case.status:
        result,message=2,f'MATCH REJECTION={case.status:016X}'
    else:
        count=left.count(ERROR)
        result,message=1,f'MATCH 51 ARITHMETIC={count:016X}'
    assert unpack('<3Q',mem(0x100a00,24))==(result,where,count),(case,lines)
    assert lines[-2]=='DUAL '+message,lines
