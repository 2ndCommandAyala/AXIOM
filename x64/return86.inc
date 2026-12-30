; Only the supervisor's idle keyboard loop enters this path. No return
; to the old role: F9 ends it even when a confirmation was pending.
; No sector write, firmware service or task launch on this path.
%ifdef REVIEWER83
keys86 db 'R review   Y confirm   Esc cancel   F9 menu   F10 stop',0
%elifdef ADVICE89
keys86 db 'D new  W learned  G direct  R resume  F4 manual AB  F9 menu  F10 stop',0
%else
keys86 db 'D new   V first   W second   R resume   F4 manual AB   F9 menu   F10 stop',0
%endif
%ifdef MENU96
%include "x64/leave96.inc"
%endif
keyboard86:
    cmp al,0x44
    je F10_TARGET
%ifdef BRAKE93
    cmp al,0x43
    je return86
%ifdef MENU96
    cmp byte [LEAVE96],0
    jne parkKey96
%endif
%ifdef PAUSE94
    cmp byte [PAUSED94],1
    je pausedKey94
%endif
    ; Let digits through for multi-key text. No digit grants work.
    cmp al,2
    jb .control
    cmp al,11
    jbe screen77.continue86
.control:
    call 0x13800
%ifdef MENU96
    ; An ambiguous Enter/F9 chord cannot start a new shift.
    cmp byte [MODE77],3
    jne .ok96
    cmp byte [LEAVE96],0
    jne F10_TARGET
.ok96:
%endif
    jmp screen77.continue86
%else
    cmp al,0x43
    jne screen77.continue86
%endif
return86:
    cli
    cld
    call revoke_user
    xor eax,eax
    mov edi,0x100000
    mov ecx,512
    rep stosq
    mov edi,0x114000
    mov ecx,3*512
    rep stosq
    mov edi,0xb8000
    mov ax,0x0720
    mov ecx,2000
    rep stosw
    call .raw
    cmp al,0xc3                 ; F9 up, no intervening make
    jne .halt
    mov edi,0xb8000+800
    mov esi,.detail
    call paint77
    in al,0x64
    test al,1
    jnz .halt
    mov edi,0xb8000+480
    mov esi,.question
    call paint77
    call .raw
    cmp al,0x42                 ; fresh F8, then release
    jne .halt
    call .raw
    cmp al,0xc2
    jne .halt
    in al,0x64
    test al,1
    jnz .halt
    ; QEMU pc reset control. Never fall back into the old role.
    mov dx,0xcf9
    mov al,2
    out dx,al
    mov al,6
    out dx,al
    jmp .halt
.raw:
    in al,0x64
    test al,1
    jz .raw
    in al,0x60
    ret
.halt:
    cli
    mov edi,0xb8000+480
    mov ax,0x0720
    mov ecx,160
    rep stosw
    mov edi,0xb8000+480
    mov esi,stopped77
    call paint77
.park:
    hlt
    jmp .park
.detail db 'Role ended. Unsaved choices discarded. Esc, F10 or any other key halts.',0
.question db 'Return to boot menu? Press and release F8 to restart.',0

; A locked journal reconstructs a printable copy of the submitted input.
; Separate that copy from the editing area before the status is published.
; Subsequent redraws read only the display copy (48 bytes below TABLE77).
render86:
    call show78
    cmp byte [0x10023c],2
    jne .done
    cmp byte [0x100240],0
    je .display
    mov esi,0x100240
    mov edi,0x1003a0
    mov ecx,6
    rep movsq
    mov edi,0x100240
    mov ecx,6
    xor eax,eax
    rep stosq
.display:
    mov esi,0x1003a0
    mov edi,0xb8000+2240+14
    jmp paint77
.done:
    ret
