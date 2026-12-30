"""Build a fixed-slot image. Both paths must carry the identical new guard."""
from pathlib import Path
from hashlib import sha256
from struct import pack
from zlib import crc32
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from layout85 import SPANS

assert __debug__
B=Path('build')
ROLES=('work','review','repair')


def assemble(stage):
    prior=(B/'return86.img').read_bytes()
    assert sha256(prior).hexdigest()=='6c9ea7de3134cbcf9ca55438dd997ae6e29ea54c002fa0b31af72fc82a617340'
    guard=(B/'prefix88.bin').read_bytes()
    original=(B/'prefix81.bin').read_bytes()
    assert guard!=original and len(guard)>100
    medium=bytearray(len(prior))
    table=bytearray()
    for i,name in enumerate(ROLES):
        data=(B/(name+'88.img')).read_bytes()
        before=(B/(name+'86.img')).read_bytes()
        assert len(data)==len(before)==1474560
        assert data.count(guard)==2 and not data.count(original)
        for start in SPANS:
            dst=512*(36*(1+2*i)+start)
            src=start*512
            span=data[src:src+8192]
            assert prior[dst:dst+8192]==before[src:src+8192]
            if start==SPANS[0]:
                assert span.count(b'Return to boot menu?')==1
            else:
                assert span.count(guard)==1 and before[src:src+8192].count(original)==1
            assert not any(medium[dst:dst+8192])
            medium[dst:dst+8192]=span
            table+=pack('<I',crc32(span))
    assert len(table)==36 and len({bytes(table[i:i+12]) for i in (0,12,24)})==3
    if stage=='table':
        (B/'slots88.dat').write_bytes(table)
        return
    menu=(B/'menu88.bin').read_bytes()
    assert len(menu)==4096 and menu.count(table)==1 and b'SEED 88' in menu
    if stage=='menu-crc':
        print(hex(crc32(menu)))
        return
    boot=(B/'first88.bin').read_bytes()
    assert stage=='image' and len(boot)==512 and boot[-2:]==b'\x55\xaa'
    assert pack('<I',crc32(menu)) in boot
    medium[:4608]=boot+menu
    assert medium.count(guard)==6
    (B/'critical88.img').write_bytes(medium)


if __name__=='__main__': assemble(sys.argv[1])
