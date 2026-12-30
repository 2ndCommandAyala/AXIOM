; 2 compiler -> 0 bytecode VM -> 1 direct interpreter. Reuse the two
; comparison streams only for execution. No send, activation or disk.
%define CHECKED 0x100b80
%define VIOLATION (CHECKED+8)
%define BC_COUNT (CHECKED+16)
%define PEAK (CHECKED+24)
%define VM_RAN (CHECKED+32)
%define VM_FLAGS (CHECKED+40)
%define ACCEPTED 0x100c00
split_init:
    mov byte [CURRENT],2
    xor eax,eax
    mov edi,COMP_FRAME
    mov ecx,160
    rep stosq
    mov edi,HISTORY
    mov ecx,32
    rep stosq
    ret

; Capture while the compiler is stopped, before erasing its pages.
; Do not read any variable amount based on an unchecked exit value.
capture_stream:
    cmp byte [CURRENT],2
    jne .not_compiler
    cmp qword [EVENT+56],127
    ja .done
    test r15,r15
    jnz .done
    mov ecx,[EVENT+56]
    mov esi,STREAM
    mov edi,ACCEPTED
    rep movsd
    ret
.not_compiler:
    cmp byte [CURRENT],0
    jne .done
    mov rax,[BCPTE]
    mov [VM_FLAGS],rax
.done:
    ret

; Called only after a normal return, intact stack and compiler teardown.
; Dword 0..65535 is a literal; 65536 is x. Only three exact operators.
verify_stream:
    cmp qword [VIOLATION],0
    jne .bad
    mov rcx,[EVENT+56]
    cmp qword [EVENT+112],0
    jne .source_failure
    test rcx,rcx
    jz .bad
    cmp rcx,127
    ja .bad
    mov [BC_COUNT],rcx
    xor edx,edx
    mov esi,ACCEPTED
.next:
    lodsd
    cmp eax,65536
    jbe .push
    cmp eax,0x2002b
    je .binary
    cmp eax,0x2002d
    je .binary
    cmp eax,0x2002a
    jne .bad
.binary:
    cmp edx,2
    jb .bad
    dec edx
    jmp .advance
.push:
    inc edx
    cmp edx,13
    ja .bad
    cmp rdx,[PEAK]
    jbe .advance
    mov [PEAK],rdx
.advance:
    loop .next
    cmp edx,1
    jne .bad
    mov qword [CHECKED],1
    clc
    ret
.source_failure:
    cmp rcx,[EVENT+112]
    jne .bad
    dec rcx
    cmp rcx,3
    ja .bad
    mov qword [CHECKED],2
    clc
    ret
.bad:
    stc
    ret

next_stage:
    cmp byte [CURRENT],2
    jne .direct
    cmp qword [CHECKED],1
    jne .direct
    mov byte [CURRENT],0
    mov eax,[BC_COUNT]
    mov [INPUT],eax
    ret
.direct:
    mov byte [CURRENT],1
    mov dword [INPUT],WORK
    ret

install_stream:
    cmp qword [CHECKED],1
    jne .bad
    mov rcx,[BC_COUNT]
    dec rcx
    cmp rcx,126
    ja .bad
    inc rcx
    mov eax,[INPUT]
    cmp rax,rcx
    jne .bad
    page BCPAGE,3
    call flush
    xor eax,eax
    mov edi,BCPAGE
    mov ecx,512
    rep stosq
    mov esi,ACCEPTED
    mov edi,BCPAGE
    mov ecx,[BC_COUNT]
    rep movsd
%ifdef TEST_COPY_DAMAGE
    inc dword [BCPAGE+4]
%endif
    mov dword [BCPTE],BCPAGE|5  ; read-only, NX remains set
    call flush
    mov edi,BCPAGE
    mov esi,ACCEPTED
    mov ecx,[BC_COUNT]
    repe cmpsd
    jne .bad
    mov qword [VM_RAN],1
    clc
    ret
.bad:
    stc
    ret

clear_stream:
    cmp qword [BCPTE],0
    je .done
    page BCPAGE,3
    call flush
    xor eax,eax
    mov edi,BCPAGE
    mov ecx,512
    rep stosq
    mov qword [BCPTE],0
    call flush
.done:
    ret

compiled_tag db 'COMPILER RETURN VECTOR=',0

; Only these bytes are copied to VM text. No parser or source.
vm_only:
    mov qword [USTACK],0x1300
%ifdef TEST_VM_WRITE
    mov byte [BCPAGE],0
%elifdef TEST_VM_EXEC
    mov eax,BCPAGE
    jmp rax
%elifdef TEST_VM_KERNEL
    mov eax,[ACCEPTED]
%elifdef TEST_VM_HANG
    jmp $
%endif
    lea edi,[BCPAGE+rdi*4]
    %include "x64/run.inc"
.arithmetic:
    mov eax,65536
    jmp .report
.syntax:
.refused:
    mov eax,6
    int 32
    ud2
vm_end:
