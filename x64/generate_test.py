"""QMP observations of a fourth time-limited job fed by guest-generated data."""
from struct import pack,unpack
from bind_test import Binding,render,encode
from dual_test import ERROR,NONE

def word_source(*words):
    tree=0
    for i,w in reversed(list(enumerate((len(words),*words)))):
        tree=('if0',('-','x',i) if i else 'x',w,tree)
    return tree

DEFAULT=word_source(1,7,4)
PRODUCER_DENY=('BAD_DIRECT','VM_WRONG','STUCK','SHORT','BAD_STATUS','COMP_FAULT',
               'COMP_SPIN','UNKNOWN','EMIT_STALL','EMIT_CRASH','GEN_DRIFT')
EXEC_FAIL=('GEN_EARLY','GEN_SPIN','GEN_WRITE','GEN_EXEC')


class Generator(Binding):
    def image(self,original):
        data=bytearray(original)
        assert data[0x2301:0x2301+data[0x2300]]==render(DEFAULT).encode()
        src=(self.raw if self.raw is not None else render(self.tree)).encode()
        assert len(src)<=127
        data[0x2300:0x2381]=bytes([len(src)])+src.ljust(128,b'\0')
        return data


def program(values):
    if len(values)!=51 or not 1<=values[0]<=50 or any(values[1+values[0]:]):
        return None
    stack=[]
    for value in values[1:1+values[0]]:
        if not 1<=value<=32767:
            return None
        if value==1:
            stack.append('x')
        elif value<5:
            if len(stack)<2:
                return None
            b,a=stack.pop(),stack.pop()
            stack.append(('  +-*'[value],a,b))
        else:
            stack.append(value-5)
        if len(stack)>13:
            return None
    if len(stack)!=1:
        return None
    tree=stack[0]
    return encode(tree),Binding(tree).outcomes()


def run(session):
    session('default')
    session('max',cpu='max',memory=128)
    session('low',memory=8)
    # All three operators, boundary constants and errors, different lengths.
    ok=[(1,1,2),(7,1,4),(1,6,4,1,2),(1,1,2,5,2),(1,7,4,5,3),
        (1,1,2,6,4),(1,5,2,7,4),(1,1,2,5,3),(1,6,4,7,4)]
    wrong=[(1,),(5,),(6,),(32767,),(1,1,3),(1,6,3),(1,8,4),
           (1,1,4),(5,1,3),(32767,1,4),(1,7,2),(1,1,2,1,2),
           (1,5,4,1,2),(1,1,2,6,2),(1,1,2,7,3)]
    invalid=[(0,),(1,1),(1,7),(1,2),(3,),(4,),(1,0,2),
             (1,1,1,2),(1,1,2,3,4),(32768,),(65535,),(1,65535,4)]
    for name,cases in (('match',ok),('wrong',wrong),('malformed',invalid)):
        for i,words in enumerate(cases):
            probe=Generator(word_source(*words))
            result=program(probe.expected())
            assert (result is None)==(name=='malformed')
            if result:assert (result[1][0]==[x*2 for x in range(51)])==(name=='match')
            session(f'{name}-{i}',probe=probe)
    for i,tree in enumerate([0,51,65535,('if0','x',50,1),
                            ('if0','x',1,1),('if0','x',1,('-',0,1)),
                            ('if0','x',3,('if0',('-',50,'x'),1,0))]):
        session(f'frame-{i}',probe=Generator(tree))
    # A computed operand, not a constant emitted for each position:
    # a = k + k. Encode that literal as a+5 and emit x, a, multiply.
    factors=(0,1,2,7,31,255,16381)
    for k in factors:
        rule=('let','a',('+',k,k),word_source(1,('+','a',5),4))
        probe=Generator(rule)
        assert probe.expected()==[3,1,5+2*k,4]+[0]*47
        code,(answers,_)=program(probe.expected())
        assert code==[65536,2*k,0x2002a]
        assert answers==[x*2*k if x*2*k<=65535 else ERROR for x in range(51)]
        session(f'computed-{k}',probe=probe)
    session('syntax',probe=Generator(DEFAULT,'(if0 x 1)',2))
    for kind in (*PRODUCER_DENY,*EXEC_FAIL,'GEN_COPY'):
        session(kind,inject=kind)
    print(f'{len(ok)+4} matches, {len(wrong)+len(factors)-1} differing results, '
          f'{len(invalid)+8+len(PRODUCER_DENY)} refusals, {len(EXEC_FAIL)+1} executor controls')


