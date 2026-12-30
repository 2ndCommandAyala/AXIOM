; Copied to UTEXT. No pointers or authority in the four packed keys.
%ifdef TEST_PLAN63
%if TEST_PLAN63 = 1
    mov al,[0x115000]           ; supervisor raw scratch
%elif TEST_PLAN63 = 2
    mov byte [DATA63],1         ; immutable projection
%elif TEST_PLAN63 = 3
    mov eax,DATA63
    jmp rax                     ; nonexecutable projection
%elif TEST_PLAN63 = 4
    mov al,[0x100808]           ; supervisor answer
%elif TEST_PLAN63 = 5
    in al,0x60
%elif TEST_PLAN63 = 6
    mov dx,0x1f0
    in ax,dx
%elif TEST_PLAN63 = 7
    mov byte [0xb8000],65
%elif TEST_PLAN63 = 8
    mov eax,4                   ; valid open ID, not earliest
    int 32
%elif TEST_PLAN63 = 9
    jmp $
%elif TEST_PLAN63 = 10
    mov al,[0x116000]           ; ungranted page
%else
%error "unknown worker test"
%endif
%endif
    xor eax,eax
    mov ecx,4
.next63:
    mov edx,[DATA63+rcx*4-4]
    test edx,edx
    jz .skip63
    test eax,eax
    jz .use63
    cmp edx,eax
    jae .skip63
.use63:
    mov eax,edx
.skip63:
    loop .next63
    and eax,255
    int 32
    ud2
