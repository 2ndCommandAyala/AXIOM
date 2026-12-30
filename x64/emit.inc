; Return a count, never a pointer. USTACK+256 is the only export window.
    sub edi,STREAM
    shr edi,2
%ifdef BIND_TASK
; Standalone structural probes. Each emits a short, deliberately
; malformed stream except SWAP_NAME (legal but semantically wrong).
%macro stream 1-*
    mov edi,%0
    %assign offset 0
    %rep %0
        mov dword [STREAM+offset],%1
        %assign offset offset+4
        %rotate 1
    %endrep
%endmacro
%ifdef TEST_RETIRED_POSITION
    stream 65537
%elifdef TEST_RETIRED_COUNT
    stream 65539
%elifdef TEST_AT_EMPTY
    stream 0x90000,1
%elifdef TEST_AT_BORROW
    stream 1,0,0x30000,0x90000,2,0x40000,3,0x50000,0x2002b
%elifdef TEST_AT_WIDE
    stream 1,0x90001
%elifdef TEST_FREE
    stream 0x70000
%elifdef TEST_MISSING_INIT
    stream 0x60000,0,0x80000
%elifdef TEST_NO_BODY
    stream 1,0x60000,0x80000
%elifdef TEST_TWO_BODIES
    stream 1,0x60000,2,3,0x80000,0x2002b
%elifdef TEST_OPEN_NAME
    stream 2,0x60000,0x70000
%elifdef TEST_ORPHAN_CLOSE
    stream 2,0x80000
%elifdef TEST_TOO_FAR
    stream 1,0x60000,0x70001,0x80000
%elifdef TEST_HIGH_LOAD
    stream 1,0x60000,0x80070000,0x80000
%elifdef TEST_STALE
    stream 1,0x60000,0x70000,0x80000,0x70000,0x2002b
%elifdef TEST_HIDDEN_FREE
    stream 0,0x30000,1,0x40000,0x70000,0x50000
%elifdef TEST_CROSS_ARM
    stream 0,0x30000,1,0x60000,2,0x40000,0x70000,0x80000,0x50000
%elifdef TEST_CROSS_CLOSE
    stream 0,0x30000,1,0x40000,2,0x80000
%elifdef TEST_NAME_BORROW
    stream 1,2,0x60000,3,0x2002b,4,0x80000,0x2002b
%elifdef TEST_NAME_DEPTH
    mov ebx,STREAM
    mov ecx,13
.fill_names:
    mov dword [rbx],1
    mov dword [rbx+4],0x60000
    add ebx,8
    loop .fill_names
    mov dword [rbx],0
    mov ecx,13
.end_names:
    add ebx,4
    mov dword [rbx],0x80000
    loop .end_names
    mov edi,40
%elifdef TEST_SWAP_NAME
    mov dword [STREAM+16],65536
%endif
%endif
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
