"""Pack two signed thresholds. Reject a different topology or fit."""
from pathlib import Path
from hashlib import sha256
import sys,json
assert __debug__
raw=Path(sys.argv[1]).read_bytes()
assert sha256(raw).hexdigest()=='9c90d0299f6897b734faf0381971032d3aff6ee68e6753d470820ba9a942c159'
t=json.loads(raw)
x,y=t[1],t[3][1]
assert t==[0,x,0,[1,y,1,0]] and all(-128<=v<128 for v in (x,y))
Path(sys.argv[2]).write_bytes(bytes([x%256,y%256]))
