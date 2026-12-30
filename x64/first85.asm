; Disposable 1.44 MiB BIOS floppy only. Load the checked menu below the stack.
bits 16
org 0x7c00
    jmp 0:start
start:
    cli
    cld
    xor ax,ax
    mov ds,ax
    mov es,ax
    mov ss,ax
    mov sp,0x7c00
    test dl,dl
    jnz failed
    sti
    int 0x12
    cmp ax,128
    jb failed
    mov ax,0x0208
    mov bx,0x6000
    mov cx,2
    xor dx,dx
    int 0x13
    jc failed
    cli
    xor ax,ax
    mov es,ax
    mov ds,ax
    mov cx,4096
    mov di,0x6000
    call crc85
    cmp eax,MENU_CRC
    jne failed
    jmp 0:0x6000

failed:
    cli
    cld
    mov ax,0xb800
    mov es,ax
    xor di,di
    mov si,msg
    mov ah,0x4f
.print:
    lodsb
    test al,al
    jz .halt
    stosw
    jmp .print
.halt:
    hlt
    jmp .halt
%ifdef SELECT97
msg db 'AXIOM 97: BOOT REFUSED',0
%elifdef SELECT96
msg db 'AXIOM 96: BOOT REFUSED',0
%elifdef SELECT95
msg db 'AXIOM 95: BOOT REFUSED',0
%elifdef SELECT94
msg db 'AXIOM 94: BOOT REFUSED',0
%elifdef BRAKE93
msg db 'AXIOM 93: BOOT REFUSED',0
%elifdef WITNESS92
msg db 'AXIOM 92: BOOT REFUSED',0
%elifdef PREVIEW90
msg db 'AXIOM 90: BOOT REFUSED',0
%elifdef ADVICE89
msg db 'AXIOM 89: BOOT REFUSED',0
%elifdef CRITICAL88
msg db 'AXIOM 88: BOOT REFUSED',0
%elifdef RETURN86
msg db 'AXIOM 86: BOOT REFUSED',0
%else
msg db 'AXIOM 85: BOOT REFUSED',0
%endif
%include "x64/check85.inc"
times 510-($-$$) db 0
dw 0xaa55
