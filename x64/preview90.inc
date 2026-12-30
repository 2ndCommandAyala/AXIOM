; Reopened COMPLETE status only. Pending and accepted shifts never enter.
; One opportunity (P) requires five history bits, a choice and a fresh Y.
; No job request is processed until readiness has been published.
reset90:
    xor eax,eax
    mov edi,P90
    mov ecx,6
    rep stosq
    mov edi,LOG90
    mov ecx,48
    rep stosq
    ret

key90:
    cmp byte [STATE80],2
    jne screen77.wait
    cmp al,0x3e                    ; F4 withdraws even a ready guess
    je cancel90
    cmp byte [PH90],6
    je screen77.wait
    cmp al,1
    je cancel90
    cmp byte [PH90],1
    je .bit
    cmp byte [PH90],2
    je .choose
    cmp byte [PH90],3
    je .confirm
    cmp byte [PH90],4
    je .request
    cmp al,25                      ; P
    jne .manual
    call reset90
    mov byte [PH90],1
    mov esi,bits90
    jmp screen77
.manual:
    cmp al,32                      ; D arms only the demand path
    jne screen77.wait
    call reset90
    jmp ready90
.bit:
    cmp al,11
    je .zero
    cmp al,2
    jne screen77.wait
    mov al,1
    jmp .push
.zero:
    xor al,al
.push:
    shl byte [HIST90],1
    or [HIST90],al
    inc byte [LEN90]
    cmp byte [LEN90],5
    je .select
    mov esi,bits90
    jmp screen77
.select:
    mov byte [PH90],2
    mov esi,policy90
    jmp screen77
.choose:
    cmp al,11
    je .demand
    sub al,1
    cmp al,9
    ja screen77.wait
    jmp .ask
.demand:
    xor al,al
.ask:
    mov [HOW90],al
    mov byte [PH90],3
    mov esi,ask90
    jmp prompt90
.confirm:
    cmp al,21
    jne cancel90
    call fresh90
    cmp byte [HOW90],0
    je ready90
    movzx eax,byte [HIST90]
    mov [INPUT],eax
    mov byte [CURRENT],3
    jmp launch77
.request:
    cmp al,30
    je .a
    cmp al,48
    jne screen77.wait
    mov al,1
    jmp .view
.a:
    xor al,al
.view:
    mov [WANT90],al
    mov [JOB90],al
    mov byte [PATH90],1
    call fresh90
    cmp byte [VALID90],1
    jne .miss
    mov byte [PATH90],3
    mov al,[WANT90]
    cmp al,[GUESS90]
    jne .miss
    call expected90
    cmp eax,[CACHE90]
    jne reject90
    mov byte [PATH90],2
    jmp result90
.miss:
    mov byte [VALID90],0
    mov dword [CACHE90],0
    mov byte [CURRENT],5
    jmp launch77

fresh90:
    mov edi,7
    xor esi,esi
    call 0x12000
    test eax,eax
    jz reject90
    ret

finish90:
    ; One saved frame per possible grant. Control never returns to a task.
    movzx edi,byte [CURRENT]
    sub edi,3
    cmp edi,2
    ja reject90
    shl edi,7
    add edi,LOG90
    cmp qword [rdi],0
    jne reject90
    mov esi,EVENT
    mov ecx,14
    rep movsq
    mov eax,[INPUT]
    stosd
    mov al,[CURRENT]
    stosb
    mov al,[LATE77]
    stosb
    mov ax,[TICK80]
    stosw
    mov eax,[0x100234]
    stosd
    cmp qword [EVENT],32
    jne reject90
    cmp byte [LATE77],0
    jne reject90
    cmp qword [EVENT+40],UTOP
    jne reject90
    cmp byte [CURRENT],3
    jne .summary
    mov rax,[EVENT+56]
    cmp rax,1
    ja reject90
    mov [GUESS90],al
    mov [JOB90],al
    mov byte [CURRENT],4
    jmp launch77
