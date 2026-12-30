"""Package three pinned guest payloads on a single disposable BIOS floppy."""
from pathlib import Path
from hashlib import sha256
from struct import pack
from zlib import crc32
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from layout85 import SLOTS,SPANS

assert __debug__
BUILD=Path('build')


def parts():
    for i,(name,pin) in enumerate(SLOTS.items()):
        src=(BUILD/(name+'.img')).read_bytes()
        assert len(src)==1474560 and sha256(src).hexdigest()==pin
        masked=bytearray(len(src))
        for start in SPANS:
            assert start%18+16<=18
            span=slice(512*start,512*(start+16))
            masked[span]=src[span]
            yield 512*((1+2*i)*36+start),src[span]
        assert src[512:]==masked[512:]


def main(stage):
    if stage=='menu-crc':
        data=(BUILD/'menu85.bin').read_bytes()
        assert len(data)==4096
        print(hex(crc32(data)))
        return
    blocks=list(parts())
    table=b''.join(pack('<I',crc32(b)) for off,b in blocks)
    assert len(table)==36 and len(set(table[i:i+12] for i in (0,12,24)))==3
    if stage=='table':
        (BUILD/'slots85.dat').write_bytes(table)
        return
    assert stage=='image'
    boot=(BUILD/'first85.bin').read_bytes()
    menu=(BUILD/'menu85.bin').read_bytes()
    assert len(boot)==512 and boot[-2:]==b'\x55\xaa'
    assert len(menu)==4096 and menu.count(table)==1 and pack('<I',crc32(menu)) in boot
    image=bytearray(1474560)
    image[:4608]=boot+menu
    last=36*512
    for off,b in blocks:
        assert last<=off and off+len(b)<=len(image) and len(b)==8192
        image[off:off+8192]=b
        last=off+8192
    (BUILD/'roles85.img').write_bytes(image)


if __name__=='__main__':main(sys.argv[1])
