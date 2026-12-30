; Supervisor-only volatile state. No task or journal grants a run.
; 35e: pending P; 35f: displayed offer; 360: unspent; 361: debits this boot.
key95:
    call 0x13800
    cmp al,25                         ; explicit or queued pause wins
    je pause94
    cmp byte [LATCH95],0
    jne pause94
    mov dl,[OFFER95]
    mov byte [OFFER95],0
    test dl,dl
    jnz .answer
    cmp al,57                         ; default single grant
    je grant80
    cmp al,48                         ; B
    jne .idle
    mov dl,[SIZE80]
    sub dl,[UNIT80]
    cmp dl,3
    jb .idle
    je .offer
    mov dl,4
.offer:
    mov [OFFER95],dl
    mov esi,three95
    cmp dl,3
    je screen77
    mov esi,four95
    jmp screen77
.answer:
    cmp al,21                         ; Y at a separate prompt
    jne .idle
    mov [LEFT95],dl
    jmp debit95
.idle:
    mov esi,step80
    jmp screen77

; After repainting the released prefix, the only route back to a
; grouped grant. Never consume typeahead as a second confirmation.
next95:
    cmp byte [LEFT95],0
    je screen77.wait
debit95:
    cmp byte [STATE80],1
    jne fail82
    mov al,[UNIT80]
    test al,al
    jz fail82
    cmp al,[TRIES80]
    jne fail82
    cmp al,[SIZE80]
    jae fail82
    mov dl,[SIZE80]
    sub dl,al
    mov al,[LEFT95]
    cmp al,dl
    ja fail82
    dec al
    cmp al,3
    ja fail82
    ; Read-only agreement with the working pair, review pair, reservation
    ; and current job. Respect an already selected manual continuation.
    mov edi,3
    cmp byte [0x10023f],0
    jne .manual
    cmp byte [0x1002b9],0
    je .check
    cmp byte [ACTIVE77],1
    jne fail82
    jmp .check
.manual:
    cmp byte [ACTIVE77],0
    jne fail82
    inc edi
.check:
    call 0x12000
    dec eax
    cmp eax,1
    ja fail82
    cmp al,[CURRENT]
    jne fail82
    call 0x13800
    cmp byte [LATCH95],0
    jne pause94
    dec byte [LEFT95]                 ; point of authorization, before op 1
    inc byte [DEBITS95]               ; observation only, never a credit
    jmp grant80.clear

three95 db 'Run 3 more reports? Y starts. Esc cancels. P pauses. F10 stops.',0
four95 db 'Run 4 more reports? Y starts. Esc cancels. P pauses. F10 stops.',0
running95 db 'Running authorized reports. P pauses after this report. F10 stops.',0
