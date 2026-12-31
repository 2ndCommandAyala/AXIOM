"""Use the unchanged read-only build desk. No program evaluation or installation."""
import sys,json
from pathlib import Path
from hashlib import sha256
sys.path.insert(0,str(Path('x64').resolve()))
from compile68_test import IMAGE,boot,preview,accept,append,BASE
assert __debug__
assert sha256(IMAGE).hexdigest()=='e188680126729fbf0fc6f03fbaabebfccbabb8dd04ea744aba5ab11e451cc53e'
source=Path('workflows/window/direct101.lisp').read_bytes()
assert source.count(b'(+ 3 (g 0))')==2
unsafe=source.replace(b'(+ 3 (g 0))',b'(+ 2 (g 0))',1)
# Both selections use the same two-revision, read-only fixture.
body=append(append(BASE,1,source),2,unsafe)
for slot,doc in [(1,source),(2,unsafe)]:
    with boot(body) as g:
        preview(g,doc,slot=slot,prev=slot==1)
        code=accept(g,doc)
        assert g.snap()==body
    print(json.dumps(dict(slot=slot,source=sha256(doc).hexdigest(),bytecode=code.hex(),
        product=sha256(code).hexdigest(),image=sha256(IMAGE).hexdigest(),disk=sha256(body).hexdigest(),
        copies=2,writes=0),sort_keys=True),flush=True)
