; AX39: one supervisor per guest, no shared RAM or writable drive.
%define DESK  0x100100
%define FRAME 0x100120

library_start:
    xor eax,eax
    mov edi,DESK
    mov ecx,6
    rep stosq
    mov edi,choose
    call puts64
.select:
    in al,0x64
    test al,0xc0
    jnz .error
    test al,1
    jz .select
    in al,0x60
    sub al,2                  ; set 1: '1' through '3'
    cmp al,2
    ja .select
    movzx r12d,al
    inc r12d                  ; immutable branch ID
    mov edi,listening
    call puts64
    xor r13d,r13d
.poll:
    ; Keyboard first, even between bytes of a partial frame.
    in al,0x64
    test al,0xc0
    jnz .error
    test al,1
    jz .serial
    test al,0x20
    jnz .error
    in al,0x60
    mov edx,'c'
    cmp al,0x2e
    je .step
    mov edx,'o'
    cmp al,0x18
    je .step
    jmp .poll
.serial:
    mov dx,0x3fd
    in al,dx
    test al,0x1e
    jnz .error
    test al,1
    jz .idle
    mov dx,0x3f8
    in al,dx
    mov [FRAME+r13],al
    inc r13d
    cmp r13d,11
    jb .poll
    xor r13d,r13d
    cmp dword [FRAME],'AX39'
    jne .error
    cmp byte [FRAME+10],10
    jne .error
    mov ecx,9
    xor eax,eax
.sum:
    add al,[FRAME+rcx-1]
    loop .sum
    cmp al,[FRAME+9]
    jne .error
    xor edx,edx
.step:
    mov edi,DESK
    mov esi,r12d
    mov ecx,FRAME+4
    call branch_step
    mov [DESK+24],rax
    call hex64
    mov edi,eol
    call puts64
    jmp .poll
.idle:
    pause
    jmp .poll
.error:
    mov edi,bad_wire
    call puts64
    jmp park
choose db 'LOCAL BRANCH?',13,10,0
listening db 'DESK CLOSED',13,10,0
bad_wire db 'HALT DESK',13,10,0
branch_step:
    incbin 'build/library.bin'
