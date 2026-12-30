"""Six fixed, CRC-checked destinations. No writable slot numbers."""
from pathlib import Path
from hashlib import sha256
from struct import pack
from zlib import crc32
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from layout85 import SPANS

assert __debug__
B=Path('build')
def menu():
    p=Path('x64/menu85.asm').read_bytes()
    assert sha256(p).hexdigest()=='f2483b9df04e266bc4ef63cb60342042fac122339ad45a0e42823eb621c5c5f2'
    code=p.decode().split('%ifdef SELECT96')[0]
    assert code.count('cmp al,4')==code.count('cmp al,2')-1==code.count('cmp bx,2')==1
    code=code.replace('cmp al,4','cmp al,7').replace('cmp al,2\n    ja refused','cmp al,5\n    ja refused').replace('cmp bx,2','cmp bx,5')
    assert 'cmp al,5' in code and 'cmp al,2\n    jb cancel' in code
    code+="""
title85 db 'AXIOM   /   ONE ROLE, ONE SHIFT                     SEED 97',0
one85 db   '1   Dispatch 1       4   Dispatch 2     Run or inspect a shift.',0
two85 db   '2   Review 1         5   Review 2       Local acceptance only.',0
three85 db '3   Recovery 1       6   Recovery 2     Repair a partial review.',0
limits85 db 'Shift 2 needs a sealed first shift. No choice grants work.',0
keys85 db '1 to 6   Choose       Esc   Cancel       F10   Stop',0
ready85 db 'No role selected. Waiting for a local choice.',0
loading85 db 'Checking selected role...',0
asks dw a,b,c,d,e,f
a db 'Start DISPATCH? Shift 1. Y confirms. Esc cancels.',0
b db 'Start REVIEW? Shift 1. Y confirms. Esc cancels.',0
c db 'Start RECOVERY? Shift 1. Y confirms. Esc cancels.',0
d db 'Start DISPATCH? Shift 2. Y confirms. Esc cancels.',0
e db 'Start REVIEW? Shift 2. Y confirms. Esc cancels.',0
f db 'Start RECOVERY? Shift 2. Y confirms. Esc cancels.',0
cancel85 db 'Cancelled. No role selected. Choose 1 to 6.',0
stop85 db 'STOPPED. Restart required.',0
refused85 db 'ROLE REFUSED. Read or integrity check failed. Restart required.',0
role db 0xff
cylinder db 0
checks: incbin 'build/slots97.dat'
times 4096-($-$$) db 0
"""
    (B/'selector97.asm').write_text(code)


def crc(data):return pack('<I',crc32(data))


def image(mode):
    old=(B/'paired96.img').read_bytes()
    assert sha256(old).hexdigest()=='db1dc5e58063346eb5c55e68975b9e467bac786d104734e8dc4271d65ec77727'
    disk=bytearray(old)
    assert not any(disk[7*36*512:])
    table=b''
    for index in range(6):
        role=index%3
        for start in SPANS:
            off=(36+role*72+start)*512
            dest=(36+index*72+start)*512
            buf=old[off:off+8192]
            if start==2:
                label=b'           SEED 96'
                assert buf.count(label)==1
                new=b'  SHIFT '+(b'1' if index<3 else b'2')+b'  SEED 97'
                assert len(label)==len(new)
                buf=buf.replace(label,new)
            if start==36:
                name=('first' if index<3 else 'next')+('WORK','REVIEW','REPAIR')[role]
                code=(B/(name+'97.bin')).read_bytes()
                assert 0<len(code)<=6144
                buf=code.ljust(6144,b'\0')+buf[6144:]
            assert len(buf)==8192
            disk[dest:dest+8192]=buf
            table+=crc(buf)
    assert len(table)==72
    if mode=='table':
        (B/'slots97.dat').write_bytes(table)
        return
    menu=(B/'menu97.bin').read_bytes()
    assert len(menu)==4096 and menu.count(table)==1
    if mode=='crc':
        print(hex(crc32(menu)))
        return
    boot=(B/'first97.bin').read_bytes()
    assert len(boot)==512 and boot[-2:]==bytes.fromhex('55aa') and crc(menu) in boot
    disk[:4608]=boot+menu
    assert mode=='image' and len(disk)==1474560
    for part in ('gate79.bin','learned89.bin','rule89.bin','prefix88.bin','fit90.dat'):
        b=(B/part).read_bytes()
        assert disk.count(b)==2*old.count(b)>0
    (B/'two97.img').write_bytes(disk)


def interrupted(which):
    # Test fixtures only. Halt just after one verified sector; never
    # boot this variant for a recovery or a scored two-shift sequence.
    path=B/'two97.img'
    slot=3 if which.startswith('work') else 4
    assert which in [x+'Cut'+str(n) for x,k in [('work',4),('review',5)] for n in range(1,k+1)]
    disk=bytearray(path.read_bytes())
    code=(B/(which+'97.bin')).read_bytes()
    off=(72+72*slot)*512
    before=disk[off:off+8192]
    assert 0<len(code)<=6144
    disk[off:off+6144]=code.ljust(6144,b'\0')
    block=bytearray((B/'slots97.dat').read_bytes())
    old=bytes(block)
    i=slot*12+8
    assert block[i:i+4]==crc(before)
    block[i:i+4]=crc(disk[off:off+8192])
    menu=disk[512:4608]
    assert menu.count(old)==1
    new=menu.replace(old,block)
    boot=disk[:512]
    assert boot.count(crc(menu))==1
    disk[:4608]=boot.replace(crc(menu),crc(new))+new
    (B/(which+'97.img')).write_bytes(disk)


if __name__=='__main__':
    mode,=sys.argv[1:]
    if mode=='selector':menu()
    elif 'Cut' in mode:interrupted(mode)
    else:image(mode)
