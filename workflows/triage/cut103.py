"""Substitute the two checked shell extents in a disposable test image."""
from pathlib import Path
import sys

n=int(sys.argv[1])
if n not in range(1,9):
    raise ValueError(n)
base=Path('build','peer103' if 3<=n<=6 else 'shift103')
cut=Path('build',f'cut103_{n}')
old=base.with_suffix('.bin').read_bytes().ljust(16384,b'\0')
new=cut.with_suffix('.bin').read_bytes().ljust(16384,b'\0')
data=base.with_suffix('.img').read_bytes()
if old!=data[0x4800:0x6800]+data[0x6c00:0x8c00] or old==new or len(new)!=len(old):
    raise ValueError('unexpected boot layout or fixture')
cut.with_suffix('.img').write_bytes(data[:0x4800]+new[:8192]+data[0x6800:0x6c00]+new[8192:]+data[0x8c00:])
