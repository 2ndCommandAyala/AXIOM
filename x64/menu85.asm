; One explicit role per cold boot. Disk offsets and destination ranges
; are loader constants. No stream, saved policy, clock or host selection.
bits 16
org 0x6000
    mov ax,3
    int 0x10
    mov ax,0x0100
    mov cx,0x2000
    int 0x10
    cli
    xor ax,ax
    mov ds,ax
    cld
    mov ax,0xb800
    mov es,ax
    xor di,di
    mov ax,0x1720
    mov cx,2000
    rep stosw
    mov di,2*160+8
    mov si,title85
    call paint
    mov di,4*160+8
    mov si,one85
    call paint
    mov di,6*160+8
    mov si,two85
    call paint
    mov di,8*160+8
    mov si,three85
    call paint
    mov di,11*160+8
    mov si,limits85
    call paint
    mov di,13*160+8
    mov si,keys85
    call paint
menu:
    mov byte [role],0xff
    call drain
    mov si,ready85
    call status
.pick:
    call down
    cmp al,2
    jb cancel
    cmp al,4
    ja cancel
    call release
    sub al,2
    mov [role],al
    mov si,loading85
    call status
    ; Reading only the chosen fixed slot. A failed read never falls back.
    mov al,[role]
    cmp al,2
    ja refused
    mov bl,al
    shl al,1
    inc al
    mov [cylinder],al
    xor bh,bh
    imul bx,bx,12
    lea bp,[checks+bx]
    mov ch,[cylinder]
    mov cl,3
    xor dx,dx
    xor ax,ax
    mov es,ax
    mov bx,0x8000
    call span
    mov ch,[cylinder]
    mov cl,1
    mov dx,0x0100
    mov ax,0x1000
    mov es,ax
    xor bx,bx
    call span
    mov ch,[cylinder]
    inc ch
    mov cl,1
    xor dx,dx
    mov ax,0x1200
    mov es,ax
    xor bx,bx
    call span
    mov ax,0xb800
    mov es,ax
    ; Discard BIOS key-buffer input during the reads. Never hand a
    ; confirmation from before the checked slot to the selected guest.
    call drain
    test bl,bl
    jnz cancel
    movzx bx,byte [role]
    cmp bx,2
    ja refused
    shl bx,1
    mov si,[asks+bx]
    call status
    call down
    cmp al,0x15
    jne cancel
    call release
    call drain
    test bl,bl
    jnz cancel
    cli
    xor ax,ax
    mov ds,ax
    mov es,ax
    mov ss,ax
    mov sp,0x7c00
    cld
    jmp 0:0x8000

; Read exactly sixteen sectors without crossing a track or DMA boundary.
span:
    push bp
    push es
    push bx
    mov ax,0x0210
    sti
    int 0x13
    cli
    pop di
    pop es
    pop bp
    jc refused
    xor ax,ax
    mov ds,ax
    cld
    mov cx,8192
    call crc85
    cmp eax,[bp]
    jne refused
    add bp,4
    ret
%include "x64/check85.inc"

; Ignore break codes between complete strokes. Any make between a
; matching make/break pair cancels. A held key is not a second choice.
down:
    call raw
    test al,0x80
    jnz down
    ret
release:
    mov ah,al
    or ah,0x80
    call raw
    cmp al,ah
    jne cancel
    and al,0x7f
    ret
raw:
    in al,0x64
    test al,1
    jz raw
    in al,0x60
    cmp al,0x44
    je stopped
    ret
drain:
    xor bx,bx
    mov ax,[0x41a]
    cmp ax,[0x41c]
    je .port
    ; Empty the BIOS queue and preserve F10 as a hard stop.
    mov bl,1
.bios:
    mov ah,1
    int 0x16
    jz .port
    xor ah,ah
    int 0x16
    cmp ah,0x44
    je stopped
    jmp .bios
.port:
    in al,0x64
    test al,1
    jz .done
    call raw
    test al,0x80
    jnz .port
    mov bl,1
    jmp .port
.done:
    ret
cancel:
    mov sp,0x7c00
    mov byte [role],0xff
    call drain
    mov si,cancel85
    call status
    jmp menu.pick
refused:
    mov si,refused85
    jmp terminal
stopped:
    mov si,stop85
terminal:
    cli
    mov ax,0xb800
    mov es,ax
    call status
.halt:
    hlt
    jmp .halt
status:
    mov di,16*160+8
    mov ax,0x1720
    mov cx,75
    rep stosw
    mov di,16*160+8
paint:
    mov ah,0x1f
.next:
    lodsb
    test al,al
    jz .end
    stosw
    jmp .next
.end:
    ret

%ifdef SELECT96
title85   db 'AXIOM   /   CHOOSE ONE ROLE                         SEED 96',0
%elifdef SELECT95
title85   db 'AXIOM   /   CHOOSE ONE ROLE                         SEED 95',0
%elifdef SELECT94
title85   db 'AXIOM   /   CHOOSE ONE ROLE                         SEED 94',0
%elifdef BRAKE93
title85   db 'AXIOM   /   CHOOSE ONE ROLE                         SEED 93',0
%elifdef WITNESS92
title85   db 'AXIOM   /   CHOOSE ONE ROLE                         SEED 92',0
%elifdef PREVIEW90
title85   db 'AXIOM   /   CHOOSE ONE ROLE                         SEED 90',0
%elifdef ADVICE89
title85   db 'AXIOM   /   CHOOSE ONE ROLE                         SEED 89',0
%elifdef CRITICAL88
title85   db 'AXIOM   /   CHOOSE ONE ROLE                         SEED 88',0
%elifdef RETURN86
title85   db 'AXIOM   /   CHOOSE ONE ROLE                         SEED 86',0
%else
title85   db 'AXIOM   /   CHOOSE ONE ROLE                         SEED 85',0
%endif
one85     db '1   Dispatch     Run a checked shift. Cannot accept it.',0
two85     db '2   Review       Inspect a finished shift. Cannot dispatch.',0
three85   db '3   Recovery     Fill missing review sectors. No new acceptance.',0
limits85  db 'One role until restart. Role choice grants no work or approval.',0
keys85    db '1 / 2 / 3   Choose      Esc   Cancel      F10   Stop',0
ready85   db 'No role selected. Waiting for a local choice.',0
loading85 db 'Checking selected role...',0
asks dw ask1,ask2,ask3
ask1 db 'Start DISPATCH? Y confirms. Esc cancels.',0
ask2 db 'Start REVIEW? Y confirms. Esc cancels.',0
ask3 db 'Start RECOVERY? Y confirms. Esc cancels.',0
cancel85 db 'Cancelled. No role selected. Choose 1, 2 or 3.',0
stop85 db 'STOPPED. Restart required.',0
refused85 db 'ROLE REFUSED. Read or integrity check failed. Restart required.',0
role db 0xff
cylinder db 0
%ifdef SELECT96
checks: incbin 'build/slots96.dat'
%elifdef SELECT95
checks: incbin 'build/slots95.dat'
%elifdef SELECT94
checks: incbin 'build/slots94.dat'
%elifdef BRAKE93
checks: incbin 'build/slots93.dat'
%elifdef WITNESS92
checks: incbin 'build/slots92.dat'
%elifdef PREVIEW90
checks: incbin 'build/slots90.dat'
%elifdef ADVICE89
checks: incbin 'build/slots89.dat'
%elifdef CRITICAL88
checks: incbin 'build/slots88.dat'
%elifdef RETURN86
checks: incbin 'build/slots86.dat'
%else
checks: incbin 'build/slots85.dat'
%endif
times 4096-($-$$) db 0
