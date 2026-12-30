"""Read-only 16x16 input track. No answers or activation state."""
from hashlib import sha256
import json
from pathlib import Path
from fixture import block
from score import ROOT,samples

seed=json.loads((ROOT/'seeds.json').read_text())['A']
rows=[bytes(v for job in jobs for v in job)+b'\x01' for jobs,_ in samples(seed,'A',256)]
data=Path('build/selection.dat').read_bytes()[:1536]+block(rows)
assert len(data)==4096 and not any(data[-32:])
# Build-time identifier of the complete trusted fixture and rule translation.
Path('build/keep.dat').write_bytes(data[:-32]+sha256(data[:-32]).digest())
