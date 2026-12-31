"""Four fixed 16-sector spans per role. The extra two pages contain no candidate bytecode."""
from hashlib import sha256
from pathlib import Path
from struct import pack
from zlib import crc32
import sys
B=Path('build')
assert __debug__
def crc(buf):return pack('<I',crc32(buf))
def swap(buf,old,new):
    assert buf.count(old)==1 and len(old)==len(new),old
    return buf.replace(old,new)
def build(step):
    prior=(B/'cost100.img').read_bytes()
    assert sha256(prior).hexdigest()=='4cafa6c22bbd47208541e43d429a3810189e825de958692943855b83e996dc56'
    work=(B/'work101.img').read_bytes()
    disk=bytearray(prior)
    assert len(work)==len(disk)==1474560
    table=b''
    for i in range(6):
        for offset in (2,18,36,54):
            start=(36+72*i+offset)*512
            buf=prior[start:start+8192]
            if offset==54:assert not any(buf)
            if i%3==0 and offset in (2,18,54):
                buf=work[offset*512:offset*512+8192]
                if offset==2:
                    text=b'SHIFT '+(b'1' if not i else b'2')+b' SEED 101'
                    buf=swap(buf,b'          SEED 90',text.ljust(17))
            elif offset==2:buf=swap(buf,b'SEED 100',b'SEED 101')
            elif offset==36:
                name=('first' if i<3 else 'next')+('WORK','REVIEW','REPAIR')[i%3]
                raw=(B/(name+'101.bin')).read_bytes()
                assert 0<len(raw)<=6144
                tail=(B/'brake101.bin').read_bytes() if not i%3 else buf[6144:]
                buf=raw.ljust(6144,b'\0')+tail
            elif i==4 and offset==18:
                buf=swap(buf,b'?WGOMwg?',b'?WLOMwl?')
                buf=swap(buf,b'G direct: fresh. w/g',b'L Lisp  : fresh. w/l')
            assert len(buf)==8192
            disk[start:start+8192]=buf
            table+=crc(buf)
    assert len(table)==96
    if step=='table':
        (B/'slots101.dat').write_bytes(table)
        return
    menu=(B/'menu101.bin').read_bytes()
    assert len(menu)==4096 and menu.count(table)==1
    boot=swap(prior[:512],crc(prior[512:4608]),crc(menu))
    disk[:4608]=swap(boot,b'AXIOM 100:',b'AXIOM 101:')+menu
    assert disk.count(b'SEED 101')==7 and not disk.count(b'SEED 100')
    for name in ['learned89.bin','gate79.bin','prefix88.bin','fit90.dat']:
        raw=(B/name).read_bytes()
        assert disk.count(raw)==prior.count(raw)>0
    assert disk.count((B/'lisp.bin').read_bytes())==2
    assert not disk.count((B/'compact100.bin').read_bytes())
    assert step=='image'
    (B/'native101.img').write_bytes(disk)
if __name__=='__main__':build(sys.argv[1])
