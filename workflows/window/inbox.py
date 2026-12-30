"""Keep the qualified source, translation and permutation table; no jobs."""
from hashlib import sha256
from pathlib import Path

base=Path('build/selection.dat').read_bytes()[:1536]
assert len(base)==1536
data=base.ljust(4096-32,b'\0')
Path('build/inbox.dat').write_bytes(data+sha256(data).digest())
