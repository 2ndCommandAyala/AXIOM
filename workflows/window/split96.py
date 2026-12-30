"""Host-only inter-copy fault matrix. In-memory reads and writes; no hardware path."""
from pathlib import Path
from tempfile import TemporaryDirectory
from hashlib import sha256
from collections import Counter
import ctypes,subprocess,sys,json
sys.path.insert(0,str(Path(__file__).resolve().parent))
from matrix91 import ADAPTER
from record92 import SERIAL,sets

assert __debug__
PIN='6b21026911a469a41879bcf5c32b1ab61516b45b708c0d47f051fc8a5377b3ce'
def source():
    s=Path('build/journal93.c').read_bytes()
    assert sha256(s).hexdigest()==PIN
    return s.decode()

STORE="""
static byte media[5][21*512];
static unsigned count,bad,where;
static int simulated(unsigned u,unsigned lba) {
    if (u>2 || u!=2*count || !lba || lba>20) abort();
    memcpy(media[u]+lba*512,B->sector,512);
    count++;
    if (count==1 && bad<5) media[bad][512*where]^=1;
    return 1;
}
"""
WRAP="""
unsigned exercise(const byte *p,unsigned at,unsigned unit,unsigned sector) {
    if(at<1 || at>16 || unit>5 || sector>20) abort();
    memset(page,0,sizeof(page));
    memset(media,0,sizeof(media));
    for(unsigned j=0;j<5;j++) {
        slots[j]=media[j];
        memcpy(media[j],p+j*21*512,(j==0 || j==2)?at*512:512);
    }
    unsigned k=journal82(0,0);
    if(k!=(at==1?EMPTY:(at&1)?LOCKED:UNCERTAIN)) abort();
    const byte *next=p+at*512;
    memcpy(LIVE,next+24,WIDTH);
    RAM[0x200]=LIVE[32+8*LIVE[INDEX]];
    count=0;bad=unit;where=sector;
    unsigned ok=journal82((at&1)?1:2,0);
    if(ok && (memcmp(media[0]+at*512,next,512) || memcmp(media[2]+at*512,next,512))) abort();
    return 10*count+ok;
}
"""


def run(s):
    shim=ADAPTER.replace('slots[4]','slots[5]').replace('u>3','u>4')
    shim=shim.replace('0000001"};', '0000001","'+SERIAL+'"};')
    h=Path('x64/witness92.h').read_text()
    # Retain the same write eligibility and target checks; replace ATA
    # issue/flush/readback only, with a synchronous successful store.
    a=h.index('static int write_one')
    b=h.index('#ifdef REVIEWER83',a)
    c=h.index('    unsigned port=',b)
    h=h[:a]+STORE+h[a:h.index('#ifdef HOST92',a)]+h[b:c]+'    return simulated(u,lba);\n}\n'
    for old,new in (('#include "witness92.h"',h),('((byte *)0x100000)','page'),
                    ('((byte *)0x1002a0)','(page+0x2a0)'),
                    ('#define B ((Book *)0x114000)','static Book book;\n#define B (&book)')):
        assert s.count(old)==1
        s=s.replace(old,new)
    files=sets('F096A001')[0]
    wire=b''.join(files[u][:21*512] for u in (0,2,1,3,4))
    with TemporaryDirectory() as d:
        p=Path(d)
        (p/'host92.h').write_text(shim)
        (p/'adapter.c').write_text(s+WRAP)
        lib=p/'adapter.so'
        subprocess.run(['cc','-std=c11','-O2','-shared','-fPIC','-Werror','-Ix64',
            '-DHOST92','-DSET83','-DPREVIEW90',str(p/'adapter.c'),'workflows/window/prefix88.c',
            '-o',str(lib)],check=True)
        f=ctypes.CDLL(str(lib)).exercise
        f.argtypes=[ctypes.c_char_p]+[ctypes.c_uint]*3
        f.restype=ctypes.c_uint
        totals=Counter()
        for step in range(1,17):
            assert f(wire,step,5,0)==21
            totals['unchanged']+=1
            for unit in range(5):
                for sector in range(21):
                    value=f(wire,step,unit,sector)
                    assert value in (10,20),(step,unit,sector,value)
                    totals['one' if value==10 else 'two']+=1
        return dict(totals)


if __name__=='__main__':
    data=run(source())
    print(json.dumps(data,sort_keys=True))
