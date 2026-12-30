; F9 sampled inside a grant is a request, never a reset. No F8 here
; can commit anything. A fresh idle F9/release goes through return86,
; clears the role and requires a distinct F8 press and release.
%define LEAVE96 0x100362
park96:
    mov al,[0x1002a4]            ; verified units = launched positions
    test al,al
    jz fail82
    cmp al,[0x1002a5]
    jne fail82
    cmp al,[0x1002a2]
    ja fail82
    cmp byte [0x10035c],0        ; never leave an issued command
    jne fail82
    mov byte [MODE77],0
    mov byte [PAUSED94],1
    mov word [LATCH95],0
    mov byte [LEFT95],0
    mov byte [CURRENT],0xff
    xor eax,eax
    mov dword [INPUT],eax
    mov dword [ACTIVE77],eax
    mov edi,0x1003d0
    mov ecx,(PENDING77+1024-0x1003d0)/8
    rep stosq                       ; not the retained task history
    call 0x13800                    ; F10 wins even during revocation
    mov esi,parkText96
    jmp screen77

parkKey96:
    call 0x13800
    cmp al,1
    jne screen77.wait
    mov byte [LEAVE96],0
    cmp byte [0x1002a0],2
    jne pause94
    mov byte [PAUSED94],0
    jmp finished82

parkLegend96:
    mov edi,0xb8000+1600
    mov esi,parkKeys96
    call paint77
    mov edi,0xb8000+1920
    mov esi,parkInfo96
    jmp paint77
parkText96 db 'MENU REQUESTED. Work saved. No active policy or grant.',0
parkKeys96 db 'F9 again ends role   Esc cancels menu only   F10 stop',0
parkInfo96 db 'Wait for the next prompt before F8. No automatic resume.',0
