; Boot never grants a worker. One shift per disposable pair.
; 23c boot status, 23d completed sector writes this boot, 23e drill park,
; 23f explicit AB remainder. No disk record supplies activation state.
open82:
    xor edi,edi
    xor esi,esi
%ifdef CUT82
    mov esi,CUT82
%endif
    call 0x12000
    mov [0x10023c],al
    test eax,eax
    jz fail82
%ifdef SET83
    cmp eax,6
    je known83
    mov esi,held83
    cmp eax,7
    je seal82
%ifdef REVIEWER83
    cmp eax,5
    je offer83
    jmp fail82
%endif
%endif
    mov esi,idle77
    cmp eax,1
    je notice77
    cmp eax,3
    je finished82
    mov esi,doubt82
    cmp eax,4
    je seal82
    ; Restore only the printable input for inspection, not an edit buffer.
    mov edi,TEXT80
    mov esi,ROW80
    mov ecx,5
.header:
    lodsb
    add al,'0'
    stosb
    loop .header
    mov esi,SLOT80
    movzx ecx,byte [SIZE80]
.event:
    mov al,[rsi]
    add al,'0'
    stosb
    movzx eax,byte [rsi+1]
    mov dl,10
    div dl
    mov dh,ah
    add al,'0'
    stosb
    mov al,dh
    add al,'0'
    stosb
    mov al,[rsi+2]
    add al,'0'
    stosb
    add esi,8
    loop .event
locked82:
    mov esi,locktext82
    jmp notice77

review82:
    cmp byte [0x10023f],0
    jne locked82
    cmp byte [0x1002b9],0
    je .plain
    cmp byte [ACTIVE77],1
    jne .missing
    movzx eax,byte [ROW80]
    dec eax
    shl eax,2
    movzx edx,byte [ROW80+1]
    lea eax,[rax+rdx-1]
    shl eax,3
    movzx edx,byte [ROW80+2]
    lea eax,[rax+rdx-1]
    shl eax,3
    movzx edx,byte [ROW80+3]
    lea eax,[rax+rdx-1]
    cmp byte [TABLE77+rax],1
    jne .missing
    jmp .ask
.plain:
    cmp byte [ACTIVE77],0
    jne .missing
.ask:
    mov byte [MODE77],7
    mov esi,resume82
    jmp screen77
.missing:
    mov esi,again82
    jmp notice77
manual82:
    mov byte [MODE77],8
    mov esi,manualask82
    jmp screen77
confirm82:
    cmp al,21
    jne locked82
    mov edi,3
    cmp byte [MODE77],7
    je .check
    inc edi
    mov byte [ACTIVE77],0
    xor eax,eax
    mov ecx,256
    mov edi,TABLE77
    rep stosq
    mov edi,4
.check:
    call 0x12000
    test eax,eax
    jz fail82
%ifdef PAUSE94
    ; Never take Space buffered during a slow rescan as the next grant.
    call 0x13800
    mov byte [PAUSED94],0
%endif
    dec eax
    mov [CURRENT],al
    mov byte [MODE77],5
    mov esi,approved82
    jmp screen77

; Drain before publishing the prompt. Do not swallow a fresh response.
drain82:
    in al,0x64
    test al,1
    jz screen77.publish82
    in al,0x60
    cmp al,0x44
    je F10_TARGET
    test al,0x80
    jnz drain82
%ifdef REVIEWER83
    jmp offer83
%endif
    cmp byte [MODE77],1
    jne locked82
    mov esi,cancel77
    jmp notice77

finished82:
%ifdef MENU96
    call 0x13800
    cmp byte [LEAVE96],0
    jne park96
%endif
    mov esi,complete82
seal82:
%ifdef MENU96
    ; Refusal, timeout and other unresolved states take precedence.
    mov byte [LEAVE96],0
%endif
%ifdef RUN95
    mov word [LATCH95],0
    mov byte [LEFT95],0
%endif
    mov byte [MODE77],6
    jmp screen77
fail82:
%ifdef BRAKE93
    mov r8d,[0x100234]
    mov r9b,[0x10023d]
    mov r10b,[0x10035c]
%endif
    ; No tentative prefix can reach the console on a failed write or check.
    xor eax,eax
    mov edi,0x100210
    mov ecx,(0x101000-0x100210)/8
    rep stosq
