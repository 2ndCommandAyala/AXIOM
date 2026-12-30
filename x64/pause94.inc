; Supervisor only. P is a checkpoint between grants, not a timer
; interrupt. A paused session can never fall through to ordinary input.
pause94:
%ifdef MENU96
    cmp byte [LEAVE96],0
    jne park96
%endif
%ifdef RUN95
    mov byte [MODE77],0
    mov word [LATCH95],0
    mov byte [LEFT95],0
%endif
    cmp byte [STATE80],1
    jne fail82
    cmp byte [UNIT80],0
    je fail82
    mov al,[UNIT80]
    cmp al,[TRIES80]
    jne fail82
    cmp al,[SIZE80]
    jae fail82
    mov byte [PAUSED94],1
    ; The task returned through revoke_user. Never touch LOG80 here:
    ; preview logs alias that area only on a fresh COMPLETE boot.
    xor eax,eax
    mov byte [CURRENT],0xff
    mov dword [INPUT],eax
    mov dword [ACTIVE77],eax       ; active, checked source and origin
    mov edi,P90
    mov ecx,(PENDING77+1024-P90)/8
    rep stosq
    call 0x13800
    mov esi,paused94
    jmp notice77

; keyboard86 already gave priority to F10. Also drain the numeric keys
; excluded from the editor's control-key path. No text entry while paused.
pausedKey94:
    call 0x13800
    cmp al,1                       ; Esc withdraws even a staged choice
    je pause94
    cmp al,25                      ; P again stays paused
    je pause94
    cmp byte [MODE77],0
    jne .choice
    cmp al,0x3e
    je manual82
    cmp byte [0x10023f],0          ; already directed AB; do not switch back
    jne screen77.wait
    cmp al,19
    je review82
    cmp al,17                      ; W: re-propose only if the shift asked
    jne screen77.wait
    cmp byte [ACTIVE77],0
    jne screen77.wait
    cmp byte [0x1002b9],1
    jne screen77.wait
    call recheck94
    mov edi,16
    jmp screen77.propose
.choice:
    cmp al,21
    jne pause94
    cmp byte [MODE77],1
    jne .resume
    cmp byte [CHECKED89],16
    jne pause94
    call recheck94
    mov al,21
    jmp screen77.review
.resume:
    cmp byte [MODE77],7
    je confirm82
    cmp byte [MODE77],8
    je confirm82
    jmp pause94

; Same read-only decision as R/Y: re-read work, review, reservation
; and require an exact match to the existing supervisor state.
recheck94:
    mov edi,3
    call 0x12000
    test eax,eax
    jz fail82
    call 0x13800
    ret

; Preserve the visible prefix and the original decision banner.
; Always distinguish a manual remainder from the initial proposal.
legends94:
%ifdef MENU96
    cmp byte [LEAVE96],0
    jne parkLegend96
%endif
    cmp byte [PAUSED94],0
    jne .paused
    cmp byte [MODE77],5
    jne .ordinary
    mov esi,runKeys94
    mov edi,0xb8000+1600
    call paint77
    mov esi,one94
    cmp byte [0x10023f],0
    je .line
    mov esi,manual94
    jmp .line
.paused:
    mov esi,pauseKeys94
    cmp byte [0x10023f],0
    jne .manual
    cmp byte [0x1002b9],0
    je .plain
    cmp byte [ACTIVE77],0
    je .keys
.plain:
    mov esi,plainKeys94
    jmp .keys
.manual:
    mov esi,manualKeys94
.keys:
    mov edi,0xb8000+1600
    call paint77
    mov esi,waiting94
.line:
    mov edi,0xb8000+1920
    jmp paint77
.ordinary:
    mov edi,0xb8000+1600
    call paint77
    mov esi,controls77
    jmp .line
paused94 db 'PAUSED. Progress kept. No active policy or grant.',0
%ifdef RUN95
waiting94 db 'Paused. Resume first. Space grants one; B asks for up to four.',0
%else
waiting94 db 'Paused. Wait for each prompt. Only Space after resume runs a report.',0
%endif
pauseKeys94 db 'W recheck  R resume  F4 manual AB  Y confirm  Esc cancel  F9 menu  F10 stop',0
plainKeys94 db 'R resume  F4 manual AB  Y confirm  Esc cancel  F9 menu  F10 stop',0
manualKeys94 db 'F4 manual AB  Y confirm  Esc cancel  F9 menu  F10 stop',0
%ifdef RUN95
runKeys94 db 'Space next   B run (3+ left)   P pause   F9 menu   F10 stop',0
one94 db 'Up to 4 more with B then Y. P pauses at the next verified boundary.',0
%else
runKeys94 db 'Space next   P pause and withdraw policy   F9 menu   F10 stop',0
one94 db 'One grant per Space. Pause only between verified reports.',0
%endif
manual94 db 'Manual AB remainder. First new intent records the switch.',0
