"""Build the three existing roles, with a protected stop routine in each."""
from pathlib import Path
from struct import pack
from zlib import crc32
from hashlib import sha256
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from layout85 import SPANS

assert __debug__
B=Path('build')
prior=(B/'outside92.img').read_bytes()
assert sha256(prior).hexdigest()=='8b6ce0fc09eb71386f3150d5613052a58c35f87455fbefbde77ba906cadd5abf'
disk=bytearray(len(prior))
table=b''
for i,(role,old) in enumerate(zip(('work','review','repair'),(90,83,84),strict=True)):
    src=(B/(role+'93.img')).read_bytes()
    for start in SPANS:
        off=(36+72*i+start)*512
        buf=src[start*512:start*512+8192]
        if start==2:
            label=('SEED '+str(old)).encode()
            assert buf.count(label)==1
            buf=buf.replace(label,b'SEED 93')
        elif start==36:
            assert buf==(B/(role+'93.bin')).read_bytes()
        elif i==1:
            oldask=b'Accept this complete set locally? Y confirms. Esc cancels.'
            newask=b'Reserve then accept locally? Y confirms. Esc cancels.'
            assert buf.count(oldask)==1 and len(newask)<=len(oldask)
            buf=buf.replace(oldask,newask.ljust(len(oldask),b'\0'))
        assert len(buf)==8192 and not any(disk[off:off+8192])
        disk[off:off+8192]=buf
        table+=pack('<I',crc32(buf))
assert len(table)==36 and len({table[k:k+12] for k in (0,12,24)})==3
for f,n in [('gate79.bin',3),('learned89.bin',1),('rule89.bin',1),('fit90.dat',1),('prefix88.bin',6)]:
    part=(B/f).read_bytes()
    assert part and disk.count(part)==prior.count(part)==n,(f,disk.count(part),prior.count(part))
stage=sys.argv[1]
if stage=='table':
    (B/'slots93.dat').write_bytes(table)
    sys.exit()
menu=(B/'menu93.bin').read_bytes()
assert len(menu)==4096 and menu.count(table)==1 and b'SEED 93' in menu
if stage=='menu-crc':
    print(hex(crc32(menu)))
    sys.exit()
boot=(B/'first93.bin').read_bytes()
assert stage=='image' and len(boot)==512 and boot[-2:]==b'\x55\xaa'
assert pack('<I',crc32(menu)) in boot
disk[:4608]=boot+menu
(B/'brake93.img').write_bytes(disk)
