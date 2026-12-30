"""QEMU evidence for fixed, non-executable supervisor component slots."""
from dataclasses import dataclass
from pathlib import Path
from struct import pack_into, unpack, unpack_from
from zlib import crc32
from bind_test import check_bind,run as bindings
from pack import ANCHOR,PAGE,START

@dataclass(frozen=True)
class Damage:
    index: int
    change: str

    def image(self,original):
        data=bytearray(original)
        pos=START+PAGE*self.index
        length=unpack_from('<I',data,pos+8)[0]
        if self.change=='missing':
            data[pos:pos+PAGE]=bytes(PAGE)
        elif self.change=='swap':
            other=START+PAGE*((self.index+1)%3)
            data[pos:pos+PAGE],data[other:other+PAGE]=data[other:other+PAGE],data[pos:pos+PAGE]
        elif self.change=='payload':
            data[pos+16+length//2]^=1
        elif self.change=='anchor':
            data[ANCHOR+4*self.index]^=1
        else:
            # Even a matching checksum cannot make these layouts legal.
            if self.change=='padding':
                data[pos+PAGE-1]=1
            else:
                offset,value={'magic':(0,0),'role':(4,4),'empty':(8,0),
                              'short':(8,length-1),'huge':(8,0xffffffff),
                              'flags':(12,1)}[self.change]
                pack_into('<I',data,pos+offset,value)
            pack_into('<I',data,ANCHOR+4*self.index,crc32(data[pos:pos+PAGE]))
        return data


def run(session,original):
    old=Path('build/bind.img').read_bytes()
    for i,n in enumerate(unpack_from('<3I',original,0x2390)):
        pos=START+PAGE*i
        page=original[pos:pos+PAGE]
        assert unpack_from('<4sIII',page)==(b'AXC1',i+1,n,0)
        assert 0<n<=4080 and not any(page[16+n:])
        assert crc32(page)==unpack_from('<I',original,ANCHOR+4*i)[0]
        worker=page[16:16+n]
        assert old.count(worker)==1 and worker not in original[:0x2400]
        print('worker',i+1,n,'bytes identical to Seed 15')
    session('relocated')
    session('unreadable',inject='BUNDLE_IO',refuse='COMPONENT_IO')
    for kind in ('SHORT','COPY','WRITE','EXEC','USER'):
        session(kind,inject='BUNDLE_'+kind)
    for i in range(3):
        for change in ('missing','swap','payload','anchor','padding','magic',
                       'role','empty','short','huge','flags'):
            session(f'slot-{i+1}-{change}',probe=Damage(i,change))
    bindings(session)


def check_bundle(image,probe,kind,lines,field,mem):
    want=image[START:START+3*PAGE]
    if kind=='BUNDLE_SHORT':
        want=want[:0x1e00]+bytes([0xa5])*512+want[0x2000:]
    assert mem(0xc000,3*PAGE)==want,lines
    assert mem(0x110000,PAGE)==mem(0x112000,PAGE)==mem(0x114000,PAGE)==bytes(PAGE)
    if isinstance(probe,Damage) or kind=='BUNDLE_SHORT':
        assert lines[4:]==['HALT COMPONENT'] and field('RSP')==0x20000,lines
        assert mem(0x100300,256)==bytes(256) and mem(0x100b00,128)==bytes(128)
        return
    assert lines[4]=='COMPONENTS 3 OK',lines
    if kind=='BUNDLE_COPY':
        assert lines[5:]==['HALT TASK'] and field('RSP')==0x20000,lines
        assert mem(0x100300,256)==bytes(256) and mem(0x100b00,128)==bytes(128)
        return
    if kind in ('BUNDLE_WRITE','BUNDLE_EXEC'):
        err,addr=(3,0xc010) if kind=='BUNDLE_WRITE' else (17,0xd010)
        assert len(lines)==6 and lines[-1].startswith(f'FAULT VECTOR=000000000000000E ERROR={err:016X} RIP='),lines
        assert lines[-1].endswith(f' CR2={addr:016X} HALTED')
        assert field('CR2')==addr and 0x1c000<=field('RSP')<0x1d000
        assert mem(0x100300,256)==bytes(256) and mem(0x100b00,128)==bytes(128)
        return
    if kind=='BUNDLE_USER':
        f=unpack('<16Q',mem(0x100380,128))
        assert (f[0],f[1],f[3],f[10])==(14,5,0x33,0xe010),(f,lines)
        assert field('CR2')==0xe010 and mem(0x100900,256)==bytes(256)
        assert lines[-2:]==['DUAL INCOMPLETE','KERNEL READY64']
        return
    check_bind(probe,kind,lines[:4]+lines[5:],field,mem)
