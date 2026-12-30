"""Read-only preflight. Check two possible predecessors and ordinary mirrored prefixes."""
from pathlib import Path
from tempfile import TemporaryDirectory
from itertools import product
from collections import Counter
import sys,subprocess,ctypes,json
sys.path.insert(0,str(Path('workflows/window').resolve()))
from pair96 import revised
from matrix91 import ADAPTER
from record92 import SERIAL,sets
from audit92 import forecast

assert __debug__
def readers(root):
    code=revised()
    for a,b in [('((byte *)0x100000)','page'),('((byte *)0x1002a0)','(page+0x2a0)'),
                ('#define B ((Book *)0x114000)','static Book book;\n#define B (&book)')]:
        assert code.count(a)==1
        code=code.replace(a,b)
    shim=ADAPTER.replace('slots[4]','slots[5]').replace('u>3','u>4')
    shim=shim.replace('0000001"};', '0000001","'+SERIAL+'"};')
    shim=shim.replace('static int read_sector','static unsigned lane; static byte stamp[56];\nstatic int read_sector')
    old='memcpy(p,slots[u]+512*n,512);return 1;'
    assert shim.count(old)==1
    shim=shim.replace(old,r"""
        memcpy(p,slots[u]+512*(n+(n && lane ? 20 : 0)),512);
        if (lane && n) {
            unsigned nz=0;
            for(unsigned j=0;j<512;j++) nz|=p[j];
            if(nz) {
                if (lane==1 && memcmp(p+200,stamp,56)) return 0;
                for(unsigned j=200;j<256;j++) {
                    if(p[j]+p[j+256]!=255) return 0;
                    p[j]=0; p[j+256]=255;
                }
            }
        }
        return 1;""")
    wrap=r"""
unsigned check(const byte *a,const byte *b,const byte *c,const byte *d,const byte *e,unsigned bound) {
    slots[0]=a;slots[1]=b;slots[2]=c;slots[3]=d;slots[4]=e;
    memset(page,0,sizeof(page));lane=0;
    if(journal82(0,0)!=6) return 0;
    memcpy(stamp,"AX97NEXT",8);
    stamp[8]=X[2];memcpy(stamp+9,X+18,5);stamp[14]=X[25];stamp[15]=B->manual;
    for(unsigned j=0;j<10;j++) memcpy(stamp+16+3*j,X+32+8*j,3);
    memcpy(stamp+46,B->order,10);
    memset(page,0,sizeof(page));lane=bound?1:2;
    return journal82(0,0);
}
"""
    (root/'host92.h').write_text(shim)
    (root/'inspect.c').write_text(code+wrap)
    for i,flags in enumerate((['-DPREVIEW90'],['-DREVIEWER83'],['-DREVIEWER83','-DREPAIR84'])):
        lib=root/f'open{i}.so'
        subprocess.run(['cc','-std=c11','-O2','-fPIC','-shared','-Werror','-Ix64','-DHOST92',
            '-DSET83',*flags,str(root/'inspect.c'),'workflows/window/prefix88.c','-o',str(lib)],check=True)
        f=ctypes.CDLL(str(lib)).check
        f.argtypes=[ctypes.c_char_p]*5+[ctypes.c_uint]
        f.restype=ctypes.c_uint
        yield f

def marker(body):
    # From the actual reservation bytes, not work memory.
    s=body[4][512:768]
    assert s[:8]==b'AX92USE1'
    h=b'AX97NEXT'+s[18:19]+s[34:39]+s[41:42]+s[184:185]
    h+=b''.join(s[j:j+3] for j in range(48,128,8))+s[185:195]
    assert len(h)==56
    return h

def bind(v,n,mark):
    part=bytearray(20*512)
    for j in range(n):
        b=v[512*(j+1):512*(j+2)]
        assert b[:2]==b'AX' and b[200:256]==bytes(56)
        h=b[:200]+mark
        part[j*512:j*512+512]=h+bytes(255-y for y in h)
    return bytes(part)

with TemporaryDirectory() as tmp:
    f=list(readers(Path(tmp)))
    t='CA970001'
    base=sets(t,step=5)[0]
    alt=sets(t,'other',step=5)[0]
    assert base[4][656:696]==alt[4][656:696] and marker(base)!=marker(alt)
    def inspect(vol,bound):
        return ''.join(str(one(*vol,bound)) for one in f)
    def disks(a,stamp):
        return [[a[u][:21*512]+bind(alt[u],n,stamp) for n in rows] for u,rows in
                 ((0,range(0,17,2)),(2,range(3)),(1,range(0,17,2)),(3,range(3)),(4,range(2)))]
    for name,a in [('same',base),('different',alt),('unsealed',sets(t,step=4)[0])]:
        arrays=disks(a,marker(base))
        count=Counter()
        for idx,vols in zip(product(range(9),range(3),range(9),range(3),range(2)),product(*arrays),strict=True):
            i,j,k,l,m=idx
            want=forecast('matching' if m else 'unused',i,j,k,l)
            if name=='unsealed':want='000'
            plain=inspect(vols,0)
            strict=inspect(vols,1)
            assert plain==want,(name,idx,plain,want)
            assert strict==('000' if name=='different' and any(idx) else want),(name,idx,strict,want)
            count['total']+=1
            count['ordinary-reopen']+=int(plain!='000')
            count['bound-reopen']+=int(strict!='000')
            count['closed-before']+=int(plain=='666')
            count['closed-after']+=int(strict=='666')
        print(name,dict(count),flush=True)
    vol=[v[-1] for v in disks(base,marker(base))]
    assert inspect(vol,1)=='666'
    # Change one binding byte and its complement per nonempty sector.
    changed=0
    for u,v in enumerate(vol):
        for n in range(21,41):
            if v[n*512:n*512+2]!=b'AX':continue
            for off in range(200,256):
                bad=bytearray(v)
                bad[n*512+off]^=1;bad[n*512+off+256]^=1
                args=vol.copy();args[u]=bytes(bad)
                assert inspect(args,1)=='000'
                changed+=1
    print('paired-byte edits refused:',changed)
    # All second strips rewound consistently, including the fifth.
    old=[v[0] for v in disks(base,marker(base))]
    assert inspect(old,1)=='177'
    assert inspect(old[:4]+vol[4:],1)=='000'
    assert inspect(vol[:2]+[vol[2],old[3],vol[4]],1)=='000'
    print('rewind all five strips:',inspect(old,1),'keep second reservation:',inspect(old[:4]+vol[4:],1))
    # Odd prefix ends at an intent, not a completed result; never retry on open.
    for n in range(1,17,2):
        v=old.copy()
        for j in (0,2):
            v[j]=base[j//2][:21*512]+bind(alt[j//2],n,marker(base))
        assert inspect(v,1)=='477'
        v[2]=base[1][:21*512]+bind(alt[1],n-1,marker(base))
        assert inspect(v,1)=='000'
    print('8 unresolved intents; 8 single-copy intents refused')
