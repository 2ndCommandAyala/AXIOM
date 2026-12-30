"""Reuse pinned journal primitives without changing the historical trials."""
from pathlib import Path
from hashlib import sha256
import sys

assert __debug__
PINS={'ata_read.h':'1c3909cde9554384c1342055071d7f6c420dce9ae74182747ec9eea7606ccebb',
      'journal82.c':'c506019f6b4baca47932911f2e9d0f2f90984a3272f3017e5d063428156ef8b2',
      'review83.h':'2b4db1aeba76f51ff54919534398cd9cfc132740642a3fb1b6ca34c1fc8134cb'}


def pinned(name):
    b=(Path('x64')/name).read_bytes()
    assert sha256(b).hexdigest()==PINS[name]
    return b.decode()


def source():
    ata=pinned('ata_read.h')
    journal=pinned('journal82.c')
    review=pinned('review83.h')
    # Read unit four from a separate ISA controller. Retain the old
    # settle, polling, bounded sector I/O, flush, verify and drill code.
    ata=ata.replace('unsigned p=unit<2','unsigned p=unit==4 ? 0x1e8 : unit<2')
    core=journal[:journal.index('/* The drill build')]
    core=core.replace('#include "ata_read.h"','#ifndef HOST92\n'+ata+'#else\n#include "host92.h"\n#endif')
    check=review[:review.index('static unsigned open83')]
    writer=journal[journal.index('    for(unsigned i=0;i<4;i++) (void)in(port'):journal.index('#ifdef SET83\n#include "review83.h"')]
    access=review[review.index('static unsigned open83'):review.index('#elif defined(REVIEWER83)')]+'#endif\n'
    # Keep the original explicit repair path. In this build write_one
    # additionally requires the exact retained record on every write.
    access=access.replace("return scan(0) && progress83(1)==4;",
                          "return scan(0) && progress83(1)==4 && witness92(1);")
    entry=journal[journal.index('__attribute__((section(".text.entry")))'):]
    entry=entry.replace('return open83(status);','return open92(status);')
    entry=entry.replace('if(progress83(0)!=0)', 'if(!witness92(0) || progress83(0)!=0)')
    assert entry.count('!witness92(0)')==2
    return (core+check+'\n#ifndef HOST92\nstatic int transfer92(unsigned u,unsigned lba,unsigned port)\n{\n'
            +writer+'#endif\n#include "witness92.h"\n'+access+entry)


if __name__=='__main__':
    assert len(sys.argv)==1
    Path('build/journal92.c').write_text(source())
