"""Separate, versioned journals derived from the signed Seed 97 code."""
from pathlib import Path
from hashlib import sha256
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from area97 import once
assert __debug__

def pinned(name,h):
    raw=Path(name).read_bytes()
    assert sha256(raw).hexdigest()==h
    return raw.decode()

def build():
    s=pinned('build/area97.c','a69def9805a46d7af03dc615c0b7260b6f0b5f993ae94be2fa8a20f99c76177b')
    h=pinned('x64/area97.h','a49e6fcb25e50878cd7b10ab2de0ecd6e8baa6a903bdbbdca9c55f75529521f8')
    h=once(h,'copy(d,(const byte *)"AX97NEXT",8);',
           'copy(d,(const byte *)"A991",4); copy(d+4,(const byte *)&B->history,4);')
    s=once(s,'#include "area97.h"',h)
    for old,new,n in [('AX83LOG1','AX99LOG1',1),('AX83ASK1','AX99ASK1',1),
                      ('AX83ACK1','AX99ACK1',1),('AX92USE1','AX99USE1',2)]:
        s=once(s,old,new,n)
    s=once(s,'unsigned used,manual,cut;','unsigned used,manual,cut,history,continued;')
    s=once(s,'static void encode(void)', '#include "origin99.h"\nstatic void encode(void)')
    # Offsets 50..53 are otherwise zero state padding. Never load this
    # annotation into the live worker state. Review has its own padding.
    s=once(s,'copy(s+24,X,WIDTH);','copy(s+24,X,WIDTH); copy(s+50,(const byte *)&B->history,4);')
    s=once(s,'copy(s+185,B->order,10);','copy(s+185,B->order,10); copy(s+195,(const byte *)&B->history,4);')
    s=once(s,'for(unsigned i=195;i<200;i++) if(p[i]) return 0;',
           'if(!equal(p+195,(const byte *)&B->history,4) || p[199]) return 0;')
    s=once(s,'!intend(raw[9]):!complete()', '(!intend(raw[9]) || !append99(raw[50]&7)):!complete()')
    s=once(s,'if(op==3 && B->manual) return 0;', '''if(op==3 && B->manual) return 0;
        if(RAM[0x211]==7) B->continued=0;''')
    s=once(s,'!intend(B->manual)) return 0;', '!intend(B->manual) || !capture99()) return 0;')
    return s

if __name__=='__main__':
    Path('build/origin99.c').write_text(build())
