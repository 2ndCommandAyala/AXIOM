"""Select a deterministic incident-write interruption image, never the operating one."""
from pathlib import Path
import sys
n,=sys.argv[1:]
assert n in ('1','2','3','4')
s=Path('build/boot107.asm').read_text()
assert s.count("'build/save107.bin'")==1
Path(f'build/cut107_{n}.asm').write_text(s.replace("'build/save107.bin'",f"'build/cut107_{n}.bin'"))
