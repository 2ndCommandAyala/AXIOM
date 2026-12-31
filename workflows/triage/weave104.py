"""Separate supervisor entry on the operator-selected original-only medium."""
from hashlib import sha256
from pathlib import Path

def derive(name,*changes,tail=''):
    data=Path("build",name).read_bytes()
    if sha256(data).hexdigest()!=PINS[name]:
        raise ValueError(name)
    source=data.decode()
    for old,new in changes:
        if source.count(old)!=1:
            raise ValueError(old)
        source=source.replace(old,new)
    Path("build",name.replace("103","104")).write_text(source+tail)

PINS={
    "note103.c":"c42a64a2945c4ee013e799ee7ff6bda21fd8a0010cf8d45a947968f6e710333f",
    "edit103.h":"7dcbe9461cf4ed3439d9869847cdc5096555bbca5ff425bb4e653fc9ced939a6",
    "compile103.h":"d9e6e73133264484804997487f4d62c8d77312675d49f05499626e89e59c2947",
    "boot103.asm":"13d5d4ffddd4b3b5f8f39cca2973d9075ffad3dcf2e324cf6e27c3ebd33ddff4",
}

# Leave the incident reader and mailbox logic identical. The build desk
# is not an entry point and must be absent from the resulting binary.
derive("note103.c",('"edit103.h"','"edit104.h"'))
derive("edit103.h",('"compile103.h"','"compile104.h"'))
derive("compile103.h",('__attribute__((section(".text.entry")))\nint boot61(',
                      'static inline int excluded68('),('SEED 103','RECOVERY'),
       tail='\n#include "original104.h"\n')
derive("boot103.asm",('build/shift103.bin','build/original104.bin'))
