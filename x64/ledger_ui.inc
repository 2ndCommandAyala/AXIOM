; No authorization survives a restart. C then Y repairs a single receipt.
prompt49:
    mov esp,STACK_TOP
    mov byte [GATE46],3
    call clear43
    call blank46
    mov edi,AT(6)
    mov esi,short49
    mov ah,0x0e
    call text43
    mov edi,AT(9)
    mov esi,missing49
    call text43
    movzx eax,byte [PC49]
    call number43
    mov edi,AT(11)
    mov esi,observed49
    test byte [PC49],1
    jnz .kind
    mov esi,decision49
.kind:
    mov ah,7
    call text43
    mov edi,AT(15)
    mov esi,action46
    mov ah,0x0b
    call text43
    jmp listen43
repair49:
    cmp byte [GATE46],4
    je .confirm
    cmp al,0x2e
    jne prompt49
    mov byte [GATE46],4
    mov edi,AT(15)
    mov esi,question46
    mov ah,0x0e
    call text43
    jmp listen43
.confirm:
    cmp al,0x15
    jne prompt49
    call recheck46
    jc bad49
    cmp byte [DIRTY45],0
    jne bad49
    call same49
    movzx eax,byte [RC49]
    mov [IDX49],eax
    inc eax
    cmp al,[PC49]
    jne bad49
    call build49
    mov byte [SECOND46],1
    mov byte [CUT49],0
    call store49
    inc byte [RC49]
    mov byte [LOOSE49],0
    call same49
    mov byte [SECOND46],1
    mov byte [REASON46],6
    jmp desk_halt

stopped49:
    mov esi,broken49
    mov ah,0x0f
    call text43
    jmp park

hint49:
    mov edi,AT(18)
    mov ax,0x0720
    mov ecx,75
    rep stosw
    mov edi,AT(18)
    mov esi,TXT(gate43)
    cmp dword [DONE44],0
    je .show
    test byte [DONE44],1
    jnz .show
    cmp byte [DIRTY45],0
    jne .show
    mov esi,typed49
    cmp byte [LOOSE49],0
    jne .show
    mov esi,locked49
    test byte [PC49],1
    jnz .show
    mov eax,[DONE44]
    mov esi,enter49
    cmp al,[PC49]
    jne .show
    mov esi,view49
.show:
    mov ah,0x0e
    jmp text43

open49:
    call same49
    mov esi,LOG49
    mov edi,RAW48
    mov ecx,4
    rep movsq
    mov edi,AT(9)
    mov esi,typed48
    mov ah,7
    call text43
    mov al,[N48]
    mov [LEN48],al
    mov [MIN49],al
    mov edx,[DONE44]
    movzx eax,byte [PC49]
    sub edx,eax
    jz .saved
    cmp edx,1
    je .review
    cmp edx,2
    jne bad49
    sub byte [LEN48],4
    sub byte [MIN49],4
    mov edi,AT(6)
    mov esi,new49
    mov ah,0x0b
    call text43
    mov edi,AT(18)
    mov esi,legend48
    mov ah,7
    call text43
    mov edi,AT(21)
    mov esi,savekey49
    mov ah,0x0b
    call text43
    jmp echo48
.review:
    mov byte [FLOW48],5
    call echo48
    mov edi,AT(6)
    mov esi,saved49
    mov ah,0x0e
    call text43
    mov edi,AT(18)
    mov esi,legend48
    mov ah,7
    call text43
    mov edi,AT(21)
%ifdef DUE_LAB
    jmp open54
%endif
    mov esi,vkey49
    mov ah,0x0b
    call text43
    jmp listen43
.saved:
    mov byte [FLOW48],3
    call echo48
    call arrange49
    mov esi,ACT49
    mov edi,FINAL48
    movzx ecx,byte [N48]
.copy:
    lodsb
    stosb
    cmp al,'3'
    jb .skip
    inc dword [NOTICES48]
.skip:
    loop .copy
    jmp paint49
resume49:
%ifdef DUE_LAB
    jmp key54
%endif
    cmp al,0x2f
    je verify48
    jmp listen43

short49 db 'RECOVERY ONLY   /   The outcome history is missing a receipt.',0
missing49 db 'Missing receipt for local record ',0
observed49 db 'Saved observations. No decision will run during repair.',0
decision49 db 'Saved decisions. Repair will not create another proposal.',0
broken49 db 'Invalid or changed outcome history. Do not resume.',0
typed49 db 'Unconfirmed outcome tail. O reviews the last confirmed state.',0
enter49 db 'O enters four outcomes. Save and review before starting a new queue.',0
locked49 db 'Observations saved. O reopens review. Nothing runs automatically.',0
view49 db 'O views the recorded decisions without running the checks again.',0
new49 db 'OUTCOMES   /   Add four digits for this round in original job order 1234.',0
savekey49 db 'S saves observations only. Backspace edits new digits. Esc cancels.',0
saved49 db 'SAVED   /   Observations on both disks. Decision pending.',0
vkey49 db 'V runs both checks and saves the decision. Esc leaves it pending.',0
