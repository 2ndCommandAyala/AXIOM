"""Add a keyboard boundary to the ordinary sender, not the historical targets."""
from pathlib import Path
from hashlib import sha256

def derive(name,pin,*changes):
    src=Path(name).read_bytes()
    if sha256(src).hexdigest()!=pin:
        raise ValueError(name)
    s=src.decode()
    for old,new in changes:
        if s.count(old)!=1:
            raise ValueError(old)
        s=s.replace(old,new)
    dest=Path(name).name.replace('105','106').replace('task.inc','task106.inc')
    Path('build',dest).write_text(s)

# Four words: dispatches, first queued byte and status, dispatches
# at detection, cause (0 no key stop, 1 F10, 2 unexpected input).
derive('build/boot105.asm','c466f522fa3446e5ef3fea3f87d2f56692324f112d36e832d5473b1113bdae95',
       ('x64/task.inc','build/task106.inc'),
       ('    mov edi,105','    mov qword [0x1002b0],0\n    mov qword [0x1002b8],0\n    mov edi,105'),
       ('build/entry105.bin','build/stop106.bin'))
derive('x64/task.inc','9cf9cc3fa43657caf082d27823487836634cfb52ff694feacd8c721a420a7115',
       ('launch_user:\n','launch_user:\n%include "x64/stop106.inc"\n'),
       ('    iretq\n','    inc dword [0x1002b0]\n    iretq\n'))
derive('build/note105.c','4e3edc6e5192b45581f3bfb2b62b611ee372edbb3eaf9f33b5342dd5e442cd65',
       ('"edit105.h"','"edit106.h"'),
       ('#define STOP 0x44u','#define STOP 0x44u\n#define CAUSE106 (*(volatile unsigned *)0x1002bc)'),
       ('static unsigned key(unsigned state)', """static int pending106(void)
{
    unsigned status=in(0x64);
    if (!(status&1)) return 0;
    unsigned code=in(0x60);
    volatile unsigned *r=(volatile unsigned *)0x1002b0;
    r[1]=code+(status<<8);
    r[2]=r[0];
    CAUSE106=(!(status&0xe0) && code==STOP)?1:2;
    return 1;
}
static unsigned key(unsigned state)"""),
       ('if (b==STOP) { BUTTON[0]=0;', 'if (b==STOP) { CAUSE106=1; BUTTON[0]=0;'))
derive('build/edit105.h','8fbf3d3998bfa2ee5c035ce8888192d88933931b61ee60b1630e7015efd9d3cb',
       ('"compile105.h"','"compile106.h"'))
derive('build/compile105.h','b46b88e6a3d7aa327f7e3e4320bb04879a979c82507b8bb7b9ca40a7f97e402d',
       ('"policy105.h"','"policy106.h"'),('SEED 105','SEED 106'),
       ('    heading68("STOPPED', '''    zero(BUILD(0),4096);
    if (CAUSE106) s=CAUSE106==1?"F10 stop.":"Busy keyboard.";
    heading68("STOPPED'''),
       ('    SUBMISSIONS=0;', '    if (pending106()) return stop68("Busy keyboard.");\n    SUBMISSIONS=0;'),
       ('    if (in(0x64)&1) return stop68("Input already pending.");','    if (pending106()) return stop68("Busy keyboard.");'),
       ('CONFIRM   /   Y builds this version in memory. Other keys cancel.', 'CONFIRM   /   Y builds. Other keys cancel.'),
       ('Dim $ = line break. Arrow = tab. Esc cancels. F10 stops.', '$ newline. Arrow tab. Esc cancel. F10 stop.'),
       ('Partial saves are never selected. The journal may be out of date.',
        'Complete versions only. Check freshness.'))
derive('build/policy105.h','759c9eb2c7ea2af92bf2dec45ea537aae6f3ea2ae756153d6c02c17536dfe349',
       ('return stop68("Rule refused. No events processed.");',
        'return stop68(*((volatile byte *)0x100e51)==4?"Rule timeout.":"Rule refused.");'),
       ('(in(0x64)&1) || key(4)', 'pending106() || key(4)'),
       ('(in(0x64)&1) || key(5)', 'pending106() || key(5)'),
       ('(in(0x64)&1) || key(10)', 'pending106() || key(10)'),
       ('    unsigned k=key(9);','    if (pending106()) return stop68("Busy keyboard.");\n    unsigned k=key(9);'),
       ('    if (!complete70()) return stop68("Selection refused.");',
        '    if (pending106() || !complete70()) return stop68("Selection refused.");'))
