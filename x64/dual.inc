; Two disjoint supervisor streams: count, invalid protocol flag, then
; 51 dwords. 65536 denotes an arithmetic failure, never an integer.
%define FIRST 0x100800
%define SECOND 0x100900
%define RESULT 0x100a00
%define AT_X (RESULT+8)
streams_init:
    mov edi,FIRST
    xor eax,eax
    mov ecx,67
    rep stosq
    mov qword [AT_X],-1
    ret

; INT 34 is the only observation gate. Never return the other result.
sample:
    cld
    cmp qword [rsp+8],UCS
    jne fail_task
%ifdef SPLIT_TASK
    cmp byte [CURRENT],1
    jbe .allowed
    mov qword [VIOLATION],1
    xor eax,eax
    iretq
.allowed:
%endif
    push rbx
    movzx ebx,byte [CURRENT]
    shl ebx,8
    add ebx,FIRST
%ifdef GENERATE_TASK
    cmp qword [PHASE],1
    jne .ordinary
    mov ebx,OUTPUT
.ordinary:
%endif
    cmp qword [rbx+8],0
    jne .deny
%ifndef CURSOR_TASK
    cmp rdi,51
    jae .bad
    cmp rdi,[rbx]
    jne .bad
    cmp rax,65536
    ja .bad
%endif
%ifdef BIND_TASK
    ; At each sample boundary the VM must have scrubbed its operands
    ; and bindings, or the interpreter its 12 syntax frames. The guest
    ; cannot see the other worker's page. Preserve its token cursor.
    push rsi
    push rcx
    mov esi,USTACK+768
    mov ecx,13
    cmp byte [CURRENT],0
    je .inspect
    mov esi,USTACK+256
    dec ecx
.inspect:
    cmp qword [rsi],0
    jne .inspected
    add esi,8
    loop .inspect
    xor ecx,ecx                 ; ZF=1 on a clean window
.inspected:
    pop rcx
    pop rsi
    jne .bad
%endif
%ifdef CURSOR_TASK
%include "x64/cursor.inc"
%endif
    mov [rbx+16+rdi*4],eax
    inc qword [rbx]
    mov eax,1
    pop rbx
    iretq
.bad:
    mov qword [rbx+8],1
.deny:
    xor eax,eax
    pop rbx
    iretq

; Status zero needs a full vector. Source rejections 1..4 require
; no samples. Reject a partial vector even with equal return codes.
stream_valid:
    movzx ecx,byte [CURRENT]
    shl ecx,8
    add ecx,FIRST
%ifdef GENERATE_TASK
    cmp qword [PHASE],1
    jne .ordinary
    mov ecx,OUTPUT
.ordinary:
%endif
    mov rax,[EVENT+56]
    cmp qword [rcx+8],0
    jne .bad
    cmp rax,4
    ja .bad
    test eax,eax
    jnz .error
    cmp qword [rcx],51
    jne .bad
    jmp .valid
.error:
    cmp qword [rcx],0
    jne .bad
.valid:
    mov qword [rcx+240],1
    clc
    ret
.bad:
    stc
    ret

compare_runs:
    mov edi,incomplete
%ifdef SPLIT_TASK
    cmp qword [CHECKED],2
    jne .normal
    cmp qword [SECOND+240],1
    jne .end
    mov edi,different_status
    mov rax,[COMP_FRAME+56]
    cmp rax,[HISTORY+128+56]
    jne .mismatch
    mov qword [RESULT],2
    mov edi,syntax_tag
    call puts64
    mov rax,[COMP_FRAME+56]
    call hex64
    jmp .newline
.normal:
%endif
    cmp qword [FIRST+240],1
    jne .end
    cmp qword [SECOND+240],1
    jne .end
    mov edi,different_status
    mov rax,[HISTORY+56]
    cmp rax,[HISTORY+128+56]
    jne .mismatch
    test rax,rax
    jnz .syntax
    xor ecx,ecx
    xor edx,edx
.loop:
    mov eax,[FIRST+16+rcx*4]
    cmp eax,[SECOND+16+rcx*4]
    jne .where
    cmp eax,65536
    jne .next
    inc edx
.next:
    inc ecx
    cmp ecx,51
    jb .loop
    mov qword [RESULT],1
    mov [RESULT+16],rdx
    mov edi,agree_tag
    call puts64
    mov edi,errors_tag
    call puts64
    mov rax,[RESULT+16]
    call hex64
    jmp .newline
.syntax:
    mov qword [RESULT],2
    mov edi,syntax_tag
    call puts64
    mov rax,[HISTORY+56]
    call hex64
    jmp .newline
.where:
    mov qword [AT_X],rcx
    mov edi,different_x
    call puts64
    mov rax,[AT_X]
    call hex64
    mov qword [RESULT],3
    jmp .newline
.mismatch:
    mov qword [RESULT],3
.end:
    call puts64
.newline:
    mov edi,eol
    jmp puts64
stream_tag db 'USER STREAM VECTOR=',0
incomplete db 'DUAL INCOMPLETE',0
different_status db 'DUAL MISMATCH STATUS',0
different_x db 'DUAL MISMATCH X=',0
agree_tag db 'DUAL MATCH 51',0
errors_tag db ' ARITHMETIC=',0
syntax_tag db 'DUAL MATCH REJECTION=',0
