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
    prior=(B/'critical88.img').read_bytes()
    assert sha256(prior).hexdigest()=='ef030fe67615903d1f148a850de9c6c9c78e85921b388149362cf21469d6bd61'
    disk=bytearray(prior)
    data=(B/'work89.img').read_bytes()
    assert len(data)==len(disk)==1474560
    for start in SPANS:
        src=start*512
        dst=(36+start)*512
        disk[dst:dst+8192]=data[src:src+8192]
    assert disk[72*512:]==prior[72*512:]  # journal and remaining roles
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
        (B/'slots89.dat').write_bytes(table)
        return
    menu=(B/'menu89.bin').read_bytes()
    assert len(menu)==4096 and menu.count(table)==1 and b'SEED 89' in menu
    if stage=='menu-crc':
        print(hex(crc32(menu)))
        return
    boot=(B/'first89.bin').read_bytes()
    assert stage=='image' and len(boot)==512 and boot[-2:]==b'\x55\xaa'
    assert pack('<I',crc32(menu)) in boot
    disk[:4608]=boot+menu
    (B/'advice89.img').write_bytes(disk)


if __name__=='__main__':assemble(sys.argv[1])
