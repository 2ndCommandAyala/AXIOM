"""Pin the previous operating path and reuse the recovery display, not its entry."""
from hashlib import sha256
from pathlib import Path

def pinned(path,expected):
    raw=Path(path).read_bytes()
    if sha256(raw).hexdigest()!=expected:
        raise ValueError(path)
    return raw.decode()

def edit(src,*pairs):
    for old,new in pairs:
        if src.count(old)!=1:
            raise ValueError(old)
        src=src.replace(old,new)
    return src

def weave(name,pin,*pairs):
    src=pinned('build/'+name,pin)
    Path('build',name.replace('103','105')).write_text(edit(src,*pairs))

display=pinned('x64/original104.h','a6922faa22c3a2c1fa1706ead338056e60a1b9bcec54fee12f56115f8f10031a')
display=display[display.index('static void inspect104'):display.index('__attribute__')]
display=edit(display,
    ('No compiler. No selected rule. No automatic retry.','No task or rule selected. No automatic retry.'),
    ('F8 reviews original policy. Space reloads. F10 stops.','F8 original. F3 compiler. Space refresh. F10 stop.'),
    ('review?"START ORIGINAL','review==2?"START COMPILER   /   No policy selected.":review?"START ORIGINAL'),
    ('review?"Y selects original','review==2?"Y starts compiler only. Esc withdraws. F10 stops.":review?"Y selects original'))
weave('note103.c','c42a64a2945c4ee013e799ee7ff6bda21fd8a0010cf8d45a947968f6e710333f',
      ('"edit103.h"','"edit105.h"'))
weave('edit103.h','7dcbe9461cf4ed3439d9869847cdc5096555bbca5ff425bb4e653fc9ced939a6',
      ('"compile103.h"','"compile105.h"'))
# Only an explicit rollback from an already selected policy may switch
# to original in place. A refused test or broken binding ends this boot.
weave('policy103.h','496152a1017b4a8bd84c7475d1d192dff0cdffdb4b4d8869c1a03b407ca42067',
      ('msg="Binding lost. No event. Retype on original.";\n            goto rollback;',
       'return stop68("Binding lost. No event.");'),
      ('return operate70(0,"Rule refused. No events processed.");',
       'return stop68("Rule refused. No events processed.");'),
      ('F4   Use original','F4   Decline and stop'),
      ('return operate70(0,"Selection declined.");','return stop68("Selection declined.");'))
entry='__attribute__((section(".text.entry")))'
weave('compile103.h','d9e6e73133264484804997487f4d62c8d77312675d49f05499626e89e59c2947',
      ('"policy103.h"','"policy105.h"'),('SEED 103','SEED 105'),
      (entry,display+'#include "entry105.h"\n'+entry),
      ('if (!event) zero(LABEL76,12);','if (event==105) return first105();'),
      ('F8   Use original incident policy without loading a rule','Original requires a fresh boot.'),
      ('if (k==0x42) return operate70(0,"Original selected.");',
       'if (k==0x42) return stop68("Reboot for original.");'),
      ('return stop68("Storage refused.");','return stop68("Rule storage refused.");'))
weave('boot103.asm','13d5d4ffddd4b3b5f8f39cca2973d9075ffad3dcf2e324cf6e27c3ebd33ddff4',
      ('build/shift103.bin','build/entry105.bin'),
      ('    ; Freshly initialized as supervisor-only data. See launch_user.\n    page 0x110000,3\n    page 0x112000,3',
       '    ; Defer task pages until a confirmed compiler launch.'),
      ('    jmp start_pair','''    ; Before the first dispatch: no user task, timer or compiler state.
    cli
    cld
    xor eax,eax
    mov edi,0x115000
    mov ecx,6*4096/8
    rep stosq
    mov edi,105
    xor esi,esi
    mov eax,0x10000
    call rax
    cmp eax,105
    jne park
    page 0x110000,3
    page 0x112000,3
    call flush
    jmp start_pair'''))
