"""Host-only open(0) adapter. Not BIOS or machine-code evidence."""
from pathlib import Path
from itertools import product
from tempfile import TemporaryDirectory
from collections import Counter
import subprocess,ctypes
from bundle91 import sha,IDS,SLOTS

assert __debug__
PINS={'x64/journal82.c':'c506019f6b4baca47932911f2e9d0f2f90984a3272f3017e5d063428156ef8b2',
      'x64/review83.h':'2b4db1aeba76f51ff54919534398cd9cfc132740642a3fb1b6ca34c1fc8134cb',
      'workflows/window/prefix88.c':'97ca434d2becc7a24792bfb48c41fcecd694542ad63ead1dc779776b9fa30ab0'}
# Same marker, label, reconstruction, prefix, progress, role and status code.
# Substitute host arrays for physical RAM and read-sector. Never compile ATA.
ADAPTER="""
#include <stdlib.h>
#include <string.h>
static const byte *slots[4];
static byte page[4096];
static int read_sector(unsigned u,unsigned n,int id,byte *p) {
    if (u>3 || n>20) abort();
    if (!id) {memcpy(p,slots[u]+512*n,512);return 1;}
    const char *serial[]={"AXIOM83-BASE-0000001","AXIOM83-DESK-0000001",
                          "AXIOM83-KEEP-0000001","AXIOM83-COPY-0000001"};
    memset(p,0,512);
    p[121]=8;
    for(unsigned i=0;i<20;i++)p[20+(i^1)]=serial[u][i];
    for(unsigned i=0;i<40;i++)p[54+(i^1)]=i<13?"QEMU HARDDISK"[i]:' ';
    return 1;
}
"""
WRAPPER="""
unsigned inspect(const byte *a,const byte *b,const byte *c,const byte *d) {
    slots[0]=a;slots[1]=b;slots[2]=c;slots[3]=d;
    memset(page,0,sizeof(page));
    return journal82(0,0);
}
"""


def readers(tmp):
    for name,want in PINS.items():assert sha(Path(name).read_bytes())==want
    src=Path('x64/journal82.c').read_text()
    start=src.index('static int write_one(')
    end=src.index('#ifdef SET83\n#include "review83.h"',start)
    src=src[:start]+'static int write_one(unsigned u,unsigned lba){abort();}\n'+src[end:]
    for prior,new in (
        ('#include "ata_read.h"',ADAPTER),('((byte *)0x100000)','page'),
        ('((byte *)0x1002a0)','(page+0x2a0)'),
        ('#define B ((Book *)0x114000)','static Book book;\n#define B (&book)')):
        assert src.count(prior)==1
        src=src.replace(prior,new)
    code=tmp/'read.c'
    code.write_text(src+WRAPPER)
    for i,flags in enumerate((['-DPREVIEW90'],['-DREVIEWER83'],['-DREVIEWER83','-DREPAIR84'])):
        lib=tmp/f'open{i}.so'
        subprocess.run(['cc','-std=c11','-O2','-fPIC','-shared','-Werror','-Ix64',
            '-DSET83',*flags,str(code),'workflows/window/prefix88.c','-o',str(lib)],check=True)
        f=ctypes.CDLL(str(lib)).inspect
        f.argtypes=[ctypes.c_char_p]*4
        f.restype=ctypes.c_uint
        yield f


def matrix(snapshots):
    work=[snapshots[f'work{i}'] for i in range(9)]
    seal=[work[-1]]+[snapshots[f'seal{i}'] for i in range(1,5)]
    slots=[[row[i] for row in (work if i<2 else seal[::2])] for i in SLOTS]
    assert list(map(lambda arr:len(set(arr)),slots))==[9,3,9,3]
    for i,opts in zip(SLOTS,slots,strict=True):
        assert all(v[:20].decode()==IDS[i] for v in opts)
    # 1 empty, 2 locked, 3 complete, 5 offer, 6 known, 7 hold.
    states=[(1,7,7)]+[(2,7,7)]*7+[(3,5,7)]+[(7,7,5)]*3+[(6,6,6)]
    whole={tuple(sha(row[i]) for i in SLOTS):s for row,s in
            zip(work+seal[1:],states,strict=True)}
    assert len(whole)==13
    rows=[]
    hashes=[[sha(v) for v in options] for options in slots]
    with TemporaryDirectory() as td:
        tests=list(readers(Path(td)))
        for ix in product(*(range(len(a)) for a in slots)):
            disks=[a[n] for a,n in zip(slots,ix)]
            actual=tuple(test(*disks) for test in tests)
            keys=tuple(a[n] for a,n in zip(hashes,ix))
            expected=whole.get(keys,(0,0,0))
            assert actual==expected,(ix,actual,expected)
            rows.append(''.join(map(str,actual)))
    assert Counter(rows)==Counter({'177':1,'277':7,'357':1,'775':3,'666':1,'000':716})
    return ''.join(rows)