def check_generated(image,probe,kind,lines,field,mem):
    case=probe or Generator(DEFAULT)
    assert lines[4]=='COMPONENTS 3 OK' and mem(0xc000,12288)==image[0x4c00:0x7c00]
    assert mem(0x110000,4096)==mem(0x112000,4096)==mem(0x114000,4096)==bytes(4096)
    phase,where=unpack('<2Q',mem(0x100600,16))
    meta=unpack('<6Q',mem(0x100610,48))
    gen=unpack('<6Q',mem(0x100b80,48))
    output=mem(0x100500,256)
    frame=unpack('<16Q',mem(0x100100,128))
    original=case.expected()
    dual,at,errors=unpack('<3Q',mem(0x100a00,24))
    if kind not in PRODUCER_DENY and not case.status:
        assert dual==1 and at==NONE and errors==original.count(ERROR),(lines,dual,at,errors)
        for i in (0,1):
            assert list(unpack('<51I',mem(0x100810+i*256,204)))==original
            f=unpack('<16Q',mem(0x100300+i*128,128))
            assert (f[0],f[3],f[5],f[7],f[14])==(32,0x33,0x113000,0,case.outcomes()[1])
        assert meta[:3]==(1,0,len(encode(case.tree))) and meta[4:]==(1,(1<<63)|0x114025)
    if kind in ('EMIT_STALL','EMIT_CRASH'):
        assert mem(0x100900,8)==pack('<Q',51) and dual==0
        assert unpack('<Q',mem(0x100380,8))[0]==(40 if kind=='EMIT_STALL' else 6)
    if kind=='GEN_DRIFT':
        assert dual==1 and mem(0x100810,204)!=mem(0x100910,204)
    if kind in ('VM_WRONG','BAD_DIRECT'):
        assert dual==3 and at==(50 if kind=='VM_WRONG' else 34)
    if case.status:assert dual==2
    expected=program(original)
    if not expected or kind in PRODUCER_DENY:
        assert phase==2 and where==NONE and gen==(0,)*6,(lines,phase,gen)
        assert output==bytes(256) and mem(0x100c00,512)==bytes(512)
        assert lines[-2:]==['GENERATED REFUSED','KERNEL READY64'] and field('RSP')==0x20000
        return
    code,(results,ops)=expected
    assert gen[:3]==(1,0,len(code)) and 1<=gen[3]<=13,(lines,gen)
    assert mem(0x100c00,512)==pack(f'<{len(code)}I',*code).ljust(512,b'\0')
    if kind=='GEN_COPY':
        assert gen[4:]==(0,0) and phase==1 and lines[-1]=='HALT TASK' and output==bytes(256)
        return
    assert gen[4]==1 and gen[5]&~0x60==(1<<63)|0x114005
    assert lines[-1]=='KERNEL READY64' and field('RSP')==0x20000
    assert frame[3]==0x33 and frame[5]==0x113000 and frame[6]==0x3b
    if kind in EXEC_FAIL:
        assert phase==5 and output==bytes(256) and lines[-2]=='GENERATED INCOMPLETE',(lines,phase,frame)
        assert frame[:2]=={'GEN_WRITE':(14,7),'GEN_EXEC':(14,21),'GEN_EARLY':(32,0),'GEN_SPIN':(40,0)}[kind]
        if frame[0]==14:assert frame[10]==0x114000
        return
    assert frame[0]==32 and frame[7]==0 and frame[14]==ops
    assert unpack('<QQ',output[:16])==(51,0) and output[240]==1
    assert list(unpack('<51I',output[16:220]))==results,(lines,results[:3])
    first=next((x for x,y in enumerate(results) if y!=2*x),NONE)
    assert where==first
    if first==NONE:
        assert phase==3 and lines[-2]=='GENERATED MATCH 51'
    else:
        assert phase==4 and lines[-2]==f'GENERATED MISMATCH X={first:016X}'
