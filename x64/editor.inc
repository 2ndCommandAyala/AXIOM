; All commands come through the make/break gate in listen43.
key45:
%ifdef FLOW_LAB
    cmp byte [0x118000],0
    jne key48
%endif
    cmp al,1                     ; Escape
    je cancel45
    cmp byte [EDIT45],1
    je type45
    cmp byte [EDIT45],2
    je save45
    test byte [DONE44],1
    jnz .pending
%ifdef FLOW_LAB
    cmp al,0x18                 ; O
    je begin48
%endif
%ifdef ROUTE_LAB
    cmp al,0x3c                 ; F2 only at an idle ledger prompt
    je enter53
%endif
    cmp byte [DONE44],MAX45
    jae listen43
%ifdef LEDGER_LAB
    movzx edx,byte [PC49]
    cmp edx,[DONE44]
    jne listen43
%endif
    cmp al,0x31                  ; N
    jne listen43
    call clear43
    mov byte [EDIT45],1
    mov esi,start45
    jmp draw45
.pending:
    ; Never interpret Enter as run. G is distinct from editing and saving.
    cmp al,0x1c
    je cancel45
    cmp al,0x22                  ; G
    jne command45
    mov al,0x1c
    jmp command45

type45:
    cmp al,0x1c                  ; Enter -> review
    je review45
    movzx edi,byte [LEN45]
    cmp al,0x0e
    je .erase
    cmp edi,WIDTH45
    jae invalid45
    cmp al,0x39
    jne .digit
    mov al,' '
    jmp .store
.digit:
    sub al,2
    cmp al,9
    ja invalid45
    movzx eax,al
    mov al,[digits45+rax]
.store:
    mov [LINE45+rdi],al
    inc byte [LEN45]
    jmp .render
.erase:
    test edi,edi
    jz listen43
    mov byte [LINE45+rdi-1],0
    dec byte [LEN45]
.render:
    mov esi,start45
    jmp draw45

review45:
    cmp byte [LEN45],WIDTH45
    jne invalid45
    mov esi,LINE45
    call parse45
    jc invalid45
    call unused45
    jc duplicate45
    mov byte [EDIT45],2
    mov esi,confirm45
draw45:
    push rsi
    call clear43
    mov edi,AT(9)
    mov esi,LINE45
    mov ah,0x0f
    call text43
    cmp byte [EDIT45],1
    jne .header
    mov ax,0x0b5f
    stosw
.header:
    mov edi,AT(6)
    pop rsi
    mov ah,0x0e
    call text43
    jmp listen43

save45:
    cmp al,0x1f                  ; S only
    jne cancel45
    call write45
cancel45:
%ifdef FLOW_LAB
    cmp byte [0x118000],0
    jne cancel48
%endif
    call clear_line45
    cmp byte [MODE],BLOCKED
    je redraw43
    jmp arrival43_mode

clear_line45:
    mov word [EDIT45],0
    xor eax,eax
    mov edi,LINE45
    mov ecx,4
    rep stosq
    ret

invalid45:
    mov esi,bad45
    jmp refused45
duplicate45:
    mov esi,dup45
refused45:
    push rsi
    call clear_line45
    call clear43
    pop rsi
    mov edi,AT(6)
    mov ah,0x0c
    call text43
    jmp listen43

; Called only with a pending input. Keep a failure lockout across all
; subsequent operations in this boot. Otherwise consume authorization.
outcome45:
    call write45
    mov ebp,[TEMP]
    call clear43
    mov [OUTPUT],ebp
    cmp byte [MODE],BLOCKED
    je .show
    mov byte [MODE],0
.show:
    call display_mode
    call report44
    mov byte [READY_OUTPUT],1
    jmp listen43

report44:
%ifdef LEDGER_LAB
    call hint49
%endif
    mov edi,AT(9)
    mov esi,empty45
    cmp dword [DONE44],0
    je .paint
    mov esi,waiting45
    test byte [DONE44],1
    jnz .paint
    mov esi,completed45
    cmp dword [DONE44],MAX45
    jne .paint
    mov esi,full45
.paint:
    mov ah,0x0b
    call text43
    cmp dword [DONE44],0
    je .count
    call last45
    add esi,FIELD45
    mov edi,AT(11)
    mov ecx,WIDTH45
    mov ah,0x0f
.echo:
    lodsb
    stosw
    loop .echo
    test byte [DONE44],1
    jnz .count
    call last45
    movzx ebp,byte [rsi+12]
    mov al,[rsi+13]
    mov esi,arrival45
    test al,al
    jz .order
    mov esi,verified45
    cmp al,1
    je .order
    mov esi,bound45
.order:
    mov edi,AT(13)
    mov ah,0x0a
    call text43
    lea esi,[rbp*4+TABLE]
    mov ecx,4
.print:
    lodsb
    add al,'1'
    mov ah,0x0f
    stosw
    add edi,2
    loop .print
.count:
    mov edi,AT(15)
    mov esi,count45
    mov ah,7
    call text43
    mov eax,[DONE44]
    shr eax,1
    call number43
    mov esi,clean45
    cmp byte [DIRTY45],0
    je .status
    mov esi,torn45
.status:
    mov ah,7
    jmp text43

digits45 db '1234567890'
start45 db 'NEW   /   Enter reviews. Backspace edits. Esc cancels.',0
confirm45 db 'REVIEW   /   S saves only. Any other key cancels.',0
bad45 db 'INVALID   /   Nothing saved. N starts a new entry.',0
dup45 db 'ID ALREADY USED   /   Nothing saved. N starts a new entry.',0
empty45 db 'PAUSED   /   No queue. Press N to enter work.',0
waiting45 db 'PENDING   /   Saved. Waiting for G. No automatic run.',0
completed45 db 'COMPLETED   /   Last saved queue. N starts a new entry.',0
full45 db 'FULL   /   Last saved queue. No further writes.',0
arrival45 db 'Result: arrival order     ',0
verified45 db 'Result: checked order     ',0
bound45 db 'Result: timing fallback   ',0
count45 db 'Finished: ',0
clean45 db ' of 8',0
torn45 db ' of 8. Unconfirmed tail ignored. Next save replaces it.',0
