; Return a count, never a pointer. USTACK+256 is the only export window.
    sub edi,STREAM
    shr edi,2
%ifdef TEST_EMPTY
    xor edi,edi
%elifdef TEST_HUGE
    mov edi,128
%elifdef TEST_WIDE_COUNT
    bts rdi,32
%elifdef TEST_UNKNOWN
    mov dword [STREAM+8],0x2002f
%elifdef TEST_RESERVED
    mov dword [STREAM+4],65537
%elifdef TEST_WIDE_OP
    bts dword [STREAM+8],31
%elifdef TEST_UNDERFLOW
    mov dword [STREAM],0x2002b
%elifdef TEST_SURPLUS
    mov edi,2
%elifdef TEST_OVERDEPTH
    mov edi,14
    mov ecx,14
    mov ebx,STREAM
.fill:
    mov dword [rbx],1
    add ebx,4
    loop .fill
%elifdef TEST_ALTER
    mov dword [STREAM+4],1
%elifdef TEST_COMP_SAMPLE
    int 34
%elifdef TEST_COMP_FAULT
    ud2
%elifdef TEST_COMP_SPIN
    jmp $
%elifdef TEST_COMP_STACK
    push rdi
%endif
    mov rax,rdi
    int 32
    ud2
