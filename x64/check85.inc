; CRC-32 for accidental damage, not authentication. ES:DI, CX bytes.
crc85:
    mov eax,-1
.byte:
    xor al,[es:di]
    inc di
    mov dl,8
.bit:
    shr eax,1
    jnc .skip
    xor eax,0xedb88320
.skip:
    dec dl
    jnz .bit
    loop .byte
    not eax
    ret
