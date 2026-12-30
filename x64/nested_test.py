"""Host tree oracle, input isolation, explicit refusal and traversal controls."""
from dataclasses import dataclass
from functools import lru_cache
from itertools import cycle,product
from struct import pack,unpack
from bind_test import Binding,encode,render
from dual_test import ERROR,NONE
from translate_test import BASE,CONTROLS,BAD_READ

DEFAULT=('-',('*','x',2),3)
INDEX={'+':2,'-':3,'*':4}
EXTRA=('WALK_DIRECT','WALK_VM')


@dataclass(frozen=True)
class Tree:
    tree: object=DEFAULT
    invalid: bytes|None=None
    length: int|None=None

    def image(self,original):
        raw=render(self.tree).encode() if self.invalid is None else self.invalid
        n=self.length if self.length is not None else len(raw)
        assert len(raw)<=63
        data=bytearray(original)
        data[BASE:0x2400]=bytes([n])+raw.ljust(63,b'\0')
        assert data[:BASE]==original[:BASE] and data[0x2400:]==original[0x2400:]
        return data


@lru_cache(None)
def shapes(depth):
    # Leaves are None. Ordered pairs distinguish left and right.
    out=[(None,0)]
    if depth:
        for (a,n),(b,m) in product(shapes(depth-1),repeat=2):
            if n+m<10:
                out.append(((a,b),1+n+m))
    return out


def label(shape,i):
    ops=cycle(('+','-','*')[i%3:]+('+','-','*')[:i%3])
    leaves=cycle(['x',i%10,'x',9,0,1,7,4])
    def fill(t):
        if t is None:
            return next(leaves)
        return next(ops),fill(t[0]),fill(t[1])
    return fill(shape)


def compact(tree):
    if tree=='x':return [1]
    if isinstance(tree,int):return [tree+5]
    return compact(tree[1])+compact(tree[2])+[INDEX[tree[0]]]


def run(session):
    session('default')
    session('max',cpu='max',memory=128)
    session('low',memory=8)
    for kind in (*CONTROLS,*EXTRA):
        session(kind,inject=kind)
    bad=[b'',b'x',b'(+ 1 2) ',b'(+ 1 2',b'(+ 12 3)',b'(+ x (* 2))',
         b'(+ x (* 2 3 4))',b'(+ x (/ 2 3))',b'(- (x 1 2) 3)',b'(+ 9 (* x y))',
         b'(- 1 (- x 2)',b'(- 1 (- x 2)))',b'(*  x 2)',b'( + x 2)',
         b'(+ x\t1)',b'(+ x\x001)',b'(+ x \xff)',b'(+ x 1)(+ 2 3)',
         b'(+ x 1)xxx',b'(* 1 (- 2 3) )',b'(+ x (',b'(+ x (1',
         b'(+ x '*5+b'1'+b')'*5,b'(* 2 3)'.ljust(62),b'('*61]
    cases=[Tree(invalid=s) for s in bad]
    cases.extend(Tree(invalid=b'(* x 2)',length=n) for n in (0,1,6,8,61,62,63,64,255))
    cases.append(Tree(invalid=b'(* x 2)'+bytes(55)+b'x',length=7))
    for i,case in enumerate(cases):
        session(f'invalid-{i}',probe=case)
    square=('*','x','x')
    fourth=('*',square,square)
    under=('-',0,1)
    edges=[('+','x',1),('-',9,'x'),('*','x',2),('-',1,('-',2,3)),
           ('-',('-',9,2),1),('-',9,('-',2,1)),('*',under,0),('*',0,under),
           fourth,('*',0,fourth),('*',fourth,0),('-',fourth,fourth),
           ('+',square,('*',square,'x')),('-',('*',7,8),('+',9,1))]
    for a,b in product('+-*',repeat=2):
        edges.extend([(a,(b,'x',3),7),(a,7,(b,3,'x'))])
    for i,t in enumerate(edges):
        session(f'edge-{i}',probe=Tree(t))
    patterns=shapes(4)[1:]
    counts=[0]*11
    errors=0
    for i,(shape,n) in enumerate(patterns):
        t=label(shape,i)
        assert 1<=n<=10 and len(render(t))==6*n+1
        counts[n]+=1
        session(f'shape-{i}',probe=Tree(t))
        errors+=Binding(t).expected().count(ERROR)
    assert all(counts[1:])
    print('shape counts by operator count:',counts[1:])
    print(f'{len(patterns)} ordered shapes; {len(patterns)*51} outputs; {errors} arithmetic errors in shape sweep')
    print(f'{len(edges)} edge runs; {len(cases)} bad records; {len(CONTROLS)+len(EXTRA)} controls; 3 baselines')


