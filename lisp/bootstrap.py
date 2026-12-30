"""Build only generation A. Host-side grammar also serves as an output oracle."""
from pathlib import Path
import re
from struct import pack

B=Path('lisp/compiler.lisp').read_bytes()
# Remove the new whitespace case from A. Never put a build of B on disk.
TAB=b'(+ (= (i (g 0)) 10) (= (i (g 0)) 9))'
assert B.count(TAB)==1
A=B.replace(TAB,b'(= (i (g 0)) 10)')
C=B.replace(TAB,b'(+ (= (i (g 0)) 13) '+TAB+b')')


def tree(source,ws=b' \n\t'):
    pos=0
    def skip():
        nonlocal pos
        while pos<len(source) and source[pos] in ws:
            pos+=1
    def read():
        nonlocal pos
        skip()
        if source[pos]==40:
            op=source[pos+1:pos+2]
            pos+=2
            argc=3 if op==b'?' else 2 if op in b'+-*<=;s' else 1 if op in b'efgir' else 0
            if not op or not argc:
                raise ValueError('operator')
            args=tuple(read() for _ in range(argc))
            skip()
            if source[pos]!=41:
                raise ValueError('arity')
            pos+=1
            return (op,*args)
        token=re.compile(rb'x|[0-9]+').match(source,pos)
        if token is None:
            raise ValueError('atom')
        pos=token.end()
        if pos<len(source) and source[pos] not in ws+b')':
            raise ValueError('delimiter')
        if token[0]==b'x':
            return 'x'
        value=int(token[0])
        if value>255:
            raise ValueError('integer')
        return value
    try:
        result=read()
    except IndexError as exc:
        raise ValueError('incomplete') from exc
    skip()
    if pos!=len(source):
        raise ValueError('tail')
    return result


def emit(t):
    if t=='x':
        return b'x'
    if isinstance(t,int):
        return bytes([35,t])
    op,*args=t
    if op==b'?':
        a,b,c=map(emit,args)
        return a+b'?'+b+b':'+c+b'!'
    return b''.join(map(emit,args))+op


def record(code,source):
    if not (0<len(code)<=1024 and 0<len(source)<=2048):
        raise ValueError('bounds')
    return pack('<HH',len(code),len(source))+code.ljust(1024,b'\0')+source.ljust(2048,b'\0')+bytes(1020)


if __name__=='__main__':
    binary=emit(tree(A,b' \n'))
    Path('build/bootstrap.dat').write_bytes(record(binary,B))
