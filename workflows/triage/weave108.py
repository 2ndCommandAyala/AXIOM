"""One pending-input classifier for the ordinary sender and isolated recipient."""
from pathlib import Path
from hashlib import sha256

def derive(name,dest,pin,*changes):
    raw=Path(name).read_bytes()
    if sha256(raw).hexdigest()!=pin:
        raise ValueError(name)
    s=raw.decode()
    for old,new in changes:
        if s.count(old)!=1:
            raise ValueError(old)
        s=s.replace(old,new)
    Path('build',dest).write_text(s)

# The writer has re-read the approved prefix, checked the device and
# verified a blank destination. Do not abandon a command in progress.
cmd='    out(p+2,1);out(p+3,pos+1);'
derive('x64/peer103.h','mail108.h','b63e6edcc0c98cd20abbda00a8cd7a339587be62d5ad8677a9c02059a2355a45',
       (cmd,'    if (pending106()) return 0;\n'+cmd))
derive('build/note107.c','note108.c','115bdd1905a9319639a378950a3bf49aeb4aa7e8fbd7cc3f34103fef3d89d479',
       ('"edit107.h"','"edit108.h"'))
derive('build/edit107.h','edit108.h','c8cc0fefb6840cf1cbe0ca376debc0b857d6da42e98a5c075e7c1297d8bea6bd',
       ('"compile107.h"','"compile108.h"'))
derive('build/policy107.h','policy108.h','14b034dab3637e45fe16e16a6a95a72c75a7fc1017b0b01181a3e48e2e39666c',
       ('"peer103.h"','"mail108.h"'))
# Never route the recipient into the ordinary startup supervisor.
derive('build/compile107.h','compile108.h','5d8607665a45a0d7845f509f8e3c835b5740c8d1ac408197046ec321d52e21b9',
       ('"policy107.h"','"policy108.h"'),('SEED 107','SEED 108'),
       ('static void inspect104(', '#ifndef PEER76\nstatic void inspect104('),
       ('#include "entry105.h"','#include "entry105.h"\n#endif'),
       ('    if (event==105) return first105();', '''#ifdef PEER76
    zero(LABEL76,12);
    zero((volatile byte *)0x1002b0,16);
#else
    if (event==105) return first105();
#endif'''))
derive('build/boot107.asm','boot108.asm','fa4c10be89c07d96dd1ce44e4ed15994dcefbfef4b706561ded7d9b5584f90ad',
       ('build/save107.bin','build/send108.bin'))
derive('build/boot103.asm','peer108.asm','13d5d4ffddd4b3b5f8f39cca2973d9075ffad3dcf2e324cf6e27c3ebd33ddff4',
       ('build/peer103.bin','build/peer108.bin'))
