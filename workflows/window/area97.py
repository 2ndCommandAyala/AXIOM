"""Extend only the pinned dispatch/review/recovery cores, not their old builds."""
from pathlib import Path
from hashlib import sha256
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from pair96 import revised
from split96 import source

assert __debug__
def once(s,old,new,n=1):
    assert s.count(old)==n,old
    return s.replace(old,new)


def core():
    # Declare the area address before the first read wrapper. Generate one
    # unit with the paired dispatch check compiled only for dispatch.
    s=source()
    k='__attribute__((section(".text.entry")))'
    extra=revised().split('/* After primary',1)[1].split(k)[0]
    s=once(s,k,'#ifndef REVIEWER83\n/* After primary'+extra+'#endif\n'+k)
    s=once(s,'!write_one(0,lba) || !write_one(2,lba)',
           '!write_one(0,lba) || !paired96() || !write_one(2,lba)')
    s=once(s,'static int read_sector(','static int disk97(')
    s=once(s,'static int medium(unsigned unit)',r"""
#define OFFSET97 (*(volatile byte *)0x116d00)
static int read_sector(unsigned u,unsigned n,int identify,byte *dst)
{
    if(n>MAX || (identify && n)) return 0;
#ifdef SECOND97
    if(n && OFFSET97) n+=20;
#endif
    return disk97(u,n,identify,dst);
}
static int medium(unsigned unit)""")
    line='for(unsigned i=0;i<256;i++) s[256+i]=255-s[i];'
    s=once(s,line,'''#ifdef SECOND97
    if(OFFSET97) copy(s+200,(const byte *)0x116d01,56);
#endif
    '''+line,2)
    h=Path('x64/witness92.h').read_bytes()
    assert sha256(h).hexdigest()=='9bbfe49e9e1a20a4af328ecddbf97329193d351289e01958c779fe38149b7803'
    h=once(h.decode(),'for(unsigned i=195;i<256;i++) if(p[i]) return 0;',r'''for(unsigned i=195;i<200;i++) if(p[i]) return 0;
#ifdef SECOND97
    if(OFFSET97) {
        if(!equal(p+200,(const byte *)0x116d01,56)) return 0;
    } else
#endif
    for(unsigned i=200;i<256;i++) if(p[i]) return 0;''')
    s=once(s,'#include "witness92.h"',h+'\n#include "area97.h"')
    t='static int transfer92(unsigned u,unsigned lba,unsigned port)\n{'
    s=once(s,t,'#ifdef SECOND97\nstatic int retained97(void);\n#endif\n'+t+'''
    if(!lba || lba>MAX) return 0;
#ifdef SECOND97
    if(!retained97()) return 0;
    /* The separate seal read selected a different drive on its bus.
     * Select the exact destination again before issuing the command. */
    out(port+6,(u&1)?0xf0:0xe0);
#endif''')
    s=once(s,'out(port+3,lba);', '''out(port+3,lba
#ifdef SECOND97
        +20
#endif
    );''')
    a=s.index('    if(!op) {')
    b=s.index('#ifdef REPAIR84',a)
    s=s[:a]+'''    if(!op) {
        clear((byte *)A97,sizeof(Area));
#ifdef SECOND97
        int ok=first97();
        clear(LIVE,WIDTH);
        RAM[0x214]=RAM[0x215]=RAM[0x21c]=RAM[0x23f]=RAM[0x390]=0;
        if(!ok) return 0;
        A97->second=1;
#endif
        unsigned status=open92(recover());
#ifdef CUT97
        (void)cut; B->cut=CUT97;
#else
        B->cut=cut;
#endif
#ifdef SECOND97
        return status && retained97() ? status : 0;
#else
        return status && (status==KNOWN83 || unused97()) ? status : 0;
#endif
    }
#ifdef SECOND97
    if(!retained97()) return 0;
#else
    if(!unused97()) return 0;
#endif
'''+s[b:]
    return s

if __name__=='__main__':
    Path('build/area97.c').write_text(core())