.summary:
    call expected90
    cmp rax,[EVENT+56]
    jne reject90
    cmp byte [CURRENT],5
    je result90
    mov [CACHE90],eax
    mov byte [VALID90],1
    cmp byte [HOW90],9
    jne ready90
    xor byte [CACHE90],1            ; stale result drill
ready90:
    mov byte [PH90],4
    mov esi,readytext90
    jmp prompt90
result90:
    mov [VIEW90],eax
    mov byte [VALID90],0
    mov dword [CACHE90],0
    mov byte [PH90],5
    mov esi,done90
    jmp screen77
cancel90:
    call reset90
    mov esi,back90
    jmp screen77
reject90:
    mov esp,STACK_TOP
    mov qword [CACHE90],0
    mov byte [VALID90],0
    mov byte [PH90],6
    mov esi,held90
    jmp screen77

; Reconstruct independently from verified supervisor slots, in reverse.
; Include all observations. Only open/escalate/recover/update are proposals.
expected90:
    movzx ecx,byte [SIZE80]
    xor eax,eax
    mov dl,[JOB90]
.next:
    dec ecx
    lea esi,[SLOT80+rcx*8]
    cmp [rsi],dl
    jne .skip
    test al,al
    jnz .older
    movzx eax,byte [rsi+1]
    shl eax,24
.older:
    inc al
    cmp byte [rsi+2],2
    jne .action
    add eax,65536
.action:
    movzx ebx,byte [rsi+3]
    bt dword [actions90],ebx
    jnc .skip
    inc ah
.skip:
    test ecx,ecx
    jnz .next
    ret
actions90 dd 0xf0

prompt90:
    ; Discard a release, but never reinterpret queued presses as approval.
    in al,0x64
    test al,1
    jz screen77
    in al,0x60
    cmp al,0x44
    je F10_TARGET
    test al,0x80
    jnz prompt90
    jmp cancel90

display90:
    ; The old header hint occupies row 22, including the gaps between
    ; the hex fields. Erase it before publishing a detail or prompt.
    mov edi,0xb8000+3520
    mov ecx,80
    mov ax,0x0720
    rep stosw
    mov edi,0xb8000+1600
    mov esi,keys90
    call paint77
    mov edi,0xb8000+1920
    mov esi,modes90
    call paint77
    mov edi,0xb8000+2080
    mov esi,fields90
    call paint77
    mov esi,LEN90
    call number80
    mov al,[HIST90]
    call hex90
    mov esi,HOW90
    call number80
    cmp byte [PH90],5
    jne .end
    mov edi,0xb8000+3520
    mov esi,details90
    call paint77
    mov al,[WANT90]
    add al,'A'
    mov ah,0x0e
    stosw
    add edi,2
    mov esi,VIEW90
    mov ecx,4
.loop:
    lodsb
    call hex90
    loop .loop
    movzx eax,byte [PATH90]
    mov esi,[paths90+rax*4-4]
    call paint77
.end:
    ret
hex90:
    movzx edx,al
    shr al,4
    movzx eax,al
    mov al,[digits+rax]
    mov ah,0x0e
    stosw
    and edx,15
    mov al,[digits+rdx]
    stosw
    add edi,2
    ret
keys90 db 'D demand   P prepare   Esc cancel   F4 restore   F9 menu   F10 stop',0
modes90 db '0 demand   1 repeat   2 opposite   3 transitions   4 learned   5-9 drills',0
fields90 db 'History bits / value / mode (hex): ',0
details90 db 'Detail (hex) job reports notices critical last: ',0
bits90 db 'History: enter five bits, oldest first. 0 A / 1 B.',0
policy90 db 'Choose one mode (0-9).',0
ask90 db 'Confirm this mode for one request? Y confirms. Esc cancels.',0
readytext90 db 'Ready. Request A or B.',0
done90 db 'Checked detail. D for demand or P to prepare another.',0
back90 db 'Restored. Demand only. D for a request.',0
held90 db 'Refused. No answer. F4 restores demand only.',0
hit90 db 'hit',0
miss90 db 'miss',0
plain90 db 'demand',0
paths90 dd plain90,hit90,miss90
