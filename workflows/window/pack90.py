"""Replace dispatch only. Preserve both non-dispatch slots byte for byte."""
from hashlib import sha256
from pathlib import Path
from struct import pack
from zlib import crc32
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from layout85 import SPANS

assert __debug__
B=Path('build')


def assemble(stage):
    if stage=='fit':
        from pilot90 import train
        fit=bytes(train())
        assert sha256(fit).hexdigest()=='368c95d2cfd2d5fbb0bd3064361fe85c42ca92a6b3c1836c3c84f34789d8055d'
        (B/'fit90.dat').write_bytes(fit)
        return
    prior=(B/'advice89.img').read_bytes()
    assert sha256(prior).hexdigest()=='875901aafa1b1672397f4c0e9e5c2609d45a92e6eaac389cf97699d38044bbc3'
    disk=bytearray(prior)
    data=(B/'work90.img').read_bytes()
    assert len(data)==len(disk)==1474560
    for start in SPANS:
        src=start*512
        dst=(36+start)*512
        disk[dst:dst+8192]=data[src:src+8192]
    assert disk[108*512:]==prior[108*512:]  # acceptance and repair
    assert disk[72*512:88*512]==(B/'journal90.bin').read_bytes().ljust(8192,bytes(1))
    assert disk[38*512:54*512].count((B/'fit90.dat').read_bytes())==1
    table=b''
    for i in range(3):
        for start in SPANS:
            offset=(36*(1+2*i)+start)*512
            table+=pack('<I',crc32(disk[offset:offset+8192]))
    assert len({table[i:i+12] for i in (0,12,24)})==3
    for n in ('learned89','rule89','gate79'):
        program=(B/(n+'.bin')).read_bytes()
        assert 0<len(program)<=4096 and data[1024:9216].count(program)==1
        if n!='gate79':assert disk.count(program)==1
    assert disk.count((B/'prefix88.bin').read_bytes())==6
    if stage=='table':
        (B/'slots90.dat').write_bytes(table)
        return
    menu=(B/'menu90.bin').read_bytes()
    assert len(menu)==4096 and menu.count(table)==1 and b'SEED 90' in menu
    if stage=='menu-crc':
        print(hex(crc32(menu)))
        return
    boot=(B/'first90.bin').read_bytes()
    assert stage=='image' and len(boot)==512 and boot[-2:]==b'\x55\xaa'
    assert pack('<I',crc32(menu)) in boot
    disk[:4608]=boot+menu
    (B/'preview90.img').write_bytes(disk)


if __name__=='__main__':assemble(sys.argv[1])
