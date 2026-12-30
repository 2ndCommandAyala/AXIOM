"""Build-time CRCs for three fixed component slots; not signing or secure boot."""
from pathlib import Path
from struct import unpack_from, pack_into
import sys
from zlib import crc32

START=0x4c00
PAGE=4096
ANCHOR=0x23a0


def pack(raw):
    if len(raw)!=1474560 or raw[0x239c:ANCHOR+12]!=b'AX16'+bytes(12):
        raise ValueError('not a fresh component image')
    result=bytearray(raw)
    for i,n in enumerate(unpack_from('<3I',raw,0x2390)):
        pos=START+PAGE*i
        slot=raw[pos:pos+PAGE]
        if not 1<=n<=PAGE-16 or unpack_from('<4sIII',slot)!=(b'AXC1',i+1,n,0):
            raise ValueError('bad slot header')
        if any(slot[16+n:]):
            raise ValueError('nonzero slot padding')
        pack_into('<I',result,ANCHOR+4*i,crc32(slot))
    return bytes(result)


if __name__=='__main__':
    Path(sys.argv[2]).write_bytes(pack(Path(sys.argv[1]).read_bytes()))
