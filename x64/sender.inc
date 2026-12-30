; Copied as a standalone position-independent ring-3 fixture.
    mov r10,rdi
    add r10,r10
    mov r15,CANARY
    mov rax,r15
    mov ecx,512
    mov edi,USTACK
    rep stosq
    mov edx,1
    mov esi,2
    mov rax,r10
%ifdef TEST_HANDLE
    inc edx
%elifdef TEST_WIDE_HANDLE
    bts rdx,32
%elifdef TEST_DEST
    inc esi
%elifdef TEST_WIDE_DEST
    bts rsi,32
%elifdef TEST_INVALID
    inc eax
%elifdef TEST_WIDE
    bts rax,32
%endif
%ifndef TEST_SILENT
    int 33
%endif
%ifdef TEST_REPLAY
    mov eax,12
    int 33
    test eax,eax
    jnz .fail
%elifdef TEST_REPEAT
    mov rax,r10
    int 33
    test eax,eax
    jnz .fail
%elifdef TEST_TRAP
    ud2
%elifdef TEST_OVERRUN
.loop:
    jmp .loop
%elifdef TEST_FLOOD
.loop:
    mov rax,r10
    int 33
    jmp .loop
%elifdef TEST_BAD_SP
    push rax
%endif
    mov rax,r10
%ifdef TEST_MISMATCH
    add rax,1
%endif
    int 32
.fail:
    ud2
