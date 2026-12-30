; C supervisor loaded into two executable supervisor pages. Its entry
; returns 1 only for a newly confirmed, validated projection.
%define DATA63 0x114000
%define PTE63  (PT+((DATA63>>12)*8))
%include "x64/clock.inc"
start63:
    call revoke_user
    xor edi,edi
    xor esi,esi
    jmp console63

finish63:
    mov edi,2
    xor esi,esi
    cmp qword [EVENT],RETURN_VECTOR
    jne console63
    cmp byte [VALID47],1
    jne console63
    cmp qword [EVENT+40],UTOP
    jne console63
    dec edi
    mov rsi,[EVENT+56]
console63:
    cld
    mov esp,STACK_TOP
    mov qword [EVENT+56],0
    mov qword [EVENT+112],0
    mov qword [EVENT+120],0
    mov eax,0x10000
    call rax
    test eax,eax
    jz park
    mov esp,STACK_TOP
    mov dword [INPUT],0
    mov byte [CURRENT],0
    mov byte [PROOF],0
    page UTEXT,3
    page USTACK,3
    page DATA63,5               ; read-only, non-executable projection
    call flush
    jmp launch_user

; Even on an unexpected supervisor failure, do not leave a previous
; text screen or task buffer visible. No retry in the failed session.
desk_halt:
    cli
    cld
    and dword [PML4],~4
    page DATA63,3
    page UTEXT,3
    page USTACK,3
    mov rax,cr3
    mov cr3,rax
    mov edi,UTEXT
    xor eax,eax
    mov ecx,512
    rep stosq
    mov edi,USTACK
    mov ecx,512
    rep stosq
    mov edi,DATA63
    mov ecx,1024
    rep stosq
    mov edi,0xb8000
    mov ecx,2000
    mov ax,0x0720
    rep stosw
    mov word [0xb8000],0x4f21
    jmp park
