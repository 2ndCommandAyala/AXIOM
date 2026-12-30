; Return a count, never a pointer. USTACK+256 is the only export window.
    sub edi,STREAM
    shr edi,2
; Negative controls for the default conditional's 8-word stream.
%ifdef TEST_NO_TEST
    mov dword [STREAM],0x30000
%elifdef TEST_NO_END
    dec edi
%elifdef TEST_NO_ELSE
    mov dword [STREAM+12],0x50000
%elifdef TEST_DOUBLE_ELSE
    mov dword [STREAM+28],0x40000
%elifdef TEST_ORPHAN
    mov dword [STREAM+4],0x40000
%elifdef TEST_WIDE_MARK
    inc dword [STREAM+4]
%elifdef TEST_EMPTY_YES
    mov dword [STREAM+8],0x40000
%elifdef TEST_EXTRA_NO
    mov dword [STREAM+24],0
%elifdef TEST_BAD_HIDDEN
    mov dword [STREAM+24],0x2002f
    mov dword [STREAM],0
%elifdef TEST_BORROW
    ; Outer literal, condition, IF, literal, ADD, literal, ELSE, literal, END, ADD.
    ; A net-height-only verifier misses consumption of the outer literal.
    mov dword [STREAM],1
    mov dword [STREAM+4],0
    mov dword [STREAM+8],0x30000
    mov dword [STREAM+12],1
    mov dword [STREAM+16],0x2002b
    mov dword [STREAM+20],2
    mov dword [STREAM+24],0x40000
    mov dword [STREAM+28],3
    mov dword [STREAM+32],0x50000
    mov dword [STREAM+36],0x2002b
    mov edi,10
%elifdef TEST_EMPTY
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
