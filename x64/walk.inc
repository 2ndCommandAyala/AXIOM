; Ring 3, fresh zeroed stack page. ORDERED[0] holds token count;
; ORDERED[1..21] holds ASCII in Seed 19, zero-based byte positions
; in Seed 20. Zero is reserved: the first source byte is always '('.
; The workers build these tables separately, in operand-first order.
    movzx edx,byte [TEXT_INPUT]
    cmp edx,61
    ja .walk_bad
    mov esi,TEXT_INPUT+1
    add edx,esi
    xor r8d,r8d
    xor r9d,r9d
%ifdef WALK_DIRECT
    ; Interpreter path: recursively visit left and right, then the op.
    call .walk_node
    cmp esi,edx
    jne .walk_bad
    jmp .walk_end
.walk_node:
    cmp esi,edx
    jae .walk_bad
    lodsb
    cmp al,'('
%ifdef READER_TASK
    je .walk_list
    mov eax,esi
    sub eax,TEXT_INPUT+2
    jmp .walk_output
.walk_list:
%else
    jne .walk_output
%endif
    inc r8d
    cmp r8d,4
    ja .walk_bad
    cmp esi,edx
    jae .walk_bad
    lodsb
%ifdef READER_TASK
    mov eax,esi
    sub eax,TEXT_INPUT+2
%endif
    push rax
    call .walk_arg
    call .walk_arg
    cmp esi,edx
    jae .walk_bad
    lodsb
    cmp al,')'
    jne .walk_bad
    pop rax
    dec r8d
.walk_output:
    inc r9d
    cmp r9d,21
    ja .walk_bad
    mov [ORDERED+r9],al
    ret
.walk_arg:
    cmp esi,edx
    jae .walk_bad
    lodsb
    cmp al,' '
    jne .walk_bad
    jmp .walk_node
%else
    ; VM path: linear scan, push operators, pop at closing parentheses.
.walk_next:
    cmp esi,edx
    jae .walk_end
    lodsb
    cmp al,' '
    je .walk_next
    cmp al,'('
    je .walk_push
    cmp al,')'
%ifdef READER_TASK
    je .walk_pop
    mov eax,esi
    sub eax,TEXT_INPUT+2
    jmp .walk_append
.walk_pop:
%else
    jne .walk_append
%endif
    test r8d,r8d
    jz .walk_bad
    dec r8d
    mov al,[PENDING_OP+r8]
    mov byte [PENDING_OP+r8],0
.walk_append:
    inc r9d
    cmp r9d,21
    ja .walk_bad
    mov [ORDERED+r9],al
    jmp .walk_next
.walk_push:
    cmp r8d,4
    jae .walk_bad
    cmp esi,edx
    jae .walk_bad
    lodsb
%ifdef READER_TASK
    mov eax,esi
    sub eax,TEXT_INPUT+2
%endif
    mov [PENDING_OP+r8],al
    inc r8d
    jmp .walk_next
%endif
.walk_bad:
    mov esp,UTOP
    mov eax,6
    int 32
    ud2
.walk_end:
    test r8d,r8d
    jnz .walk_bad
    mov [ORDERED],r9b
%ifdef TEST_WALK_DIRECT
%ifdef WALK_DIRECT
    mov byte [ORDERED+1],'9'
%endif
%endif
%ifdef TEST_WALK_VM
%ifndef WALK_DIRECT
    mov byte [ORDERED+1],'9'
%endif
%endif
