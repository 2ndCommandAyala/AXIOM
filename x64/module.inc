; One selected data page (Seed 23: 7c00), mapped only during validation
; and the two source readers. CRC detects damage, not malicious changes.
validate_module:
%ifdef RETRY_TASK
    mov eax,[SELECTED]
    or eax,1
    mov [MODULE_PTE],eax
    mov dword [MODULE_PTE+4],0x80000000
%else
    page MODULE_BASE,1
%endif
    call flush
    cmp dword [MODULE_BASE],'AXS1'
    jne .bad
    cmp dword [MODULE_BASE+4],'RULE'
    jne .bad
    cmp word [MODULE_BASE+12],0
    jne .bad
    movzx ecx,word [MODULE_BASE+14]
    test ecx,ecx
    jz .bad
    cmp ecx,512
    ja .bad
    mov esi,MODULE_BASE+16
.ascii:
    lodsb
    sub al,32
    cmp al,94
    ja .bad
    loop .ascii
    mov edi,esi
    mov ecx,MODULE_BASE+4096
    sub ecx,edi
    xor eax,eax
    repe scasb
    jne .bad
    mov eax,-1
    mov esi,MODULE_BASE+12
    mov ecx,4096-12
.byte:
    xor al,[rsi]
    inc esi
    mov edx,8
.bit:
    shr eax,1
    jnc .next
    xor eax,0xedb88320
.next:
    dec edx
    jnz .bit
    loop .byte
    not eax
    cmp eax,[MODULE_BASE+8]
    jne .bad
    mov qword [MODULE_PTE],0
%ifdef RETRY_TASK
    call flush
    clc
    ret
%else
    jmp flush
%endif
.bad:
    mov qword [MODULE_PTE],0
    call flush
%ifdef RETRY_TASK
    stc
    ret
%else
    mov edi,module_bad
    call puts64
    mov esp,STACK_TOP
    jmp park
module_bad db 'HALT MODULE',13,10,0
%endif
