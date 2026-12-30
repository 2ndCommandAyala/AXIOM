"""Assemble a disposable reset-capable medium; keep the old roles pinned."""
import sys
from hashlib import sha256
from pathlib import Path
from struct import pack
from zlib import crc32
sys.path.insert(0,str(Path(__file__).resolve().parent))
from layout85 import SLOTS, SPANS

assert __debug__
BUILD=Path('build')
NAMES=('work86','review86','repair86')


def assemble(step):
    assert sha256((BUILD/'roles85.img').read_bytes()).hexdigest()==(
        '02d659b0581ffd5dfbb47ed4182b90e9656269b0bbe47843831ae79337259bdb')
    medium=bytearray(1474560)
    table=bytearray()
    for i,(prior,pin) in enumerate(SLOTS.items()):
        old=(BUILD/(prior+'.img')).read_bytes()
        role=(BUILD/(NAMES[i]+'.img')).read_bytes()
        assert sha256(old).hexdigest()==pin and len(old)==len(role)==len(medium)
        assert old[:1024]==role[:1024] and old[9216:]==role[9216:]
        assert role.count(b'Return to boot menu?')==1
        for start in SPANS:
            pointer=(36*(1+2*i)+start)*512
            span=role[start*512:start*512+8192]
            assert not any(medium[pointer:pointer+8192])
            medium[pointer:pointer+8192]=span
            table+=pack('<I',crc32(span))
    assert len(table)==36 and len({bytes(table[i:i+12]) for i in (0,12,24)})==3
    if step=='table':
        (BUILD/'slots86.dat').write_bytes(table)
        return
    menu=(BUILD/'menu86.bin').read_bytes()
    assert len(menu)==4096 and menu.count(table)==1
    if step=='menu-crc':
        print(hex(crc32(menu)))
        return
    boot=(BUILD/'first86.bin').read_bytes()
    assert step=='image' and len(boot)==512 and boot[-2:]==b'\x55\xaa'
    assert pack('<I',crc32(menu)) in boot
    medium[:4608]=boot+menu
    (BUILD/'return86.img').write_bytes(medium)


if __name__=='__main__': assemble(sys.argv[1])
