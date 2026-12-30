"""Pin the qualified source and its translation, never a queue's answer."""
from hashlib import sha256
from itertools import permutations
from pathlib import Path
from struct import pack
import sys
sys.path.insert(0,str(Path('lisp').resolve()))
from bootstrap import tree,emit

SOURCE=Path('workflows/window/protected.lisp').read_bytes()
CODE=emit(tree(SOURCE))
TABLE=bytes(i for p in permutations(range(4)) for i in p)
if (sha256(SOURCE).hexdigest()!='a4ef4ffa80101761ffaf17a901c9195a2c6a59bf093723f4614199aa378edfcf'
        or (len(SOURCE),len(CODE))!=(875,290)):
    raise RuntimeError('not the qualified candidate')


def block(rows):
    if not 1<=len(rows)<=256 or not all(len(r)==9 for r in rows):
        raise ValueError('batch shape')
    return (pack('<H',len(rows))+b''.join(rows)).ljust(2560,b'\0')


if __name__=='__main__':
    sample=[bytes([3,20,8,12,1,5,4,9,1]),bytes([4,15,4,11,4,8,1,7,2]),
            bytes([1,8,2,8,3,12,4,20,1]),bytes([2,10,5,16,1,4,2,7,1])]
    blob=(SOURCE.ljust(1024,b'\0')+(pack('<H',len(CODE))+CODE).ljust(320,b'\0')+
          TABLE.ljust(192,b'\0')+block(sample))
    assert len(blob)==4096
    Path('build/selection.dat').write_bytes(blob)
