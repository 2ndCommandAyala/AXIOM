"""Keep Seed 90's workers and supervisor. Only the label, prompt and journals change."""
from pathlib import Path
from hashlib import sha256
from struct import pack
from zlib import crc32
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from layout85 import SPANS

assert __debug__
B=Path('build')


def assemble(stage):
    prior=(B/'preview90.img').read_bytes()
    assert sha256(prior).hexdigest()=='a1c0d37740f2ad57c31a029fd7f86493a1d08a85b946e64a2284256882c537b9'
    disk=bytearray(prior)
    guard=(B/'prefix88.bin').read_bytes()
    table=b''
    for i,(role,old) in enumerate(zip(('work','review','repair'),(90,83,84),strict=True)):
        src=(B/(role+'92.bin')).read_bytes()
        assert len(src)<=8192 and src.count(guard)==1 and src.count(b'AXIOM92-MARK-0000001')==1
        base=36+72*i
        for start in SPANS:
            off=(base+start)*512
            buf=prior[off:off+8192]
            if start==2:
                label=('SEED '+str(old)).encode()
                assert buf.count(label)==1
                buf=buf.replace(label,b'SEED 92')
            elif start==36:
                buf=src.ljust(8192,bytes(1))
            elif i==1:
                oldask=b'Accept this complete set locally? Y confirms. Esc cancels.'
                newask=b'Reserve then accept locally? Y confirms. Esc cancels.'
                assert buf.count(oldask)==1 and len(newask)<=len(oldask)
                buf=buf.replace(oldask,newask.ljust(len(oldask),bytes(1)))
            disk[off:off+8192]=buf
            table+=pack('<I',crc32(buf))
    assert len(table)==36 and len({table[k:k+12] for k in (0,12,24)})==3
    assert disk.count(guard)==6 and len(disk)==1474560
    for name in ('learned89.bin','rule89.bin','fit90.dat','gate79.bin'):
        data=(B/name).read_bytes()
        assert len(data)>0 and disk.find(data)==prior.find(data)>=0
    if stage=='table':
        (B/'slots92.dat').write_bytes(table)
        return
    menu=(B/'menu92.bin').read_bytes()
    assert len(menu)==4096 and menu.count(table)==1 and b'SEED 92' in menu
    if stage=='menu-crc':
        print(hex(crc32(menu)))
        return
    boot=(B/'first92.bin').read_bytes()
    assert stage=='image' and len(boot)==512 and boot[-2:]==b'\x55\xaa'
    assert pack('<I',crc32(menu)) in boot
    disk[:4608]=boot+menu
    (B/'outside92.img').write_bytes(disk)


if __name__=='__main__':assemble(sys.argv[1])
