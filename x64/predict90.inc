; Supervisor-private, zeroed with the role. Only valid on a reopened shift.
%define P90       0x1003d0
%define PH90      (P90+0)
%define LEN90     (P90+1)
%define HIST90    (P90+2)
%define HOW90     (P90+3)
%define GUESS90   (P90+4)
%define JOB90     (P90+5)
%define WANT90    (P90+6)
%define VALID90   (P90+7)
%define CACHE90   (P90+8)
%define VIEW90    (P90+12)
%define PATH90    (P90+16)
%define LOG90     0x100c00

; Only one selected program is copied to RX. No shared program state.
select90:
    cmp al,3
    jne .worker
    movzx edx,byte [HOW90]
    cmp edx,1
    jb fail_task
    cmp edx,9
    ja fail_task
    mov esi,[pages90+rdx*8-8]
    mov ecx,[pages90+rdx*8-4]
    ret
.worker:
    mov esi,summary90
    mov ecx,wrong90-summary90
    cmp byte [HOW90],8
    jne .ok
    mov esi,wrong90
    mov ecx,end90-wrong90
.ok:
    ret

; Advice ABI: EDI = history, all other general inputs clear.
last90: mov eax,edi
    and eax,1
    int 32
    ud2
other90: mov eax,edi
    not eax
    and eax,1
    int 32
    ud2
turn90: mov eax,edi
    and eax,1
    mov edx,edi
    shr edx,1
    xor edx,edi
    mov ecx,4
    xor ebx,ebx
.loop:
    shr edx,1
    adc ebx,0
    loop .loop
    cmp ebx,3
    jb .emit
    xor eax,1
.emit:
    int 32
    ud2
learn90:
    lea edx,[rel .fit]
    movzx eax,byte [rdx+rdi]
    int 32
    ud2
.fit: incbin 'build/fit90.dat'
invalid90: mov eax,2
    int 32
    ud2
late90: jmp late90
fault90: ud2

; Summary ABI: EDI=count; fresh private stack holds only the selected
; run, signal and action+1 bytes. The raw disk and journal are not mapped.
%macro VIEW_TASK 1
    mov ecx,edi
    mov esi,USTACK
    xor eax,eax
%%next:
    inc al
    movzx edx,byte [rsi]
    shl edx,24
    and eax,0xffffff
    or eax,edx
    cmp byte [rsi+1],2
    jne %%ordinary
    add eax,0x10000
%%ordinary:
    mov dl,[rsi+2]
    sub dl,4
    cmp dl,3
    ja %%quiet
    add eax,0x100
%%quiet:
    add esi,3
    loop %%next
%if %1
    xor eax,1
%endif
    int 32
    ud2
%endmacro
summary90: VIEW_TASK 0
wrong90: VIEW_TASK 1
end90:
pages90:
    dd last90,other90-last90,other90,turn90-other90
    dd turn90,learn90-turn90,learn90,invalid90-learn90
    dd invalid90,late90-invalid90,late90,fault90-late90
    dd fault90,summary90-fault90,last90,other90-last90
    dd last90,other90-last90

stage90:
    ; Still supervisor-only. Verify the selected task bytes before entry.
    movzx eax,byte [CURRENT]
    call select90
    mov edi,UTEXT
    repe cmpsb
    jne fail_task
    cmp byte [CURRENT],3
    je .done
    mov edi,USTACK
    mov esi,0x1002c0
    movzx ecx,byte [0x1002a2]
    mov al,[JOB90]
    xor edx,edx
.loop:
    cmp [rsi],al
    jne .skip
    mov bx,[rsi+1]
    mov [rdi],bx
    mov bl,[rsi+3]
    mov [rdi+2],bl
    add edi,3
    inc edx
.skip:
    add esi,8
    loop .loop
    test edx,edx
    jz fail_task
    mov [INPUT],edx
.done:
    ret
