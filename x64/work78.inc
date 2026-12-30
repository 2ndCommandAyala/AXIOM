; Supervisor scratch outside both the learned and pending policy.
%define LEN78 0x100230
%define TICK78 0x100232
%define ARMS78 0x100234
%define DIG78 0x100240
%define TEXT78 0x100250
%define DONE78 0x100260       ; two counts of validated blocks
%define FIN78 0x100262        ; completion positions, zero = unfinished
%define SUM78 0x100264
%define STATE78 0x10026c      ; 1 = incomplete, 2 = both completed
%define TRIES78 0x10026d
%define UNITS78 0x10026e
%define WHY78 0x10026f
%define BASE78 0x100270
%define PAIR78 0x100280       ; retained submission, unlike edit buffer
%define LOG78 0x100c00        ; ten supervisor records of 96 bytes

; Ring 3, one bounded sum of squared readings. EDI carries the synthetic
; starting value in its low word and a laboratory condition in its high word.
work78:
    mov edx,edi
    shr edx,16
    cmp edx,4
    je .fault
    cmp edx,5
    je .hold
    movzx edi,di
    mov ecx,64
    xor eax,eax
.loop:
    mov esi,edi
    imul esi,esi
    add eax,esi
    inc edi
    loop .loop
    cmp edx,3
    jne .ok
    inc eax
.ok:
    int 32
.fault:
    ud2
.hold:
    jmp .hold
endwork78:

latch78:
    ; Latch channel 0 before masking it. Counter is not a completion proof.
    xor eax,eax
    out 0x43,al
    in al,0x40
    mov ah,al
    in al,0x40
    xchg ah,al
    mov dx,BUDGET
    sub dx,ax
    mov [TICK78],dx
    ret

begin78:
    xor eax,eax
    mov [LEN78],al
    mov edi,DIG78
    mov ecx,4
    rep stosq
    mov byte [MODE77],3
.edit:
    mov esi,enter78
    jmp screen77

digit78:
    cmp al,1
    je .cancel
    cmp al,0x1c
    je .submit
    sub al,2
    cmp al,9
    ja .bad
    inc al
    cmp al,10
    jne .store
    xor eax,eax
.store:
    movzx edx,byte [LEN78]
    cmp edx,10
    jae .bad
    cmp al,[bounds78+rdx]
    ja .bad
    cmp dl,4
    jae .save
    test al,al
    jz .bad
.save:
    mov [DIG78+rdx],al
    add al,'0'
    mov [TEXT78+rdx],al
    inc byte [LEN78]
    jmp begin78.edit
.bad:
    mov esi,invalid78
    jmp notice77
.cancel:
    mov esi,cancel77
    jmp notice77
.submit:
    cmp byte [LEN78],10
    jne .bad
    ; Index ((a-1)*4 + b-1)*64 + (da-1)*8 + db-1.
    xor edx,edx
    xor ecx,ecx
.decode:
    shl edx,3
    cmp ecx,1
    jne .plus
    shr edx,1
.plus:
    movzx eax,byte [DIG78+rcx]
    lea edx,[rdx+rax-1]
    inc ecx
    cmp ecx,4
    jne .decode
    cmp edx,1024
    jae .bad
    mov [CHOICE77],edx
    mov al,[TABLE77+rdx]
    cmp al,1
    ja stop77
    mov [CURRENT],al
    xor eax,eax
    mov [NEXT77],al
    mov [TRACE77],eax
    mov edi,DONE78
    mov ecx,4
    rep stosq
    mov edi,LOG78
    mov ecx,128
    rep stosq
    mov esi,DIG78
    mov edi,PAIR78
    mov ecx,10
    rep movsb
    mov byte [STATE78],1
    mov byte [MODE77],0
    mov ecx,2
.seed:
    movzx eax,byte [PAIR78+4+2*rcx]
    imul eax,eax,10
    add al,[PAIR78+5+2*rcx]
    mov [BASE78+rcx-1],al
    loop .seed

startblock78:
    ; No queued task after a stop. Operator keys during dispatch do not
    ; authorize new work. Check again at every boundary.
    in al,0x64
    test al,1
    jz .clear
    in al,0x60
    cmp al,0x44
    je stop77
    jmp startblock78
.clear:
    movzx ebx,byte [CURRENT]
    movzx eax,byte [DONE78+rbx]
    cmp al,[PAIR78+rbx]
    ja over78
    cmp byte [TRIES78],10
    jae over78
    shl eax,6
    movzx edx,byte [BASE78+rbx]
    add eax,edx
    movzx edx,byte [PAIR78+4+rbx]
    shl edx,16
    or eax,edx
    mov [INPUT],eax
    jmp launch77

