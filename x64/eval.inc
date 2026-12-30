; Position-independent ring-3 rule worker. All source, postfix records and
; operands are in one NX page. No address or native instruction from input.
; Offsets 16..144: length + source. 256..763: <=127 dword tokens.
; 768..1275: <=127 operands. Upper half: bounded parser call stack.
%define STREAM (USTACK+256)
%define VALUES (USTACK+768)
    mov r14,rdi                 ; query x
    movzx ebp,byte [SOURCE]
    cmp ebp,127
    ja .length
    mov esi,SOURCE+1
    add ebp,esi                 ; exclusive limit, not a sentinel
    mov edi,STREAM
    xor ecx,ecx
    call .expr
    call .spaces
    cmp esi,ebp
    jne .syntax
    mov r12d,edi
    xor edi,edi                 ; x
.again:
    mov esi,STREAM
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

; Recursive descent, <=12 binary levels. Each node consumes at least
; one distinct source byte. Literals and x require a token boundary.
.spaces:
    cmp esi,ebp
    jae .done
    cmp byte [rsi],' '
    jne .done
    inc esi
    jmp .spaces
.done:
    ret
.space:
    cmp esi,ebp
    jae .syntax
    cmp byte [rsi],' '
    jne .syntax
    jmp .spaces
.expr:
    call .spaces
    cmp esi,ebp
    jae .syntax
    lodsb
    cmp al,'('
    je .list
    cmp al,'x'
    je .variable
    dec esi
    xor eax,eax
.digit:
    movzx edx,byte [rsi]
    sub edx,'0'
    cmp edx,9
    ja .syntax
    imul eax,10
    add eax,edx
    cmp eax,65535
    ja .literal
    inc esi
    cmp esi,ebp
    jae .emit
    cmp byte [rsi],' '
    je .emit
    cmp byte [rsi],')'
    jne .digit
.emit:
    stosd
    ret
.variable:
    mov eax,65536
    jmp .emit
.list:
    inc ecx
    cmp ecx,12
    ja .depth
    call .spaces
    cmp esi,ebp
    jae .syntax
    movzx eax,byte [rsi]
    inc esi
    cmp al,'+'
    je .op
    cmp al,'-'
    je .op
    cmp al,'*'
    jne .syntax
.op:
    push rax
    call .space
    call .expr
    call .space
    call .expr
    call .spaces
    cmp esi,ebp
    jae .syntax
    lodsb
    cmp al,')'
    jne .syntax
    pop rax
    or eax,0x20000
    dec ecx
    jmp .emit

.length:
    mov r15d,1
    jmp .abort
.syntax:
    mov r15d,2
    jmp .abort
.depth:
    mov r15d,3
    jmp .abort
.literal:
    mov r15d,4
    jmp .abort
.arithmetic:
%ifdef DUAL_TASK
    mov eax,65536              ; per-input arithmetic rejection, keep testing
    jmp .report
%else
    mov r15d,5
%endif
    jmp .abort
.refused:
    mov r15d,6
.abort:
    mov esp,UTOP
%ifdef DUAL_TASK
    mov eax,r15d
%else
    mov rax,-1
%endif
    int 32
    ud2
