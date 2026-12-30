"""Add stop boundaries to the pinned, five-device transfer path."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from base92 import source

assert __debug__
b=Path('build')
if sys.argv[1:] == ['journal']:
    c=source()
    issue='out(port+7,0x30);'
    done='RAM[0x23d]++;'
    assert c.count(issue)==c.count(done)==1
    c=c.replace(issue,'''/* Do not abandon data, flush or verify after issue. */
    ((void (*)(void))0x13800)();
    *(volatile byte *)0x10035c=1;
    out(port+7,0x30);''')
    c=c.replace(done,'''RAM[0x23d]++;
    *(volatile byte *)0x10035c=0;
    ((void (*)(void))0x13800)();''')
    (b/'journal93.c').write_text(c)
else:
    p=Path(sys.argv[1])
    assert p in [b/(s+'93.bin') for s in ('work','review','repair')]
    code=Path(str(p)+'.core').read_bytes()
    stop=Path(str(p)+'.brake').read_bytes()
    assert 0<len(code)<=6144 and len(stop)==2048
    assert stop[:7]==bytes.fromhex("eb05cccccceb1c") and stop[35:37]==bytes.fromhex("fafc")
    p.write_bytes(code.ljust(6144,b'\0')+stop)