returned78:
    movzx eax,byte [TRIES78]
    imul eax,96
    lea edi,[LOG78+rax]
    mov esi,EVENT
    mov ecx,10
    rep movsq
    inc byte [TRIES78]
    mov ax,[TICK78]
    mov [rdi],ax
    movzx ebx,byte [CURRENT]
    mov [rdi+2],bl
    mov al,[DONE78+rbx]
    mov [rdi+3],al
    mov eax,[INPUT]
    mov [rdi+4],eax
    mov al,[LATE77]
    mov [rdi+9],al
    mov eax,[ARMS78]
    mov [rdi+12],eax
    cmp byte [LATE77],0
    jne late78
    cmp qword [EVENT],40
    je late78
    cmp qword [EVENT],32
    jne fault78
    cmp qword [EVENT+40],UTOP
    jne fault78
    ; Closed form for sum((x+i)^2, i=0..63). Independent of the loop.
    movzx eax,word [INPUT]
    mov edx,eax
    add eax,63
    imul eax,edx
    shl eax,6
    add eax,85344
    cmp [EVENT+56],rax
    jne wrong78
    mov byte [rdi+8],1
    add [SUM78+rbx*4],eax
    inc byte [DONE78+rbx]
    inc byte [UNITS78]
    mov dl,[PAIR78+rbx]
    add dl,[PAIR78+4+rbx]
    cmp [DONE78+rbx],dl
    jb startblock78
    mov al,[UNITS78]
    mov [FIN78+rbx],al
    movzx edx,byte [NEXT77]
    add bl,'A'
    mov [TRACE77+rdx],bl
    inc dword [COUNT77]
    test edx,edx
    jnz .complete
    inc byte [NEXT77]
    xor byte [CURRENT],1
    jmp startblock78
.complete:
    mov byte [STATE78],2
    mov esi,done78
    jmp notice77
over78:
    mov al,1
    jmp hold78
wrong78:
    mov al,2
    jmp hold78
fault78:
    mov al,3
    jmp hold78
late78:
    mov al,4
hold78:
    mov [WHY78],al
    mov edi,TABLE77
    xor eax,eax
    mov ecx,256
    rep stosq
    mov byte [ACTIVE77],0
    mov byte [MODE77],4
    mov esi,held78
    jmp screen77
locked78:
    cmp al,49                   ; N, acknowledge only, never retry
    je .ack
    mov esi,blocked78
    jmp screen77
.ack:
    mov esi,ack78
    jmp notice77

show78:
    mov edi,0xb8000+2240
    mov esi,hint78
    call paint77
    mov edi,0xb8000+2560
    mov esi,input78
    call paint77
    mov esi,TEXT78
    call paint77
    mov edi,0xb8000+2630
    mov esi,prior78
    call paint77
    cmp byte [STATE78],0
    je .nosub
    mov esi,PAIR78
    mov ecx,10
.previous:
    lodsb
    add al,'0'
    mov ah,0x0e
    stosw
    loop .previous
.nosub:
    mov edi,0xb8000+2880
    mov esi,sums78
    call paint77
    xor ebx,ebx
.job:
    mov eax,[SUM78+rbx*4]
    mov ecx,8
.hex:
    rol eax,4
    mov edx,eax
    and edx,15
    mov dl,[digits+rdx]
    mov dh,0x0e
    mov [rdi],dx
    add edi,2
    loop .hex
    add edi,4
    inc ebx
    cmp ebx,2
    jb .job
    mov edi,0xb8000+3200
    mov esi,fields78
    call paint77
    mov esi,FIN78
    call .number
    inc esi
    call .number
    mov esi,WHY78
.number:
    movzx eax,byte [rsi]
    mov al,[digits+rax]
    mov ah,0x0e
    stosw
    add edi,2
    ret
bounds78 db 4,4,8,8,5,5,9,9,9,9
enter78 db 'Type 10 digits then Enter. Esc cancels.',0
invalid78 db 'Invalid input. No work started.',0
done78 db 'Both jobs complete. All block sums verified.',0
held78 db 'INCOMPLETE. Policy withdrawn. N acknowledges; no retry.',0
blocked78 db 'INCOMPLETE. Blocked until N. F10 stops.',0
ack78 db 'Acknowledged. Enter a new pair to run.',0
hint78 db 'Costs A B (1-4)  deadlines A B (1-8)  extras A B  inputs AA BB',0
input78 db 'Entry: ',0
prior78 db 'Last submission: ',0
sums78 db 'Verified sums A B (hex): ',0
fields78 db 'Finish A B (hex; 0 unfinished) / stop code: ',0
