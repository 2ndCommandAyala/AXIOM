"""Export the three signed-byte thresholds of the frozen tree, never code."""
import sys,json
from pathlib import Path
from hashlib import sha256
assert __debug__
b=Path(sys.argv[1]).read_bytes()
assert sha256(b).hexdigest()=='a6152dde39cc6f5575e310833b458ee78019b30a4b1e0e36e509079355162599'
t=json.loads(b)
x,y,z=t[1],t[3][1],t[3][2][1]
assert t==[0,x,0,[1,y,[2,z,0,1],0]] and all(-128<=v<128 for v in [x,y,z])
Path(sys.argv[2]).write_bytes(bytes(v%256 for v in [x,y,z]))
