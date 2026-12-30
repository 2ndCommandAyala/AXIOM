"""Build a data-only translator module. CRC is not a signature."""
from pathlib import Path
from struct import pack
from zlib import crc32
import sys
from pack import pack as pack_workers

OFFSET=0x7c00
PAGE=4096
LIMIT=512
DEFAULT=Path(__file__).with_name('translator.lisp')


def module(source):
    if not 1<=len(source)<=LIMIT or any(c<32 or c>126 for c in source):
        raise ValueError('expected 1..512 printable ASCII bytes')
    body=pack('<HH',0,len(source))+source.ljust(PAGE-16,b'\0')
    return b'AXS1RULE'+pack('<I',crc32(body))+body


def assemble(raw,source):
    if b'AXIOM 23 / BIOS\r\n\0' not in raw[:0x2390]:
        raise ValueError('expected a Seed 23 core')
    if any(raw[OFFSET:]):
        raise ValueError('module slot or tail already populated')
    image=bytearray(pack_workers(raw))
    image[OFFSET:OFFSET+PAGE]=module(source)
    return bytes(image)


def read_source(path=DEFAULT):
    return path.read_bytes().removesuffix(b'\n')


if __name__=='__main__':
    raw,source,dest=map(Path,sys.argv[1:])
    if not raw.is_file() or not source.is_file() or source.stat().st_size>LIMIT+1:
        raise ValueError('expected regular input files and a bounded rule')
    if dest.is_symlink() or (dest.exists() and (not dest.is_file() or
                            dest.samefile(raw) or dest.samefile(source))):
        raise ValueError('expected a separate regular image file')
    dest.write_bytes(assemble(raw.read_bytes(),read_source(source)))
