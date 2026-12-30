"""Cross-check the compiler algorithm as source, without the guest VM.

The reader is independent of bootstrap.py. Parse iteratively by collecting
complete forms on closing parens. Interpret the raw functions recursively.
"""
from hashlib import sha256
from pathlib import Path
import re
from struct import unpack_from

if not __debug__:
    raise RuntimeError("assertions required")


def read(source):
    tokens=re.findall(rb'\(|\)|[0-9]+|[^0-9() \t\n]',source)
    pending=[[]]
    for tok in tokens:
        if tok==b'(':
            pending.append([])
        elif tok==b')':
            assert len(pending)>1
            sub=pending.pop()
            assert sub and len(sub)==1+{**dict.fromkeys(map(chr,b'egifr'),1),
                     **dict.fromkeys(map(chr,b'+-*;s=<'),2),'?':3}[sub[0]]
            pending[-1].append(sub)
        else:
            pending[-1].append(int(tok) if tok.isdigit() else tok.decode('ascii'))
    assert len(pending)==len(pending[0])==1
    return pending[0][0]


def as_source(compiler,program):
    body=read(compiler)
    cells=[0]*8
    output=bytearray()
    def eval_expr(node,x):
        if node=='x':
            return x
        if isinstance(node,int):
            return node
        op=node[0]
        left=eval_expr(node[1],x)
        if op=='?':
            return eval_expr(node[3 if left==0 else 2],x)
        if op=='r':
            return eval_expr(body,left)
        if op=='g':
            return cells[left]
        if op=='i':
            return 256 if left>=len(program) else program[left]
        if op=='f':
            raise ValueError('compiler refused',left)
        if op=='e':
            output.append(left)
            return left
        right=eval_expr(node[2],x)
        if op=='s':
            cells[left]=right
        if op in ('s',';'):
            return right
        if op=='=':
            return int(left==right)
        if op=='<':
            return int(left<right)
        return {'+':left+right,'-':left-right,'*':left*right}[op]%2**32
    assert eval_expr(body,0)==0
    return bytes(output)


if __name__=='__main__':
    disk=Path('build/lisp.img').read_bytes()
    length,size=unpack_from('<HH',disk,0x2400)
    initial=disk[0x2404:0x2404+length]
    b=disk[0x2804:0x2804+size]
    assert b==Path('lisp/compiler.lisp').read_bytes()
    a=b.replace(b'(+ (= (i (g 0)) 10) (= (i (g 0)) 9))',b'(= (i (g 0)) 10)')
    c=b.replace(b'(= (i (g 0)) 32) (+',b'(= (i (g 0)) 32) (+ (= (i (g 0)) 13) (+')
    c=c.replace(b'9)))\n(? (= x 191)',b'9))))\n(? (= x 191)')
    assert as_source(a,a)==initial
    for revision,sep in [(b,b'\t'),(c,b'\r')]:
        result=as_source(a,revision)
        assert result==as_source(revision,revision)
        assert result!=initial and result not in disk
        sample=b'(+ x'+sep+b'2)'
        try:
            as_source(a,sample)
        except ValueError:
            pass
        else:
            raise AssertionError("old compiler accepted new syntax")
        assert as_source(revision,sample)==b'x#\x02+'
        print(len(result),sha256(result).hexdigest())