%ifdef BRAKE93
    mov [0x100234],r8d
    mov [0x10023d],r9b
    mov [0x10035c],r10b
%endif
    mov esi,refuse82
    jmp seal82
badge82:
%ifdef SET83
    mov edi,0xb8000+1760
    mov esi,setname83
    call paint77
    mov esi,0x114000
    call paint77
%ifdef REPAIR84
    cmp byte [0x100390],0
    je .no_partial
    mov esi,partial84
    call paint77
    mov al,[0x100390]
    add al,'0'
    mov ah,0x0e
    stosw
    mov esi,of84
    call paint77
.no_partial:
%endif
    mov edi,0xb8000+1440
    mov esi,local83
    jmp paint77
%endif
    mov edi,0xb8000+1440
    mov esi,media82
    cmp byte [0x10023f],0
    jne .manual
    cmp byte [0x10023c],2
    jne .draw
    mov esi,restarted82
    jmp .draw
.manual:
    mov esi,manualtext82
.draw:
    jmp paint77
locktext82 db 'LOCKED. Inspect only. R reviews resume. F4 reviews manual AB.',0
again82 db 'Revalidate the requested order first, or use F4 for manual AB.',0
resume82 db 'Resume this checked order? Y confirms. Esc stays locked.',0
manualask82 db 'AB remainder may delay review. Y restores AB. Esc stays locked.',0
approved82 db 'Resume confirmed. Space grants one remaining report.',0
complete82 db 'Complete journal. Inspection only. F10 stops.',0
doubt82 db 'UNCERTAIN grant. No retry. Inspection only. F10 stops.',0
refuse82 db 'MEDIA REFUSED. No release or retry. F10 stops.',0
failed82 db 'Worker stopped. Intent unresolved. No retry. F10 stops.',0
budget82 db 'Budget exhausted. No new intent or grant. F10 stops.',0
media82 db 'Single disposable pair   /   No delivery',0
restarted82 db 'Restarted   /   Completed grants retained   /   No delivery',0
manualtext82 db 'Manual AB remainder   /   Timings may change   /   No delivery',0
%ifdef SET83
known83:
    mov esi,recorded83
    jmp seal82
%ifdef REPAIR84
recorded83 db 'Sealed copies. Inspection only. F10 stops.',0
held83 db 'HOLD. No eligible partial review. F10 stops.',0
partial84 db '   At boot: ',0
of84 db '/4   Interrupted or restored: history unknown.',0
%else
%ifdef COMPARE98
recorded83 db 'Already accepted. C compares sealed shifts. F10 stops.',0
%else
recorded83 db 'Already accepted. No further work. F10 stops.',0
%endif
held83 db 'HOLD. Incomplete work or acceptance. F10 stops.',0
%endif
setname83 db 'Set: ',0
local83 db 'One synthetic shift   /   No delivery',0
%ifdef REVIEWER83
offer83:
    mov byte [MODE77],4
    mov esi,ready83
    jmp screen77
%ifdef COMPARE98
%include "x64/compare98.inc"
%endif
keyboard83:
    cmp byte [MODE77],6
%ifdef COMPARE98
    je compare98
%else
    je screen77.wait
%endif
    cmp byte [MODE77],9
    je .answer
    cmp al,19
    jne screen77.wait
    mov byte [MODE77],9
    mov esi,ask83
    jmp screen77
.answer:
    cmp al,21
    jne offer83
%ifdef REPAIR84
    mov edi,6
%else
    mov edi,5
%endif
    call 0x12000
    test eax,eax
    jz fail82
    mov esi,accepted83
    jmp seal82
%ifdef REPAIR84
ready83 db 'Partial review. R inspects repair. F10 stops.',0
ask83 db 'Fill missing sectors only? Y confirms. Esc cancels.',0
accepted83 db 'Copies reconciled. No new event. F10 stops.',0
%else
ready83 db 'Verified shift. R reviews local acceptance. F10 stops.',0
ask83 db 'Accept this complete set locally? Y confirms. Esc cancels.',0
accepted83 db 'Accepted locally. No delivery. F10 stops.',0
%endif
%endif
%endif
