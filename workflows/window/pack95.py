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
old=(B/'pause94.img').read_bytes()
assert sha256(old).hexdigest()=='1ba13d1acdac24cf8bc07254248243833c548dd39c6cf205dbded58d2aa1a189'
disk=bytearray(old)
work=(B/'work95.img').read_bytes()
assert len(work)==len(old)==1474560
table=b''
for role in range(3):
    for start in SPANS:
        off=(36+72*role+start)*512
        src=old[off:off+8192]
        buf=work[start*512:start*512+8192] if role==0 else src
        if start==2:
            label=b'SEED 94' if role else b'SEED 90'
            assert buf.count(label)==1
            buf=buf.replace(label,b'SEED 95')
        elif role:assert buf==src
        elif start==36:
            assert buf[:6144]==src[:6144]  # identical journal core
            assert buf[6144:]==(B/'work95.brake').read_bytes()
        disk[off:off+8192]=buf
        table+=pack('<I',crc32(buf))
for f,n in [('gate79.bin',3),('learned89.bin',1),('rule89.bin',1),('fit90.dat',1),('prefix88.bin',6)]:
    part=(B/f).read_bytes()
    assert part and disk.count(part)==old.count(part)==n
assert disk.count(b'PAUSED. Progress kept.')==1
stage=sys.argv[1]
if stage=='table':
    (B/'slots95.dat').write_bytes(table)
    sys.exit()
menu=(B/'menu95.bin').read_bytes()
assert len(menu)==4096 and menu.count(table)==1 and b'SEED 95' in menu
if stage=='menu-crc':
    print(hex(crc32(menu)))
    sys.exit()
boot=(B/'first95.bin').read_bytes()
assert stage=='image' and len(boot)==512 and boot[-2:]==b'\x55\xaa'
assert pack('<I',crc32(menu)) in boot
disk[:4608]=boot+menu
(B/'run95.img').write_bytes(disk)
