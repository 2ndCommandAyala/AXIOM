"""Distinct, incompatible source records for compact G. No in-place conversion."""
from pathlib import Path
from hashlib import sha256
assert __debug__

def version():
    raw=Path('build/origin99.c').read_bytes()
    assert sha256(raw).hexdigest()=='18a9fba1f3bcbd6aa9fa31aec6a484bc4d1f570ddbeb645da7a7e3aee6167ea6'
    assert sha256(Path('x64/origin99.h').read_bytes()).hexdigest()=='05a9fe92c5a904e22c33a621322824868697400ab6208b735ae280d08a2d3dec'
    for name,n in [(b'LOG1',1),(b'ASK1',1),(b'ACK1',1),(b'USE1',2)]:
        assert raw.count(b'AX99'+name)==n
        raw=raw.replace(b'AX99'+name,b'AXA0'+name)
    assert raw.count(b'A991')==1
    return raw.replace(b'A991',b'A100')

if __name__=='__main__':
    Path('build/compact100.c').write_bytes(version())