def check_nested(image,probe,kind,lines,field,mem,*,rule_size=90,rule_offset=0x2300,rule_width=1):
    case=probe or Tree()
    assert int.from_bytes(image[rule_offset:rule_offset+rule_width],'little')==rule_size
    assert lines[4]=='COMPONENTS 3 OK'
    assert mem(0xc000,12288)==image[0x4c00:0x7c00] and mem(0x9fc0,64)==image[BASE:0x2400]
    for addr in (0x110000,0x112000,0x114000,0x115000):
        assert mem(addr,4096)==bytes(4096),(lines,addr)
    flags=unpack('<4Q',mem(0x100650,32))
    if case.invalid is not None:
        assert lines[5:]==['HALT EXPRESSION'] and field('RSP')==0x20000,(case,lines)
        assert flags==(0,)*4 and mem(0x100300,256)==bytes(256)
        assert mem(0x100b00,128)==bytes(128) and mem(0x100500,256)==bytes(256)
        return
    code=encode(case.tree)
    n=len(code)
    binary=pack(f'<{n}I',*code)
    assert mem(0x100700,4)==pack('<I',n) and mem(0x100708,4*n)==binary,(case,lines)
    assert flags[2:]==(0,0)
    if kind=='INPUT_COPY':
        assert lines[-1]=='HALT TASK' and mem(0x100300,256)==bytes(256)
        return
    assert all((p&~0x60)==(1<<63)|0x115005 for p in flags[:2]),(lines,flags)
    assert lines[-1]=='KERNEL READY64' and field('RSP')==0x20000
    phase,where=unpack('<2Q',mem(0x100600,16))
    gen=unpack('<6Q',mem(0x100b80,48))
    frame=unpack('<16Q',mem(0x100100,128))
    first=unpack('<16Q',mem(0x100300,128))
    direct=unpack('<16Q',mem(0x100380,128))
    result=unpack('<3Q',mem(0x100a00,24))
    output=mem(0x100500,256)
    if kind in (*BAD_READ,*EXTRA,'INPUT_BOTH','GEN_DRIFT','BAD_DIRECT','EMIT_CRASH','EMIT_STALL'):
        assert phase==2 and gen==(0,)*6 and where==NONE,(lines,phase,gen)
        assert mem(0x100c00,512)==bytes(512) and output==bytes(256)
        assert lines[-2]=='GENERATED REFUSED'
        if kind in BAD_READ:
            f=direct if kind=='DIRECT_WRITE' else first
            assert f[0]==14 and f[1]==(21 if kind=='INPUT_EXEC' else 7)
            assert f[10]==(0x115002 if kind=='INPUT_WRITE' else 0x115000)
        elif kind=='INPUT_BOTH':
            assert result[0]==1 and mem(0x100810,204)==mem(0x100910,204)
            assert mem(0x100824,4)==pack('<I',2)
        elif kind in EXTRA:assert result[:2]==(3,1),(kind,lines,result)
        elif kind=='GEN_DRIFT':assert mem(0x100810,204)!=mem(0x100910,204)
        elif kind=='BAD_DIRECT':assert result[:2]==(3,34)
        else:assert direct[0]==(6 if kind=='EMIT_CRASH' else 40) and result[0]==0
        return
    assert result==(1,NONE,0),(case,lines,result)
    words=[n]+compact(case.tree)+[0]*(50-n)
    for i,f in enumerate((first,direct)):
        assert (f[0],f[3],f[5],f[7])==(32,0x33,0x113000,0)
        assert list(unpack('<51I',mem(0x100810+i*256,204)))==words,(case,lines)
    assert first[14]==direct[14] and first[14]>0
    assert gen[:3]==(1,0,n) and 2<=gen[3]<=5 and gen[4]==1,(case,lines,gen)
    assert gen[5]&~0x60==(1<<63)|0x114005
    assert mem(0x100c00,512)==binary.ljust(512,b'\0')
    assert frame[3]==0x33 and frame[5]==0x113000
    if kind in ('INPUT_REUSE','GEN_EARLY','GEN_SPIN','GEN_WRITE','GEN_EXEC'):
        assert phase==5 and output==bytes(256) and lines[-2]=='GENERATED INCOMPLETE'
        assert frame[:2]=={'INPUT_REUSE':(14,4),'GEN_WRITE':(14,7),'GEN_EXEC':(14,21),
                           'GEN_EARLY':(32,0),'GEN_SPIN':(40,0)}[kind]
        if frame[0]==14:assert frame[10]==(0x115002 if kind=='INPUT_REUSE' else 0x114000)
        return
    answers,ops=Binding(case.tree).outcomes()
    assert phase==3 and where==NONE and lines[-2]=='GENERATED MATCH 51',(lines,phase,where)
    assert frame[0]==32 and frame[7]==0 and frame[14]==ops,(case,ops,frame)
    assert unpack('<QQ',output[:16])==(51,0) and output[240]==1
    assert list(unpack('<51I',output[16:220]))==answers,(case,lines)


def numeric(shape,seed):
    # Make the leftmost path depend on x. Keep a conservative range
    # at every node, so no intermediate u16 operation can fail. Prefer
    # ordered subtraction and small multipliers where they are safe.
    def visit(node,index,variable):
        if node is None:
            if variable:
                return 'x',0,50
            k=1+index%9
            return k,k,k
        a,lo,hi=visit(node[0],index*2+1,variable)
        b,left,right=visit(node[1],index*2+2,False)
        if index%3==0 and lo>=right:
            return ('-',a,b),lo-right,hi-left
        if index%3==1 and left>=1 and hi*right<=1000:
            return ('*',a,b),lo*left,hi*right
        return ('+',a,b),lo+left,hi+right
    t,lo,hi=visit(shape,seed,True)
    assert 0<=lo<hi<=65535
    return t


def run_values(session):
    shapes_checked=0
    for i,(shape,n) in enumerate(shapes(4)[1:]):
        t=numeric(shape,i)
        answers,ops=Binding(t).outcomes()
        assert len(set(answers))==51 and ERROR not in answers and ops==n*51
        session(f'numeric-{i}',probe=Tree(t))
        shapes_checked+=1
    print(f'{shapes_checked} shapes with {shapes_checked*51} numeric results and zero arithmetic errors')
