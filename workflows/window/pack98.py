"""Change only second review code, visible seed labels and the loader CRC chain."""
from pathlib import Path
from hashlib import sha256
from struct import pack
from zlib import crc32
import sys

assert __debug__
B=Path('build')
OLD='98ad09c1b77b35e4eab2d116b8d3c876fcfa6296180e5cb5a99add86b6dac308'
def crc(b):return pack('<I',crc32(b))


def table(disk):
    return b''.join(crc(disk[k:k+8192]) for i in range(6)
                    for j in (2,18,36) for k in [(36+72*i+j)*512])


def build(name):
    base=(B/(name+'97.img')).read_bytes()
    if name=='two':assert sha256(base).hexdigest()==OLD
    source=(B/'compare98.img').read_bytes()
    disk=bytearray(base)
    assert len(source)==len(disk)==1474560
    for i in range(6):
        start=(36+72*i)*512
        if i==4:
            for n in (2,18):
                at=start+n*512
                raw=source[n*512:n*512+8192]
                if n==2:
                    label=b'           SEED 83'
                    assert raw.count(label)==1
                    raw=raw.replace(label,b'  SHIFT 2  SEED 97')
                else:
                    old=b'Accept this complete set locally? Y confirms. Esc cancels.'
                    ask=b'Reserve then accept locally? Y confirms. Esc cancels.'
                    assert raw.count(old)==1 and raw.count(b'C compares sealed shifts')==1
                    raw=raw.replace(old,ask.ljust(len(old),b'\0'))
                disk[at:at+8192]=raw
        a=start+1024
        first=disk[a:a+8192]
        assert first.count(b'SEED 97')==1
        disk[a:a+8192]=first.replace(b'SEED 97',b'SEED 98')
        tail=start+36*512
        assert disk[tail:tail+8192]==base[tail:tail+8192]
    for namepart in ('prefix88.bin','learned89.bin','rule89.bin','gate79.bin','fit90.dat'):
        blob=(B/namepart).read_bytes()
        assert disk.count(blob)==base.count(blob)>0
    menu=base[512:4608]
    assert menu.count(table(base))==menu.count(b'SEED 97')==1
    new=menu.replace(table(base),table(disk)).replace(b'SEED 97',b'SEED 98')
    boot=base[:512]
    assert boot.count(crc(menu))==boot.count(b'AXIOM 97:')==1
    disk[:4608]=boot.replace(crc(menu),crc(new)).replace(b'AXIOM 97:',b'AXIOM 98:')+new
    assert len(disk)==len(base) and disk.count(b'SEED 98')==7
    (B/(('history' if name=='two' else name)+'98.img')).write_bytes(disk)


if __name__=='__main__':
    arg,=sys.argv[1:]
    build(arg)
