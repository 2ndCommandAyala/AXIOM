"""Generate a new ordinary image. Keep the existing journal and guests immutable."""
from pathlib import Path
from hashlib import sha256

def derive(name, dest, pin, *changes):
    raw=Path(name).read_bytes()
    if sha256(raw).hexdigest()!=pin:
        raise ValueError(name)
    src=raw.decode()
    for old,new in changes:
        if src.count(old)!=1:
            raise ValueError(old)
        src=src.replace(old,new)
    Path('build',dest).write_text(src)

# Keep validation and flush/readback intact. Never split an ATA command
# or interrupt the data loop. A late key can still leave an event sealed.
cmd='    out(p+2,1); out(p+3,lba); out(p+4,0); out(p+5,0); out(p+7,0x30);'
derive('x64/fresh72.h','fresh107.h','1ffc82a27173cb38a66370b68b8ff4f12fa495164d6a915aa827a82b5e000e11',
       (cmd,'    if (pending106()) return 0;\n'+cmd))
derive('build/note106.c','note107.c','6bc644869c9459d496bbeb1b30a5104e0fa72452494fd0c7e374f5d2ba2ee550',
       ('"edit106.h"','"edit107.h"'))
derive('build/edit106.h','edit107.h','ef67c9d95967ab4951494eaf10f1930c2d3b4ef09ee8e8ec460fe05930bed61e',
       ('"compile106.h"','"compile107.h"'))
derive('build/compile106.h','compile107.h','a31d8644f84224ecfa4a7e13df9564f57d7f2ba15c6137c4cdb0f85b00ad2b5c',
       ('"policy106.h"','"policy107.h"'),('SEED 106','SEED 107'),
       ('STOPPED   /   Reboot for a new review.',
        'STOPPED   /   A save may be complete. Reboot and inspect before retrying.'))
derive('build/policy106.h','policy107.h','e4769092e6db4798ec000eefa513a6ebb082fc49dd8bc1ebb5ab40149358a23f',
       ('"fresh72.h"','"fresh107.h"'))
derive('build/boot106.asm','boot107.asm','90f550d64a017a38a0c9f6410638d1064d3a243b4f988f65b6c14692bebc8ce8',
       ('build/stop106.bin','build/save107.bin'))
