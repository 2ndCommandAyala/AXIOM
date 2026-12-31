"""Build-time integration of the pinned entry, menu and protected evaluator.
Earlier guests, task limits, verifier, prefix gate and journal logic stay intact.
"""
from pathlib import Path
from hashlib import sha256
B=Path('build')
assert __debug__
def original(name,digest):
    buf=Path(name).read_bytes()
    assert sha256(buf).hexdigest()==digest,name
    return buf.decode()
def one(s,a,b,n=1):
    assert s.count(a)==n,a
    return s.replace(a,b)

def build():
    h=original('x64/compile68.h','267c9cb2025af16972b45419c54e8c0034d7b33717649ae3f6b32464139e8e11')
    v=h[h.index('static int space68'):h.index('static int intact68')]
    (B/'check101.c').write_text('''typedef unsigned char byte;
static unsigned word(const byte *b){return b[0]+256u*b[1];}
static int blank(const byte *b,unsigned n){while(n--) if(*b++)return 0;return 1;}
'''+v+'''
__attribute__((section(".text.entry")))
int batch_entry(const byte *src,unsigned len,const byte *record){
    return agrees68(src,len,record);
}
''')
    # A1 identifies the only permitted new source for codes 2/6: Lisp L/l.
    # There is no G path on this medium. No in-place conversions.
    journal=original('build/compact100.c','4603bd425d839e9805bebd11911904b491827e92b5604d60c7c1165157a94d23')
    journal=one(one(journal,'AXA0','AXA1',5),'A100','A101')
    (B/'native101.c').write_text(journal)
    s=original('build/selector97.asm','586177d209a7f3f5597af47efeb6ca527524c8fdeccae895e3d0ec525586ec96')
    s=one(s,'imul bx,bx,12','imul bx,bx,16')
    k='    call span\n    mov ax,0xb800'
    s=one(s,k,'''    call span
    mov ch,[cylinder]
    inc ch
    mov cl,1
    mov dx,0x0100
    mov ax,0x1400
    mov es,ax
    xor bx,bx
'''+k)
    s=one(one(s,' SEED 97','SEED 101'),'slots97.dat','slots101.dat')
    (B/'selector101.asm').write_text(s)
    b=original('x64/boot.asm','121ed9472304f07b740d92caeaeb2ef9381c8c244ce946b637944bb2af4a58bd')
    b=one(b,'    page 0x116000,3\n%endif\n%endif\n%ifdef CONSTRAIN77','''    page 0x116000,3
    mov dword [PT+20*8],0x14001
    mov dword [PT+21*8],0x15001
    page 0x18000,3
    page 0x19000,3
%endif
%endif
%ifdef CONSTRAIN77''')
    b=one(one(b,'x64/task.inc','build/task101.inc'),'x64/return86.inc','build/return101.inc')
    b=one(b,'times 1474560-0x2400-($-$$) db 0','''times 0x4800-($-$$) db 0
section .native start=0xe800 vstart=0x14000
%include "x64/native101.inc"
times 8192-($-$$) db 0
times 1474560-0x6c00-($-$$) db 0''')
    (B/'work101.asm').write_text(b)
    t=original('x64/task.inc','9cf9cc3fa43657caf082d27823487836634cfb52ff694feacd8c721a420a7115')
    t=one(t,'x64/constrain77.inc','build/constrain101.inc')
    t=one(t,'revoke_user:\n','revoke_user:\n    call close101\n')
    t=one(t,'    call stage90','    call stage101')
    (B/'task101.inc').write_text(t)
    k=original('x64/return86.inc','3b24326b5b64703131dcdf93288fe6e44ef9e7df7a7a9d6db31d3d18d5d9691b')
    k=one(k,'G direct','L Lisp  ')
    k=one(k,'    call revoke_user','    call revoke_user\n    call clear101')
    (B/'return101.inc').write_text(k)
    k=original('x64/brake93.asm','10fbf02ab53cdc49adc52534afee740094a0476b2cdc6a7286b511dac2c93228')
    k=one(k,'    mov [0x100100],r9d','''    mov edi,0x18000
    mov ecx,1024
    rep stosq
    mov [0x100100],r9d''')
    k=one(k,'.menu:\n',""".menu:
    cmp byte [0x100211],9
    jb .worker
    mov byte [0x19018],1
    jmp .skip
.worker:
""")
    (B/'brake101.asm').write_text(k)
    c=original('x64/constrain77.inc','f1c8f5021e4eaa605280bfeac93c3ecfd5d56277c95e2f93dd2c006a537500df')
    c=one(c,'start77:\n','start77:\n    call clear101\n')
    c=one(c,'select77:\n','select77:\n    cmp byte [CURRENT],8\n    je select101\n')
    c=one(c,'capture77:\n','capture77:\n    cmp byte [CURRENT],8\n    je capture101\n')
    c=one(c,'finish77:\n','finish77:\n    cmp byte [CURRENT],8\n    je finish101\n')
    c=one(c,'launch77:\n%ifdef BRAKE93\n    call 0x13800','launch77:\n%ifdef BRAKE93\n    call 0x13800\n    cmp byte [0x19018],0\n    jne leave101')
    c=one(c,'notice77:\n','notice77:\n    call clear101\n')
    c=one(c,'    cmp eax,8\n    je .rule','')
    c=c[:c.index('.rule:\n    mov esi,rule89')]+c[c.index("learned89: incbin"):]
    c=one(c,"rule89:    incbin 'build/rule89.bin'",'rule89:')
    c=c[:c.index('    mov edi,8\n    cmp al,34')]+'''    jmp choose101
.learn101:
'''+c[c.index('    mov edi,16\n    cmp al,17'):]
    c=one(c,'    cmp al,0x3e\n    je rollback77','''    cmp byte [MODE77],9
    jae key101
    cmp al,0x3e
    je rollback77''')
    c=one(c,'    cmp byte [MODE77],7\n    jae confirm82','''    cmp byte [MODE77],9
    jae key101
    cmp byte [MODE77],7
    jae confirm82''')
    c=one(c,'    cmp byte [MODE77],9\n    jae key101\n    cmp al,0x3e','    cmp al,0x3e')
    c=one(c,'    mov edi,PENDING77\n    mov esi,1024\n    call checker77\n    test eax,eax','''    cmp byte [CHECKED89],8
    jne .ordinary101
    call confirm101
.ordinary101:
    mov edi,PENDING77
    mov esi,1024
    call checker77
    test eax,eax''')
    c=one(c,'    call legends94','    call legends94\n    call legend101')
    for a,b in [('Proposal: direct G','Proposal: Lisp L'),('Policy: direct','Policy: Lisp'),
                ('Direct policy active.','Lisp policy active.'),
                ('Test W: C M S T    G: F1 F2 F3 F5  /  unsafe malformed short timeout',
                 'L source   H unsafe   F1 bad value   F2 depth  F3 syntax   F5 expiry')]:
        c=one(c,a,b)
    (B/'constrain101.inc').write_text(c)
    source=Path('workflows/window/direct101.lisp').read_bytes()
    assert len(source)==194 and source.count(b'(+ 3 (g 0))')==2
    (B/'unsafe101.lisp').write_bytes(source.replace(b'(+ 3 (g 0))',b'(+ 2 (g 0))',1))

if __name__=='__main__':build()
