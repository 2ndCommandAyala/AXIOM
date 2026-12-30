"""Generate a separate dispatch core. Keep both the prior source and score intact."""
from pathlib import Path
from hashlib import sha256
from zlib import crc32
from struct import pack
import sys,json
sys.path.insert(0,str(Path(__file__).resolve().parent))
from split96 import source,run

assert __debug__
B=Path('build')
OLD='2a8bda578aab15a6f076cf1a393ed8db3512f5cd6408e3a256f1d15605555201'
CHECK="""
/* After primary readback and before writing the second copy the only
 * permitted difference is the single pending primary sector. The review
 * scan borrows B->sector, so regenerate the pending bytes afterwards.
 * write_one checks the external reservation and the target again. */
static int paired96(void)
{
    if (B->used>=MAX || progress83(0)!=0) return 0;
    encode();
    for (int u=2;u>=0;u-=2) {
        if (!medium((unsigned)u)) return 0;
        for (unsigned i=0;i<MAX;i++) {
            const byte *want=(!u && i==B->used)?B->sector:B->wire[i];
            if (!read_sector((unsigned)u,i+1,0,B->io) ||
                !equal(B->io,want,512)) return 0;
        }
    }
    return 1;
}
"""


def revised():
    s=source()
    entry='__attribute__((section(".text.entry")))'
    old='!write_one(0,lba) || !write_one(2,lba)'
    assert s.count(old)==s.count(entry)==1
    return s.replace(entry,CHECK+entry).replace(old,'!write_one(0,lba) || !paired96() || !write_one(2,lba)')


def assemble():
    # Change only the 6144-byte dispatch journal and its menu CRC chain.
    old=(B/'leave96.img').read_bytes()
    assert sha256(old).hexdigest()==OLD
    disk=bytearray(old)
    code=(B/'pair96.bin').read_bytes()
    assert 0<len(code)<=6144
    off=72*512
    assert old[off:off+8192]==(B/'work96.bin').read_bytes()
    disk[off:off+6144]=code.ljust(6144,bytes(1))
    table=bytearray((B/'slots96.dat').read_bytes())
    assert len(table)==36 and table[8:12]==pack('<I',crc32(old[off:off+8192]))
    table[8:12]=pack('<I',crc32(disk[off:off+8192]))
    menu=old[512:4608]
    assert menu.count(b'SEED 96')==1 and menu.count((B/'slots96.dat').read_bytes())==1
    assert menu.count(b' SEED 96')==1
    new=menu.replace((B/'slots96.dat').read_bytes(),bytes(table)).replace(b' SEED 96',b'SEED 96B')
    assert len(new)==len(menu)
    boot=old[:512]
    previous=pack('<I',crc32(menu))
    assert boot.count(previous)==1
    disk[:4608]=boot.replace(previous,pack('<I',crc32(new)))+new
    assert len(disk)==len(old) and disk[off+6144:]==old[off+6144:]
    for f in ('prefix88.bin','gate79.bin','learned89.bin','rule89.bin'):
        raw=(B/f).read_bytes()
        assert disk.count(raw)==old.count(raw)>0
    (B/'paired96.img').write_bytes(disk)


if __name__=='__main__':
    cmd,=sys.argv[1:]
    if cmd=='journal':(B/'paired96.c').write_text(revised())
    elif cmd=='image':assemble()
    else:
        assert cmd=='matrix' and (B/'paired96.c').read_text()==revised()
        base,guarded=run(source()),run(revised())
        assert base=={'unchanged':16,'one':368,'two':1312}
        assert guarded=={'unchanged':16,'one':1680}
        print(json.dumps(dict(original=base,paired=guarded),sort_keys=True))
