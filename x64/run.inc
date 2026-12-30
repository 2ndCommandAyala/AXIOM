    mov r12d,edi
    xor edi,edi                 ; x
.again:
%ifdef SPLIT_TASK
    mov esi,BCPAGE
%else
    mov esi,STREAM
%endif
    mov ebx,VALUES
.token:
    lodsd
    cmp eax,65535
    jbe .store
    cmp eax,65536
    jne .binary
    mov eax,edi
    jmp .store
.binary:
    ; The parser emits exactly two subtrees before each operator.
    sub ebx,8
    mov edx,[rbx+4]
    mov r8d,eax
    mov eax,[rbx]
    cmp r8b,'+'
    je .add
    cmp r8b,'-'
    je .sub
    imul eax,edx                ; u16*u16 fits a full unsigned dword
    jmp .range
.add:
    add eax,edx
    jmp .range
.sub:
    sub eax,edx
.range:
    cmp eax,65535
    ja .arithmetic
.store:
    mov [rbx],eax
    add ebx,4
    cmp esi,r12d
    jb .token
    cmp ebx,VALUES+4
    jne .syntax
    cmp rdi,r14
    jne .report
    mov r13d,eax
.report:
%ifdef TEST_VM_WRONG
    cmp edi,50
    jne .normal
    xor eax,1
.normal:
%endif
%ifdef TEST_SKIP
    inc edi
%elifdef TEST_WIDE_X
    bts rdi,32
%elifdef TEST_WIDE_Y
    bts rax,32
%elifdef TEST_EARLY
    cmp edi,35
    je .offer
%elifdef TEST_SPIN
    cmp edi,50
    je $
%endif
    int 34
    test eax,eax
    jz .refused
    inc edi
    cmp edi,51
    jb .again
.offer:
%ifdef DUAL_TASK
    xor eax,eax
    int 32
%else
    mov edx,1
    mov esi,2
    mov rax,r13
%ifdef TEST_FORGE
    inc eax
%endif
    int 33
%ifdef TEST_SELF_REVIEW
    int 35
%endif
%ifdef TEST_AFTER
    int 34
%elifdef TEST_HANG
    jmp $
%elifdef TEST_TRAP
    ud2
%endif
    mov rax,r13
%ifdef TEST_MISMATCH
    inc eax
%endif
    int 32
    ud2
%endif
