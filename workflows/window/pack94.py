"""Replace dispatch only. Keep the prior review and repair spans, except labels."""
from pathlib import Path
from hashlib import sha256
from struct import pack
from zlib import crc32
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from layout85 import SPANS

assert __debug__
B=Path('build')
old=(B/'brake93.img').read_bytes()
assert sha256(old).hexdigest()=='45c49a2d790caf13cfe7397129ab19eeeb87f534e6a87fe4b76bf0d443f954dd'
disk=bytearray(old)
work=(B/'work94.img').read_bytes()
assert len(work)==len(old)==1474560
table=b''
for role in range(3):
    for start in SPANS:
        off=(36+72*role+start)*512
        src=old[off:off+8192]
        buf=work[start*512:start*512+8192] if role==0 else src
        if start==2:
            label=b'SEED 93' if role else b'SEED 90'
            assert buf.count(label)==1
            buf=buf.replace(label,b'SEED 94')
        elif role or start==36:assert buf==src
        disk[off:off+8192]=buf
        table+=pack('<I',crc32(buf))
for f,n in [('gate79.bin',3),('learned89.bin',1),('rule89.bin',1),('fit90.dat',1),('prefix88.bin',6)]:
    part=(B/f).read_bytes()
    assert part and disk.count(part)==old.count(part)==n
assert disk.count(b'PAUSED. Progress kept.')==1
stage=sys.argv[1]
if stage=='table':
    (B/'slots94.dat').write_bytes(table)
    sys.exit()
menu=(B/'menu94.bin').read_bytes()
assert len(menu)==4096 and menu.count(table)==1 and b'SEED 94' in menu
if stage=='menu-crc':
    print(hex(crc32(menu)))
    sys.exit()
boot=(B/'first94.bin').read_bytes()
assert stage=='image' and len(boot)==512 and boot[-2:]==b'\x55\xaa'
assert pack('<I',crc32(menu)) in boot
disk[:4608]=boot+menu
(B/'pause94.img').write_bytes(disk)
