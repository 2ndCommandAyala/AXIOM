"""Specialize the pinned Seed 101 guest. The approval and gate code stay intact."""
from pathlib import Path
from hashlib import sha256
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from weave101 import one,original,B
assert __debug__

def native():
    n=original('x64/native101.inc','112607f0a555a2fc202a1364d486f283dd55ce8f416441d0e26a19ad2a119334')
    n=one(n,'close101:',"""    jmp halt102                ; 0x14000, called by the dispatch stop handler
%include "x64/group102.inc"
close101:""")
    n=one(n,'    mov edi,K101\n    xor eax,eax\n    mov ecx,512','    mov edi,K101\n    xor eax,eax\n    mov ecx,480')
    n=one(n,'    mov [KIND101],edx','''    call reset102
    mov [KIND101],edx
    call diagnostic102
    mov byte [R102],10''')
    n=one(n,'    mov ecx,[sources101+rax*8+4]','''    mov ecx,[sources101+rax*8+4]
    sub eax,2
    cmp eax,1
    ja .plain
    mov esi,SAMPLE102
.plain:''')
    n=one(n,'legend101:\n','legend101:\n    call show102\n')
    n=one(n,'    mov esi,left101','    mov byte [R102],4\n    mov esi,left101')
    n=one(n,'    cmp al,64','    jmp slot102\n.compile:\n    cmp al,64')
    n=one(n,'.cancel:\n','.cancel:\n    mov byte [R102],3\n')
    n=one(n,'    mov [BAD77],eax','    mov [BAD77],eax\n    mov byte [R102],11')
    n=one(n,'    mov byte [CHECKED89],8','    mov byte [R102],12\n    mov byte [CHECKED89],8')
    n=n[:n.index('.row:\n')]+'.row:\n    jmp group102\n'+n[n.index('code101:'):]
    n=one(n,'    mov qword [EVENT+120],0','    mov qword [EVENT+120],0\n    call sample102')
    n=one(n,'    cmp qword [EVENT],40','    mov byte [R102],7\n    cmp qword [EVENT],40')
    n=one(n,'    cmp byte [LATE77],0','    mov byte [R102],8\n    cmp byte [LATE77],0')
    n=one(n,'    movzx eax,word [TICK80]','    mov byte [R102],9\n    movzx eax,word [TICK80]')
    n=one(n,'.cost:\n','.cost:\n    call admit102\n')
    n=one(n,'    mov byte [MODE77],10','    mov byte [R102],1\n    mov byte [MODE77],10')
    n=n[:n.index('.value:\n')]+'''.value:
    jmp accept102
reject101:
    mov byte [R102],6
    mov esi,invalid101
    jmp notice77

'''+n[n.index("check101: incbin"):]
    n=n.replace('1029','TOTAL102').replace('user101','user102').replace('User101','User102').replace('userReturn101','userReturn102')
    n=one(n,"two101: db '2',10","two101: db '(? (= x 0) 2 1)',10")
    n=one(n,"loop101: db '(r x)',10","loop101: db '(? (= x 0) (r x) 1)',10")
    n=one(n,'Test: force timer expiry on row 18.','Expiry test: 1 early, 2 middle, 3 last. Group includes a forced stall.')
    n=one(n,'Evaluating isolated rows.','Evaluating groups of eight.')
    n=one(n,'    cmp dword [KIND101],5\n    jne .done','''    mov eax,[KIND101]
    cmp eax,5
    je .timer
    sub eax,2
    cmp eax,1
    ja .done
    mov esi,chooseSlot102
    jmp .hint
.timer:''')
    n=one(n,'    mov esi,expiry101','    mov esi,expiry101\n.hint:')
    n+="chooseSlot102 db '1-8 choose which result to invalidate in group one.',0\n"
    (B/'group102.inc').write_text(n)

def build():
    native()
    def prev(name):return (B/name).read_text()
    def emit(name,t):(B/name).write_text(t)
    emit('work102.asm',prev('work101.asm').replace('x64/native101.inc','build/group102.inc').replace('task101.inc','task102.inc').replace('return101.inc','return102.inc'))
    emit('task102.inc',one(prev('task101.inc'),'constrain101.inc','constrain102.inc'))
    emit('return102.inc',one(prev('return101.inc'),'    call clear101','    call clear101\n    call reset102'))
    s=prev('constrain101.inc')
    s=one(s,'start77:\n','start77:\n    call reset102\n')
    s=one(s,'    mov esi,active89','    mov byte [0x19f00],13\n    mov esi,active89')
    s=one(s,'rollback77:\n','''rollback77:
    cmp byte [0x19f00],0
    je .noLisp
    mov byte [0x19f00],14
.noLisp:
''')
    s=one(s,'    mov esi,cancel77\n    cmp al,21','''    cmp byte [0x19f00],12
    jne .skip102
    mov byte [0x19f00],3
.skip102:
    mov esi,cancel77
    cmp al,21''')
    s=one(s,'notice77:\n','''notice77:
    cmp byte [0x19f00],12
    jne .save102
    mov byte [0x19f00],3
.save102:
''')
    s=one(s,'    je begin78','    je intake102')
    s=one(s,'    mov edi,16\n    cmp al,17','    call reset102\n    mov edi,16\n    cmp al,17')
    s=one(s,'launch77:\n','intake102:\n    call reset102\n    jmp begin78\nlaunch77:\n')
    emit('constrain102.inc',s)
    s=one(prev('brake101.asm'),'    mov edi,0x18000\n    mov ecx,1024\n    rep stosq\n','')
    s=one(s,'    mov esi,status93','    call 0x14000\n    mov esi,status93')
    emit('brake102.asm',s)
    s=prev('selector101.asm').replace(' SEED 101',' SEED 102').replace('slots101.dat','slots102.dat')
    emit('selector102.asm',s)
    emit('group102.c',one(one(prev('native101.c'),'AXA1','AXA2',5),'A101','A102'))

if __name__=='__main__':build()
