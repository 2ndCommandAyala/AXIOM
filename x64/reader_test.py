"""Bounded indexed reads in the translator, not in the final executor."""
from dataclasses import dataclass
from struct import pack,unpack
from nested_test import (Tree,DEFAULT,render,shapes,numeric,compact,check_nested,
                         run as mixed,run_values)
from dual_test import ERROR,NONE

RULE=b'(if0 x r (if0 p 0 (let a (at p) (if0 (- a 42) 4 (if0 (- a 43) 2 (if0 (- a 45) 3 (if0 (- 120 a) 1 (- a 43))))))))'
DENY=('AT_EMPTY','AT_BORROW','AT_WIDE','LATE_AT')


def positions(t,start=0):
    if not isinstance(t,tuple):
        return [start]
    a=positions(t[1],start+3)
    b=positions(t[2],start+4+len(render(t[1])))
    return a+b+[start+1]


@dataclass(frozen=True)
class Probe:
    rule: object
    tree: object=DEFAULT
    status: int=0

    def image(self,original):
        data=Tree(self.tree).image(original)
        assert data[0x2301:0x2301+len(RULE)]==RULE
        rule=render(self.rule).encode()
        assert len(rule)<=143
        data[0x2300:0x2390]=bytes([len(rule)])+rule.ljust(143,b'\0')
        return data

    def oracle(self):
        raw=render(self.tree).encode()
        offsets=positions(self.tree)
        reads=ops=0
        def ev(t,env):
            nonlocal reads,ops
            if isinstance(t,int):return t
            if isinstance(t,str):return env[t]
            op=t[0]
            if op=='let':return ev(t[3],{**env,t[1]:ev(t[2],env)})
            a=ev(t[1],env)
            if op=='at':
                if not 0<=a<len(raw):
                    raise IndexError
                reads+=1
                return raw[a]
            if op=='if0':return ev(t[2] if a==0 else t[3],env)
            b=ev(t[2],env)
            ops+=1
            v={'+':a+b,'-':a-b,'*':a*b}[op]
            if not 0<=v<=65535:raise ArithmeticError
            return v
        out=[]
        for x in range(51):
            try:
                out.append(ev(self.rule,dict(x=x,n=len(raw),r=len(offsets),
                                             p=offsets[x-1] if 1<=x<=len(offsets) else 0)))
            except (IndexError,ArithmeticError):
                out.append(ERROR)
        return out,(reads<<32)|ops


def run(session,full):
    if full:
        mixed(session)
        run_values(session)
        return
    session('reference')
    for kind in DENY:
        session(kind,inject=kind)
    for i,s in enumerate(('(at)','(at )','(at x 0)','(atx 0)','(a','(at','(ax 0)',
                          '(at 1','(at (at 0) 1)','q','(if0 0 1 (at))')):
        session(f'syntax-{i}',probe=Probe(s,status=2))
    session('literal',probe=Probe('(at 65536)',status=4))
    session('depth',probe=Probe('(at '*13+'1'+')'*13,status=3))
    last=('-','n',1)
    cases=['n','p','r',('at',0),('at',last),('at','n'),('at',('+','n',1)),
           ('at',255),('at',256),('at',4095),('at',65535),('at',('-',0,1)),
           ('at',('at',0)),('at','p'),('if0','x',('at',0),('at','n')),
           ('if0',0,('at',last),('at',65535)),('if0',1,('at',0),('at',1)),
           ('+',('at','n'),('at',0)),('let','a',('at',3),('+','a','a')),
           ('let','a',('at','n'),7),('let','a',last,('at','a')),
           ('+',('at',0),('at',last)),('at',('*','x',256))]
    for i,t in enumerate(cases):
        session(f'index-{i}',probe=Probe(t))
    # Two windows cover byte zero through the longest allowed final
    # byte and exercise denial above the exact length of each input.
    seen=valid=invalid=0
    for n in range(1,11):
        shape=next(t for t,k in shapes(4) if k==n)
        tree=numeric(shape,n)
        raw=render(tree).encode()
        assert len(raw)==6*n+1
        gathered=[]
        for start in (0,51):
            probe=Probe(('at','x' if not start else ('+','x',start)),tree)
            session(f'bytes-{n}-{start}',probe=probe)
            values,_=probe.oracle()
            gathered.extend(values)
        assert gathered==list(raw)+[ERROR]*(102-len(raw))
        seen+=1
        valid+=len(raw)
        invalid+=102-len(raw)
        session(f'positions-{n}',probe=Probe('p',tree))
        session(f'convert-{n}',probe=Tree(tree))
    print(f'{seen} input lengths; {valid} source bytes; {invalid} rejected indexes in complete read sweep')


def check_reader(image,probe,kind,lines,field,mem):
    if not isinstance(probe,Probe) and kind not in DENY:
        assert image[0x2301:0x2301+len(RULE)]==RULE
        check_nested(image,probe,kind,lines,field,mem,rule_size=len(RULE))
        if kind is None and (probe is None or probe.invalid is None):
            tree=probe.tree if probe else DEFAULT
            n=len(compact(tree))
            for frame in (0x100300,0x100380):
                assert unpack('<Q',mem(frame+112,8))[0]>>32==n
            assert unpack('<Q',mem(0x100170,8))[0]>>32==0
        return
    assert lines[4]=='COMPONENTS 3 OK' and lines[-2:]==['GENERATED REFUSED','KERNEL READY64'],lines
    assert field('RSP')==0x20000
    assert mem(0xc000,12288)==image[0x4c00:0x7c00]
    assert mem(0x9fc0,64)==image[0x23c0:0x2400]
    for page in (0x110000,0x112000,0x114000,0x115000):
        assert mem(page,4096)==bytes(4096)
    assert mem(0x100500,256)==bytes(256) and mem(0x100b80,640)==bytes(640)
    assert unpack('<QQ',mem(0x100600,16))==(2,NONE)
    meta=unpack('<6Q',mem(0x100610,48))
    flags=unpack('<4Q',mem(0x100650,32))
    assert flags[2:]==(0,0) and flags[1]==(1<<63)|0x115025,(flags,lines)
    result=unpack('<3Q',mem(0x100a00,24))
    if kind=='LATE_AT':
        assert result==(1,NONE,0) and meta[0]==meta[4]==1
        return
    if kind in DENY or probe.status:
        assert not flags[0] and meta[4:]==(0,0) and mem(0x100300,128)==bytes(128)
        if kind in DENY:
            assert result[0]==meta[0]==0
        else:
            assert meta[0]==2 and result[:2]==(2,NONE)
            for f in (0x100b00,0x100380):
                assert unpack('<Q',mem(f+56,8))[0]==probe.status
        return
    expected,counter=probe.oracle()
    assert flags[0]==flags[1] and meta[0]==meta[4]==1
    assert result==(1,NONE,expected.count(ERROR)),(probe,lines)
    for i in (0,1):
        buf=mem(0x100800+i*256,256)
        assert unpack('<QQ',buf[:16])==(51,0) and buf[240]==1
        assert list(unpack('<51I',buf[16:220]))==expected,(i,probe,lines)
        f=unpack('<16Q',mem(0x100300+i*128,128))
        assert (f[0],f[3],f[5],f[7])==(32,0x33,0x113000,0)
        assert f[14]==counter,(i,probe,f[14],counter)
