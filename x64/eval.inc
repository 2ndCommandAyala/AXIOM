; Position-independent ring-3 rule worker. All source, postfix records and
; operands are in one NX page. No address or native instruction from input.
; Offsets 16..255 reserved for length + source. 256..763: <=127 words.
; Through Seed 21 (191 bytes), each non-root atom needs a separator and a byte.
; Operators cost at least two bytes per word, except if0: "(if0" and
; ")" cover 3 markers (the first two already fit before the close).
; Thus 3 bytes per 2 words suffice, even for unfinished lists. Seed 22
; instead explicitly bounds each write for the larger 239-byte rule slot.
; 768..1275: <=127 operands. Upper half: bounded parser call stack.
%define STREAM (USTACK+256)
%define VALUES (USTACK+768)
%ifdef BIND_TASK
%define NAMES (USTACK+1280)
    xor r10d,r10d               ; number of visible binding names
%endif
    mov r14,rdi                 ; query x
%ifdef MODULE_TASK
%ifdef TEST_MODULE_WRITE
    mov byte [SOURCE+1],0
%elifdef TEST_MODULE_EXEC
    mov eax,SOURCE+1
    jmp rax
%endif
    movzx ebp,word [SOURCE-1]
    cmp ebp,512
%else
    movzx ebp,byte [SOURCE]
%ifdef ORDER_TASK
    cmp ebp,239
%elifdef CURSOR_TASK
    cmp ebp,191
%elifdef TRANSLATE_TASK
    cmp ebp,143
%else
    cmp ebp,127
%endif
%endif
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
%ifdef ORDER_TASK
    cmp al,'s'
    jb .not_state
    cmp al,'u'
    ja .not_state
    movzx eax,al
    add eax,65540-'s'
    jmp .emit
.not_state:
%endif
%ifdef CURSOR_TASK
    cmp al,'n'
    jne .ordinary
    mov eax,65538
    jmp .emit
.ordinary:
%elifdef READER_TASK
    cmp al,'n'
    je .size_atom
    cmp al,'p'
    je .position_atom
    cmp al,'r'
    jne .ordinary
    mov eax,65539
    jmp .emit
.position_atom:
    mov eax,65537
    jmp .emit
.size_atom:
    mov eax,65538
    jmp .emit
.ordinary:
%elifdef TRANSLATE_TASK
    cmp al,'p'
    jb .ordinary
    cmp al,'r'
    ja .ordinary
    movzx eax,al
    add eax,65537-'p'
    jmp .emit
.ordinary:
%endif
%ifdef BIND_TASK
    cmp al,'a'
    jb .not_name
    cmp al,'h'
    jbe .reference
.not_name:
%endif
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
%ifdef ORDER_TASK
    cmp edi,STREAM+127*4        ; larger source slot, same export limit
    jae .length
%endif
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
%ifdef READER_TASK
    cmp al,'a'
    je .source_byte
%endif
%ifdef BRANCH_TASK
    cmp al,'i'
    je .ifzero
%ifdef BIND_TASK
    cmp al,'l'
    je .let
%endif
%endif
    cmp al,'+'
    je .op
    cmp al,'-'
    je .op
%ifdef ORDER_TASK
    cmp al,':'
    je .op
%endif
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

%ifdef READER_TASK
.source_byte:
    cmp esi,ebp
    jae .syntax
    lodsb
    cmp al,'t'
    jne .syntax
    call .space
    call .expr
    call .spaces
    cmp esi,ebp
    jae .syntax
    lodsb
    cmp al,')'
    jne .syntax
    dec ecx
    mov eax,0x90000
    jmp .emit
%endif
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
%ifdef ORDER_TASK
    cmp edi,STREAM+127*4        ; larger source slot, same export limit
    jae .length
%endif
    stosd
    call .space
    call .expr
    mov eax,0x40000
%ifdef ORDER_TASK
    cmp edi,STREAM+127*4        ; larger source slot, same export limit
    jae .length
%endif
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
%ifdef BIND_TASK
; Compile to a distance from the innermost binding, never a pointer.
.reference:
    mov edx,r10d
.lookup:
    test edx,edx
    jz .syntax
    dec edx
    cmp al,[NAMES+rdx]
    jne .lookup
    mov eax,r10d
    sub eax,edx
    add eax,0x6ffff
    jmp .emit
.let:
    lea eax,[rsi+2]
    cmp eax,ebp
    ja .syntax
    cmp word [rsi],'et'
    jne .syntax
    add esi,2
    call .space
    cmp esi,ebp
    jae .syntax
    lodsb
    cmp al,'a'
    jb .syntax
    cmp al,'h'
    ja .syntax
    push rax
    call .space
    call .expr                  ; initializer uses the outer environment
    pop rax
    mov [NAMES+r10],al
    inc r10d
    mov eax,0x60000
%ifdef ORDER_TASK
    cmp edi,STREAM+127*4        ; larger source slot, same export limit
    jae .length
%endif
    stosd
    call .space
    call .expr
    call .spaces
    cmp esi,ebp
    jae .syntax
    lodsb
    cmp al,')'
    jne .syntax
    dec r10d
    mov byte [NAMES+r10],0
    dec ecx
    mov eax,0x80000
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
