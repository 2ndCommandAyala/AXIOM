; Supervisor reader. A byte length, 7..61 bytes of canonical ASCII,
; then zeros to the end of the input record. No pointer from input.
validate_expression:
    movzx edx,byte [expression]
    cmp edx,7
    jb .bad
    cmp edx,61
    ja .bad
    mov esi,expression+1
    add edx,esi
    mov edi,edx
    mov ecx,expression+64
    sub ecx,edi
    xor eax,eax
    repe scasb
    jne .bad
    xor ecx,ecx
    mov edi,REF_WORDS
    call .read
    cmp esi,edx
    jne .bad
    sub edi,REF_WORDS
    shr edi,2
    mov [REF_COUNT],edi
    clc
    ret
.read:
    cmp esi,edx
    jae .bad
    movzx eax,byte [rsi]
    inc esi
    cmp al,'('
    je .list
    cmp al,'x'
    jne .number
    mov eax,65536
    jmp .save
.number:
    sub eax,'0'
    cmp eax,9
    ja .bad
.save:
    cmp edi,REF_WORDS+21*4
    jae .bad
    stosd
    ret
.list:
    inc ecx
    cmp ecx,4
    ja .bad
    cmp esi,edx
    jae .bad
    movzx eax,byte [rsi]
    inc esi
    cmp al,'+'
    je .args
    cmp al,'*'
    je .args
    cmp al,'-'
    jne .bad
.args:
    push rax
    call .arg
    call .arg
    cmp esi,edx
    jae .bad
    lodsb
    cmp al,')'
    jne .bad
    pop rax
    or eax,0x20000
    dec ecx
    jmp .save
.arg:
    cmp esi,edx
    jae .bad
    lodsb
    cmp al,' '
    jne .bad
    jmp .read
.bad:
    ; No return through a partial parser frame. No user pages mapped.
    mov esp,STACK_TOP
    jmp invalid_expression

verify_translation:
    cmp ebp,[REF_COUNT]
    jne .bad
    mov ecx,ebp
    mov esi,REF_WORDS
    mov edi,ACCEPTED
    repe cmpsd
    jne .bad
    clc
    ret
.bad:
    stc
    ret

; Re-evaluate the validated, read-only prefix text, not worker output.
; Evaluate both subtrees to consume the input; propagate errors even
; if a parent multiplication by zero could erase the failed value.
expression_reference:
    mov esi,expression+1
.value:
    movzx eax,byte [rsi]
    inc esi
    cmp al,'('
    je .list
    cmp al,'x'
    je .input
    sub eax,'0'
    ret
.input:
    mov eax,ecx
    ret
.list:
    movzx eax,byte [rsi]
    push rax
    add esi,2
    call .value
    push rax
    inc esi
    call .value
    inc esi
    pop rdx
    pop r8
    cmp eax,65535
    ja .error
    cmp edx,65535
    ja .error
    cmp r8b,'+'
    je .plus
    cmp r8b,'-'
    je .minus
    imul eax,edx
    jmp .range
.plus:
    add eax,edx
    jmp .range
.minus:
    sub edx,eax
    mov eax,edx
.range:
    cmp eax,65535
    jbe .return
.error:
    mov eax,65536
.return:
    ret
