"""Two independently checked modules; neither is part of the RX manager."""
from pathlib import Path
from struct import pack_into
from zlib import crc32
from pack import pack
from source_module import module,read_source,OFFSET,PAGE
import sys

MANAGER=0x2400
PRIOR=0x3400
ANCHOR=0x23ac


def assemble(raw,candidate,prior):
    if b'AXIOM 24 / BIOS\r\n\0' not in raw[:0x2390]:
        raise ValueError('expected a Seed 24 core')
    if any(raw[PRIOR:0x4c00]) or any(raw[OFFSET:]) or any(raw[ANCHOR:ANCHOR+4]):
        raise ValueError('occupied source or checksum slot')
    data=bytearray(pack(raw))
    pack_into('<I',data,ANCHOR,crc32(data[MANAGER:PRIOR]))
    data[OFFSET:OFFSET+PAGE]=module(candidate)
    data[PRIOR:PRIOR+PAGE]=module(prior)
    return bytes(data)


def default(raw):
    return assemble(raw,read_source(Path(__file__).with_name('candidate.lisp')),read_source())


if __name__=='__main__':
    src,dest=map(Path,sys.argv[1:])
    if not src.is_file() or dest.is_symlink() or (dest.exists() and
            (not dest.is_file() or dest.samefile(src))):
        raise ValueError('expected separate regular image files')
    dest.write_bytes(default(src.read_bytes()))
