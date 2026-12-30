"""Inspect compiler output and the verifier decision, not just VM agreement."""
from struct import pack, unpack
from dual_test import Example, check_dual, run as paired, NONE

DENIED = ('EMPTY','HUGE','WIDE_COUNT','UNKNOWN','RESERVED','WIDE_OP',
          'UNDERFLOW','SURPLUS','OVERDEPTH','COMP_SAMPLE','COMP_SPIN',
          'COMP_FAULT','COMP_STACK')
VM_FAULTS = {'VM_WRITE':(14,7,0x114000),'VM_EXEC':(14,21,0x114000),
             'VM_KERNEL':(14,5,0x100c00),'VM_HANG':(40,0,None)}


def tokens(tree):
    if tree == 'x':
        return [65536]
    if isinstance(tree,int):
        return [tree]
    op,a,b = tree
    return tokens(a)+tokens(b)+[0x20000+ord(op)]


def run(session):
    for kind in (*DENIED,'ALTER','COPY_DAMAGE',*VM_FAULTS):
        session(kind,inject=kind)
    tree = 'x'
    for _ in range(12):
        tree = ('+',0,tree)
    session('peak-13',probe=Example(tree))
    paired(session)


def check_split(probe,kind,lines,field,mem):
    case=probe or Example()
    assert mem(0x114000,4096)==mem(0x110000,4096)==mem(0x112000,4096)==bytes(4096)
    assert mem(0x100000,8)==pack('<Q',0x4158494f4d363421)
    assert field('RSP')==0x20000
    compiler=unpack('<16Q',mem(0x100b00,128))
    checked,violation,n,peak,ran,flags=unpack('<6Q',mem(0x100b80,48))
    assert (compiler[3],compiler[6],compiler[4]&0x3200)==(0x33,0x3b,0x200)
    assert compiler[0]=={'COMP_FAULT':6,'COMP_SPIN':40}.get(kind,32)
    assert compiler[5]==(0x112ff8 if kind=='COMP_STACK' else 0x113000)
    assert violation==int(kind=='COMP_SAMPLE')
    assert checked==(0 if kind in DENIED else 2 if case.status else 1),(kind,case,lines)
    assert ran==int(checked==1 and kind!='COPY_DAMAGE')
    if checked==1:
        code=tokens(case.tree)
        if kind=='ALTER':
            code[1]=1
        depth=high=0
        for word in code:
            depth+=1 if word<=65536 else -1
            high=max(high,depth)
        assert n==len(code)==compiler[7] and depth==1 and peak==high
        assert mem(0x100c00,512)==pack(f'<{n}I',*code).ljust(512,b'\0')
    if kind=='COPY_DAMAGE':
        assert lines[-1]=='HALT TASK' and mem(0x100300,256)==bytes(256)
        return
    assert lines[-1]=='KERNEL READY64'
    if ran:
        assert flags==(1<<63)|0x114025,hex(flags)
        assert unpack('<Q',mem(0x100378,8))[0]==0x1300
        if kind not in VM_FAULTS and kind!='ALTER':
            check_dual(case,kind,lines[:4]+lines[5:],field,mem)
            return
    else:
        assert flags==0 and mem(0x100300,128)==bytes(128)
    # The direct interpreter still runs after compile failure. Do not
    # invent an executor frame or count a missing VM as agreement.
    assert unpack('<Q',mem(0x100380,8))[0]==32
    assert unpack('<Q',mem(0x1003b8,8))[0]==case.status
    out=case.expected()
    assert unpack('<QQ',mem(0x100900,16))==(len(out),0)
    assert list(unpack('<51I',mem(0x100910,204)))==out+[0]*(51-len(out))
    result,where=unpack('<QQ',mem(0x100a00,16))
    if case.status:
        assert compiler[7]==compiler[14]==case.status
        assert (result,where)==(2,NONE)
        assert lines[-2]==f'DUAL MATCH REJECTION={case.status:016X}'
    elif kind=='ALTER':
        assert list(unpack('<51I',mem(0x100810,204)))==list(range(51))
        assert (result,where)==(3,1)
        assert lines[-2]=='DUAL MISMATCH X=0000000000000001'
    else:
        assert mem(0x100800,256)==bytes(256)
        assert (result,where)==(0,NONE) and lines[-2]=='DUAL INCOMPLETE'
        if kind in VM_FAULTS:
            vec,err,addr=VM_FAULTS[kind]
            assert unpack('<QQ',mem(0x100300,16))==(vec,err)
            if addr is not None:
                assert field('CR2')==addr
