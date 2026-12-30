"""Host adapter only. Compile the same open path with simulated reads and no ATA writes."""
from pathlib import Path
from itertools import product
from tempfile import TemporaryDirectory
from collections import Counter
import ctypes,sys,subprocess,json
sys.path.insert(0,str(Path(__file__).resolve().parent))
from matrix91 import ADAPTER,WRAPPER,PINS
from base92 import source
from record92 import sets,mark,sha256,SERIAL,C

assert __debug__
MODES=('missing','unused','matching','other')


def readers(tmp):
    for name,pin in PINS.items():assert sha256(Path(name).read_bytes()).hexdigest()==pin
    shim=ADAPTER.replace('slots[4]','slots[5]').replace('u>3','u>4')
    shim=shim.replace('if (!id)', 'if (!slots[u]) return 0;\n    if (!id)')
    shim=shim.replace('0000001"};', '0000001","'+SERIAL+'"};')
    wrapper=WRAPPER.replace('byte *d)','byte *d,const byte *e)').replace('slots[3]=d;', 'slots[3]=d;slots[4]=e;')
    assert SERIAL in shim and 'slots[4]=e' in wrapper
    (tmp/'host92.h').write_text(shim)
    s=source()
    assert s==Path('build/journal92.c').read_text()
    for a,b in (('((byte *)0x100000)','page'),('((byte *)0x1002a0)','(page+0x2a0)'),
                ('#define B ((Book *)0x114000)','static Book book;\n#define B (&book)')):
        assert s.count(a)==1
        s=s.replace(a,b)
    src=tmp/'read92.c'
    src.write_text(s+wrapper)
    for i,flags in enumerate((['-DPREVIEW90'],['-DREVIEWER83'],['-DREVIEWER83','-DREPAIR84'])):
        lib=tmp/f'read{i}.so'
        subprocess.run(['cc','-std=c11','-O2','-shared','-fPIC','-Werror','-Ix64','-DHOST92',
            '-DSET83',*flags,str(src),'workflows/window/prefix88.c','-o',str(lib)],check=True)
        f=ctypes.CDLL(str(lib)).inspect
        f.argtypes=[ctypes.c_char_p]*5
        f.restype=ctypes.c_uint
        yield f


def run(tag):
    work=[sets(tag,k=i)[0] for i in range(9)]
    review=[work[-1]]+[sets(tag,step=i)[0] for i in range(2,6)]
    full=review[-1]
    other=sets(tag,'other',step=5)
    good=sets(tag,step=5)
    assert other[1]!=good[1] and other[1][128:]==good[1][128:] and other[0][4]!=full[4]
    variants=(None,work[0][4],full[4],other[0][4])
    slots=[[row[k] for row in (work if k<2 else review[::2])] for k in (0,2,1,3)]
    assert [len(set(x)) for x in slots]==[9,3,9,3]
    keys=lambda r:tuple(sha256(r[k]).digest() for k in (0,2,1,3))
    whole={keys(r):mode for r,mode in zip(work+review[1:],['177']+['277']*7+['357']+['775']*3+['666'],strict=True)}
    digests=[[sha256(d).digest() for d in group] for group in slots]
    results={}
    with TemporaryDirectory() as root:
        apps=list(readers(Path(root)))
        for mode,w in zip(MODES,variants,strict=True):
            rows=[]
            for ix in product(range(9),range(3),range(9),range(3)):
                disks=[group[k] for group,k in zip(slots,ix,strict=True)]
                known=whole.get(tuple(group[k] for group,k in zip(digests,ix,strict=True)))
                allowed={'unused':('177','277','357'),'matching':('775','666')}.get(mode,())
                got=''.join(str(fn(*disks,w)) for fn in apps)
                assert got==(known if known in allowed else '000'),(ix,mode,known,got)
                rows.append(got)
            results[mode]=''.join(rows)
    return results


if __name__=='__main__':
    data=run('92AAA012')
    for mode,x in data.items():print(mode,dict(Counter(x[i:i+3] for i in range(0,len(x),3))))
