; Validate all three fixed supervisor RO/NX slots before mapping any
; staging page. The disk supplies no pointers, jumps or copy lengths.
validate_components:
    mov esi,0xc000
    xor ebx,ebx
.slot:
    cmp dword [rsi],'AXC1'
    jne .bad
    lea eax,[rbx+1]
    cmp [rsi+4],eax
    jne .bad
    mov edx,[component_lengths+rbx*4]
    cmp edx,[rsi+8]
    jne .bad
    test edx,edx
    jz .bad
    cmp edx,4080
    ja .bad
    cmp dword [rsi+12],0
    jne .bad
    lea edi,[rsi+rdx+16]
    mov ecx,4080
    sub ecx,edx
    jz .crc
    xor eax,eax
    repe scasb
    jne .bad
.crc:
%ifdef RETRY_TASK
    call .crc_page
    jmp .compare
.crc_page:
%endif
    ; Standard reflected CRC-32, same convention as zlib.crc32.
    ; Checks accidental corruption only, not authenticity.
    mov eax,-1
    mov ecx,4096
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
%ifdef RETRY_TASK
    ret
.compare:
%endif
    cmp eax,[component_crcs+rbx*4]
    jne .bad
    inc ebx
    cmp ebx,3
    jb .slot
    clc
    ret
.bad:
    stc
    ret
invalid_components:
    mov edi,components_bad
    call puts64
    jmp park
components_bad db 'HALT COMPONENT',13,10,0
components_ok db 'COMPONENTS 3 OK',13,10,0
