; One four-slot batch. After F2, the scheduler and slot writers are
; inactive until reboot. Outgoing bytes are constructed from checked
; terminal results, never from a prepared list or received data.
enter60:
    xor eax,eax
    mov edi,LEFT56
    mov ecx,4
.check:
    cmp byte [rdi+16],DONE56
    je .settled
    cmp byte [rdi+16],CANCEL56
    jne listen43
.settled:
    cmp dword [rdi+36],1
    jne stop50
    add edi,64
    loop .check
    mov byte [ROUTED53],1
    mov edi,LOG50
    mov ecx,256
    rep stosq
    call recheck60
%ifdef BATCH62
    mov edi,JOBS62
%assign src62 LEFT56
%rep 4
    mov esi,src62
    movsq
    movsq
%assign src62 src62+64
%endrep
%endif
    xor r8d,r8d
    mov edi,REF50
.slot:
    mov ebp,r8d
    shl ebp,6
    add ebp,LEFT56
    cmp byte [rbp],2
    je .next
    cmp byte [rbp],3
    jne bad50
    xor ecx,ecx
.job:
    cmp byte [rbp+rcx+12],'3'
    jne .skip
    inc dword [TOTAL50]
    mov dword [rdi],NOTICE50
    mov word [rdi+4],0x014e
    mov al,[TOTAL50]
    mov [rdi+6],al
    lea eax,[r8+1]
    mov [rdi+7],al
    mov byte [rdi+8],'0'
    add al,'0'
    mov [rdi+9],al
    lea eax,[rcx+1]
    mov [rdi+10],al
    mov [rdi+13],al
    mov byte [rdi+11],'3'
    mov al,[rbp+rcx+8]
    mov [rdi+12],al
    add edi,16
.skip:
    inc ecx
    cmp ecx,4
    jb .job
.next:
    inc r8d
    cmp r8d,4
    jb .slot
    call uart50
    call read50
    mov esi,idle50
    jmp show50

recheck60:
%assign s60 0
%rep 4
    mov al,s60
    call pick56
    call same56
%assign s60 s60+1
%endrep
    ret

approve60:
    cmp byte [MODE50],2
    jne listen43
    mov byte [READY50],0
    call stable50
    call classify50
    cmp byte [SEEN50],0
    jne bad50
    ; Flush any bytes arriving during the local preview. Never treat
    ; a matching unsolicited response as approval to transmit.
    mov dx,0x3fa
    mov al,3
    out dx,al
    call transmit50
    mov byte [MODE50],1
    mov esi,waiting50
    jmp show50
preview60 db 'PREVIEW  /  Y sends only this notice. Esc cancels.',0
