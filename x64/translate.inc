%ifdef NESTED_TASK
%include "x64/nested.inc"
%else
; Exactly seven ASCII bytes plus an explicit length and zero tail.
validate_expression:
    cmp word [expression],0x2807
    jne .bad
    cmp byte [expression+3],' '
    jne .bad
    cmp byte [expression+5],' '
    jne .bad
    cmp byte [expression+7],')'
    jne .bad
    cmp qword [expression+8],0
    jne .bad
    mov al,[expression+2]
    cmp al,'*'
    je .args
    cmp al,'+'
    je .args
    cmp al,'-'
    jne .bad
.args:
    mov al,[expression+4]
    call .operand
    jc .bad
    mov al,[expression+6]
.operand:
    cmp al,'x'
    je .ok
    sub al,'0'
    cmp al,9
    ja .bad
.ok:
    clc
    ret
.bad:
    stc
    ret
%endif
invalid_expression:
    mov edi,expression_bad
    call puts64
    jmp park
expression_bad db 'HALT EXPRESSION',13,10,0

; Only the translator VM and direct interpreter see a private copy.
install_expression:
    cmp byte [CURRENT],2
    je .absent
    cmp qword [PHASE],0
    jne .absent
    page TEXT_INPUT,3
    call flush
    xor eax,eax
    mov edi,TEXT_INPUT
    mov ecx,512
    rep stosq
    mov esi,expression
    mov edi,TEXT_INPUT
%ifdef NESTED_TASK
    mov ecx,8
%else
    mov ecx,2
%endif
    rep movsq
%ifdef TEST_INPUT_COPY
    inc byte [TEXT_INPUT+4]
%endif
    mov dword [TEXT_PTE],TEXT_INPUT|5
    call flush
    mov esi,expression
    mov edi,TEXT_INPUT
%ifdef NESTED_TASK
    mov ecx,8
%else
    mov ecx,2
%endif
    repe cmpsq
    jne fail_task
    ret
.absent:
    cmp qword [TEXT_PTE],0
    jne fail_task
    ret
remove_expression:
    movzx edx,byte [CURRENT]
    cmp qword [PHASE],1
    jne .record
    mov edx,3
.record:
    mov rax,[TEXT_PTE]
    mov [TEXT_FLAGS+rdx*8],rax
    test rax,rax
    jz .done
    page TEXT_INPUT,3
    call flush
    xor eax,eax
    mov edi,TEXT_INPUT
    mov ecx,512
    rep stosq
    mov qword [TEXT_PTE],0
    call flush
.done:
    ret

%ifndef NESTED_TASK
; Check the three generated words against the original expression,
; not a second reading of the worker's copy. Never correct a bad word.
verify_translation:
    cmp ebp,3
    jne .bad
    movzx eax,byte [expression+2]
    or eax,0x20000
    cmp [ACCEPTED+8],eax
    jne .bad
    xor ecx,ecx
.next:
    movzx eax,byte [expression+4+rcx*2]
    cmp eax,'x'
    jne .number
    mov eax,65536
    jmp .compare
.number:
    sub eax,'0'
.compare:
    cmp [ACCEPTED+rcx*4],eax
    jne .bad
    inc ecx
    cmp ecx,2
    jb .next
    clc
    ret
.bad:
    stc
    ret

; Independent arithmetic directly from ASCII. Preserve ECX (query).
expression_reference:
    movzx eax,byte [expression+4]
    call .value
    mov edx,eax
    movzx eax,byte [expression+6]
    call .value
    cmp byte [expression+2],'+'
    je .plus
    cmp byte [expression+2],'-'
    je .minus
    imul eax,edx
    ret
.plus:
    add eax,edx
    ret
.minus:
    sub edx,eax
    mov eax,65536
    cmovnc eax,edx
    ret
.value:
    cmp eax,'x'
    je .input
    sub eax,'0'
    ret
.input:
    mov eax,ecx
    ret
%endif
