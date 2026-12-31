"""Install G100 in both dispatch roles of the pinned image, retaining the same
reserved slot and user page. The selector copies only the actual program.
"""
from pathlib import Path
from hashlib import sha256
from struct import pack
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from pack98 import B,crc,table
assert __debug__

def replace(buf,old,new):
    assert len(old)==len(new) and buf.count(old)==1
    return buf.replace(old,new)

def install(buf):
    old=(B/'rule89.bin').read_bytes()
    assert sha256(old).hexdigest()=='e7e660d65a753f86751051824524c58589986dda718412acc0a838a14667b202'
    new=(B/'compact100.bin').read_bytes()
    assert 0<len(new)<=len(old)
    addr=0x8000+buf.index(old)
    def selector(n):
        # pick89: mov esi,rule89; mov ecx,program_length; ret
        return b'\xbe'+pack('<I',addr)+b'\xb9'+pack('<I',n)+b'\xc3'
    buf=replace(buf,selector(len(old)),selector(len(new)))
    return replace(buf,old,new.ljust(len(old),b'\0'))

def build():
    base=(B/'source99.img').read_bytes()
    assert sha256(base).hexdigest()=='b2c28caeabb2317940a76715079b1a0d96258084e36811af8c7c8422ee7daa0b'
    disk=bytearray(base)
    for i in range(6):
        entry=(38+i*72)*512
        page=replace(base[entry:entry+8192],b' SEED 99',b'SEED 100')
        if i%3==0:page=install(page)
        disk[entry:entry+8192]=page
        name=('first' if i<3 else 'next')+('WORK','REVIEW','REPAIR')[i%3]
        off=(72+72*i)*512
        raw=(B/(name+'100.bin')).read_bytes()
        assert 0<len(raw)<=6144
        disk[off:off+6144]=raw.ljust(6144,b'\0')
    menu=base[512:4608]
    new=replace(replace(menu,table(base),table(disk)),b' SEED 99',b'SEED 100')
    boot=replace(base[:512],b'AXIOM 99: ',b'AXIOM 100:')
    disk[:4608]=replace(boot,crc(menu),crc(new))+new
    assert len(disk)==1474560 and disk.count(b'SEED 100')==7
    assert new.count(table(disk))==1 and not disk.count((B/'rule89.bin').read_bytes())
    assert disk.count((B/'compact100.bin').read_bytes())==2
    for filename in ['learned89.bin','gate79.bin','prefix88.bin','fit90.dat']:
        blob=(B/filename).read_bytes()
        assert base.count(blob)==disk.count(blob)>0
    (B/'cost100.img').write_bytes(disk)

if __name__=='__main__':build()
