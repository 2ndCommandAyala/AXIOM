; Both sources are already reconstructed. Only the sealed comparison
; enters here. No original or recovered state is modified.
    mov edi,0xb8000+160*16
    mov esi,who99
    call paint77
    mov edi,0xb8000+160*10
    mov edx,[SEAL98+195]
    movzx ecx,byte [SEAL98+18]
    call .origins
    call .latest
    mov edx,[rsi+50]
    movzx ecx,byte [NOW98+2]
    mov edi,0xb8000+160*14
    call .origins
    jmp .done99
.origins:
    mov esi,line99
    call paint77
    lea edi,[rdi+rcx*2]
.symbol:
    mov eax,edx
    and eax,7
    mov al,[rax+letters99]
    mov ah,0x0b
    sub edi,2
    mov [rdi],ax
    shr edx,3
    loop .symbol
    ret
.done99:
