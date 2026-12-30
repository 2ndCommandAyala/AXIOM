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
%ifdef SPLIT_TASK
    %include "x64/emit.inc"
%else
    %include "x64/run.inc"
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
%ifdef BRANCH_TASK
    cmp al,'i'
    je .ifzero
%endif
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

%ifdef BRANCH_TASK
; The three markers occupy fewer words than the number of bytes
; consumed by "(if0 ... )". The existing 127-word bound still holds.
.ifzero:
    lea eax,[rsi+2]
    cmp eax,ebp
    ja .syntax
    cmp word [rsi],'f0'
    jne .syntax
    add esi,2
    call .space
    call .expr
    mov eax,0x30000
    stosd
    call .space
    call .expr
    mov eax,0x40000
    stosd
    call .space
    call .expr
    call .spaces
    cmp esi,ebp
    jae .syntax
    lodsb
    cmp al,')'
    jne .syntax
    dec ecx
    mov eax,0x50000
    jmp .emit
%endif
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
%ifndef SPLIT_TASK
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
%endif
.abort:
    mov esp,UTOP
%ifdef DUAL_TASK
    mov eax,r15d
%else
    mov rax,-1
%endif
    int 32
    ud2
