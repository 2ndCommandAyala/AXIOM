"""One fixed guest translator. Vary only a separate 16-byte input record."""
from dataclasses import dataclass
from itertools import product
from struct import pack,unpack
from dual_test import ERROR,NONE
from operator import add,sub,mul

BASE=0x23c0
ATOMS='x0123456789'
OPS={'+':(2,add),'-':(3,sub),'*':(4,mul)}
BAD_READ=('INPUT_WRITE','INPUT_EXEC','DIRECT_WRITE')
CONTROLS=(*BAD_READ,'INPUT_REUSE','INPUT_COPY','INPUT_BOTH','GEN_DRIFT','GEN_EARLY',
          'GEN_SPIN','GEN_WRITE','GEN_EXEC','BAD_DIRECT','EMIT_CRASH','EMIT_STALL')


@dataclass(frozen=True)
class Expression:
    raw: bytes=b'(* x 2)'
    invalid: bool=False
    length: int|None=None

    def image(self,original):
        data=bytearray(original)
        n=len(self.raw) if self.length is None else self.length
        assert len(self.raw)<=15
        data[BASE:BASE+16]=bytes([n])+self.raw.ljust(15,b'\0')
        assert len(data)==len(original) and data[:BASE]==original[:BASE]
        assert data[BASE+16:]==original[BASE+16:]
        return data

    def expected(self):
        text=self.raw.decode()
        a,b=text[3],text[5]
        op,fn=OPS[text[1]]
        def symbol(s):
            return 1 if s=='x' else int(s)+5
        def value(s,x):
            return x if s=='x' else int(s)
        compact=[3,symbol(a),symbol(b),op]+[0]*47
        code=[value(a,65536),value(b,65536),0x20000+ord(text[1])]
        ys=[fn(value(a,x),value(b,x)) for x in range(51)]
        return compact,code,[y if 0<=y<=65535 else ERROR for y in ys]


def run(session,original):
    assert original[BASE:BASE+16]==b'\x07(* x 2)'+bytes(8)
    assert original[0x2300]==143
    session('default')
    session('max',cpu='max',memory=128)
    session('low',memory=8)
    for kind in CONTROLS:
        session(kind,inject=kind)
    invalid=[b'',b'(',b'(+ x 3',b'(+ x 3) ',b'(+ x 33)',b'(/ x 2)',b'(? x 1)',
             b'(x x 1)',b'(+ y 1)',b'(+ x y)',b'(+ X 1)',b'(+ 1 X)',b'(+ x :)',
             b'(+ / 1)',b'(+ x /)',b'(+ : x)',b'(+ \x00 x)',b'(+ x \xff)',
             b'[+ x 1)',b'(+ x 1]',b'(+\tx 1)',b'(+ x\n1)',b'(+ 1 2)\0x']
    cases=[Expression(s,True) for s in invalid]
    cases.extend(Expression(b'(+ x 1)',True,n) for n in (0,1,6,8,15,255))
    cases.append(Expression(b'(+ x 1)'+bytes(7)+b'x',True,7))
    for i,case in enumerate(cases):
        session(f'invalid-{i}',probe=case)
    errors=0
    count=0
    for op,a,b in product(OPS,ATOMS,ATOMS):
        case=Expression(f'({op} {a} {b})'.encode())
        errors+=case.expected()[2].count(ERROR)
        session(f'expr-{count}',probe=case)
        count+=1
    print(f'{count} distinct expressions; {51*count} answers; {errors} underflows; '
          f'{len(cases)} invalid frames; {len(CONTROLS)} controls')


def check_translation(image,probe,kind,lines,field,mem):
    case=probe or Expression()
    assert lines[4]=='COMPONENTS 3 OK' and mem(0xc000,12288)==image[0x4c00:0x7c00]
    assert mem(0x9fc0,16)==image[BASE:BASE+16]
    for addr in (0x110000,0x112000,0x114000,0x115000):
        assert mem(addr,4096)==bytes(4096),(lines,addr)
    flags=unpack('<4Q',mem(0x100650,32))
    if case.invalid:
        assert lines[5:]==['HALT EXPRESSION'] and field('RSP')==0x20000
        assert flags==(0,)*4 and mem(0x100300,256)==bytes(256)
        assert mem(0x100b00,128)==bytes(128) and mem(0x100500,256)==bytes(256)
        return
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
    words,code,results=case.expected()
    if kind in (*BAD_READ,'INPUT_BOTH','GEN_DRIFT','BAD_DIRECT','EMIT_CRASH','EMIT_STALL'):
        assert phase==2 and gen==(0,)*6 and where==NONE,(lines,phase,gen)
        assert mem(0x100c00,512)==bytes(512) and output==bytes(256)
        assert lines[-2]=='GENERATED REFUSED'
        if kind in BAD_READ:
            f=direct if kind=='DIRECT_WRITE' else first
            assert f[0]==14 and f[1]==(21 if kind=='INPUT_EXEC' else 7)
            assert f[10]==(0x115002 if kind=='INPUT_WRITE' else 0x115000)
        elif kind=='INPUT_BOTH':
            assert result[0]==1 and mem(0x100810,204)==mem(0x100910,204)
            assert mem(0x10081c,4)==pack('<I',2)
        elif kind=='GEN_DRIFT':assert mem(0x100810,204)!=mem(0x100910,204)
        elif kind=='BAD_DIRECT':assert result[:2]==(3,34)
        else:assert direct[0]==(6 if kind=='EMIT_CRASH' else 40) and result[0]==0
        return
    assert result==(1,NONE,0),(case,lines,result)
    for i,f in enumerate((first,direct)):
        assert (f[0],f[3],f[5],f[7])==(32,0x33,0x113000,0)
        assert list(unpack('<51I',mem(0x100810+i*256,204)))==words,(case,lines)
    assert first[14]==direct[14] and first[14]>0
    assert gen[:5]==(1,0,3,2,1),(case,lines,gen)
    assert gen[5]&~0x60==(1<<63)|0x114005
    assert mem(0x100c00,512)==pack('<3I',*code).ljust(512,b'\0')
    assert frame[3]==0x33 and frame[5]==0x113000
    if kind in ('INPUT_REUSE','GEN_EARLY','GEN_SPIN','GEN_WRITE','GEN_EXEC'):
        assert phase==5 and output==bytes(256) and lines[-2]=='GENERATED INCOMPLETE'
        assert frame[:2]=={'INPUT_REUSE':(14,4),'GEN_WRITE':(14,7),'GEN_EXEC':(14,21),
                           'GEN_EARLY':(32,0),'GEN_SPIN':(40,0)}[kind]
        if frame[0]==14:assert frame[10]==(0x115002 if kind=='INPUT_REUSE' else 0x114000)
        return
    assert phase==3 and where==NONE and lines[-2]=='GENERATED MATCH 51',(lines,phase,where)
    assert frame[0]==32 and frame[7]==0 and frame[14]==51
    assert unpack('<QQ',output[:16])==(51,0) and output[240]==1
    assert list(unpack('<51I',output[16:220]))==results,(case,lines)
