; Local test link only. Both endpoints store the canonical request, not
; executable bytes, protocol commands, recipient-supplied pointers or grants.
%ifdef HANDOFF_LAB
%define LOG50    0x119800
%else
%define LOG50    0x11a000
%endif
%define COUNT50  (LOG50+512)
%define DIRTY50  (LOG50+516)
%define PRIOR50  (LOG50+544)
%define REF50    (LOG50+1152)
%define TOTAL50  (LOG50+1664)
%define SLOT50   (LOG50+1668)
%define MODE50   (LOG50+1672)   ; 0 idle, 1 receiving, 2 local confirmation
%define LEN50    (LOG50+1673)
%define SEEN50   (LOG50+1674)
%define READY50  (LOG50+1675)
%define ITEM50   (LOG50+1696)
%define WIRE50   (LOG50+1728)
%ifdef BATCH62
%define STATUS50 (LOG50+1904)
%define FRAME50 176
%define NOTICE50 'AX62'
%else
%define STATUS50 (LOG50+1792)
%define FRAME50 32
%define NOTICE50 'AX50'
%endif

%ifdef HANDOFF_LAB
%include "x64/handoff.inc"
%else
start50:
    mov esp,STACK_TOP
    mov edi,PAY45
    mov ecx,2048                ; journal, flow, outcome and link pages
    xor eax,eax
    rep stosq
    call uart50
%ifndef PEER_LAB
    ; Freeze an already completed, internally consistent source. Never
    ; offer a repair or a queue editor inside the link guest.
    call scan45
    call compare46
    jc bad50
    call read49
    call source50
%endif
%ifdef KEEPER_LAB
    call scan51
    cmp eax,2
    je repair51
    mov esi,idle50
%else
    call read50
    mov esi,idle50
%endif
    jmp show50

%ifndef PEER_LAB
source50:
    mov eax,[DONE44]
    test eax,eax
    jz bad50
    test al,1
    jnz bad50
    cmp byte [DIRTY45],0
    jne bad50
    cmp byte [LOOSE49],0
    jne bad50
    cmp al,[PC49]
    jne bad50
    cmp al,[RC49]
    jne bad50
    xor r8d,r8d
    mov edi,REF50
.loop:
    mov al,[ACT49+r8]
    cmp al,'3'
    jb .skip
    mov dword [rdi],'AX50'
    mov word [rdi+4],0x014e       ; notice, fixed test stream 1
    inc dword [TOTAL50]
    mov edx,[TOTAL50]
    mov [rdi+6],dl
    mov edx,r8d
    shr edx,2
    lea eax,[rdx+1]
    mov [rdi+7],al
    imul ecx,edx,160
    mov ax,[CACHE45+80+48+rcx]
    mov [rdi+8],ax
    movzx ecx,byte [CACHE45+80+12+rcx]
    mov ebx,r8d
    and ebx,3
    lea eax,[rbx+1]
    mov [rdi+13],al
    lea ecx,[rcx*4+rbx]
    movzx eax,byte [TABLE+rcx]
    lea edx,[rdx*4+rax]
    inc eax
    mov [rdi+10],al
    mov al,[ACT49+r8]
    mov [rdi+11],al
    mov al,[LOG49+rdx]
    mov [rdi+12],al
    add edi,16
.skip:
    inc r8d
    mov eax,[DONE44]
    add eax,eax
    cmp r8d,eax
    jb .loop
    ret
%endif

%endif
stable50:
%ifdef HANDOFF_LAB
    call recheck60
%else
%ifdef KEEPER_LAB
    call unchanged51
    cmp eax,2
    je bad50
    ret
%endif
%ifndef PEER_LAB
    call recheck46
    jc bad50
    cmp byte [DIRTY45],0
    jne bad50
    call same49
%endif
%endif
    mov esi,LOG50
    mov edi,PRIOR50
    mov ecx,65
    rep movsq
    call read50
    mov esi,LOG50
    mov edi,PRIOR50
    mov ecx,65
    repe cmpsq
    jne bad50
    ret

; Check the next record against every earlier key and the previous
; position. Queue identifiers cannot be reused across rounds.
validate50:
%ifndef HANDOFF_LAB
    cmp dword [rsi],NOTICE50
    jne bad50
    cmp word [rsi+4],0x014e
    jne bad50
    cmp word [rsi+14],0
    jne bad50
    mov eax,[COUNT50]
    cmp eax,32
    jae bad50
    inc eax
    cmp [rsi+6],al
    jne bad50
    mov al,[rsi+7]
    dec al
    cmp al,7
    ja bad50
    cmp word [rsi+8],'00'
    je bad50
%assign j 8
%rep 2
    mov al,[rsi+j]
    sub al,'0'
    cmp al,9
    ja bad50
%assign j j+1
%endrep
    mov al,[rsi+10]
    dec al
    cmp al,3
    ja bad50
    mov al,[rsi+13]
    dec al
    cmp al,3
    ja bad50
    mov al,[rsi+11]
    sub al,'3'
    cmp al,2
    ja bad50
    mov dl,[rsi+12]
    cmp al,2
    je .verified
    dec dl
    cmp dl,1
    ja bad50
    jmp .past
.verified:
    cmp dl,3
    jne bad50
.past:
    mov ecx,[COUNT50]
    mov edi,LOG50
    test ecx,ecx
    jz .source
.next:
    mov ax,[rsi+8]
    mov dl,[rsi+7]
    cmp dl,[rdi+7]
    jb bad50
    je .round
    cmp ax,[rdi+8]
    je bad50
    jmp .ok
.round:
    cmp ax,[rdi+8]
    jne bad50
    mov dl,[rsi+13]
    cmp dl,[rdi+13]
    jbe bad50
    mov dl,[rsi+10]
    cmp dl,[rdi+10]
    je bad50
.ok:
    add edi,16
    loop .next
.source:
%endif
%ifndef PEER_LAB
    mov eax,[COUNT50]
    cmp eax,[TOTAL50]
    jae bad50
    shl eax,4
    lea edi,[REF50+rax]
    push rsi
    mov ecx,2
    repe cmpsq
    pop rsi
    jne bad50
%endif
    ret

; Canonical fixed-size envelope followed by all-zero padding.
pack50:
    push rsi
    mov edi,NEW49
    mov ecx,64
    xor eax,eax
    rep stosq
%ifdef PEER_LAB
%ifdef KEEPER_LAB
%ifdef BATCH62
    mov rax,'AX62RX01'
%else
    mov rax,'AX51RX01'
%endif
    cmp byte [SECOND46],0
    je .kind51
%ifdef BATCH62
    mov rax,'AX62KP01'
%else
    mov rax,'AX51KP01'
%endif
.kind51:
%else
    mov rax,'AX50RX01'
%endif
%else
%ifdef HANDOFF_LAB
%ifdef BATCH62
    mov rax,'AX62TX01'
%else
    mov rax,'AX60TX01'
%endif
%else
    mov rax,'AX50TX01'
%endif
%endif
    mov [NEW49],rax
%ifdef BATCH62
    mov rax,[RUN62]
    mov [NEW49+8],rax
%endif
    mov edi,NEW49+16
    movsq
    movsq
%ifdef BATCH62
    mov esi,JOBS62
    mov ecx,8
    rep movsq
%elifdef HANDOFF_LAB
%assign src60 LEFT56
%rep 4
    mov esi,src60
    movsq
    movsq
%assign src60 src60+64
%endrep
%endif
    mov esi,NEW49
    mov edi,INV49
    mov ecx,64
.loop:
    lodsq
    not rax
    stosq
    loop .loop
    pop rsi
    ret

read50:
%ifndef KEEPER_LAB
    mov byte [SECOND46],0
%endif
    call media_check
    jc bad50
    xor eax,eax
    mov edi,LOG50
    mov ecx,65
    rep stosq
    mov [SLOT50],eax
.slot:
    mov r8d,[SLOT50]
    lea r8d,[r8*2+65]
    mov edi,PAY45
    call ata_read
    jc bad50
    inc r8d
    mov edi,SEAL45
    call ata_read
    jc bad50
    xor eax,eax
    mov edi,SEAL45
    mov ecx,64
    repe scasq
    jne .filled
    mov edi,PAY45
    mov ecx,64
    repe scasq
    je .next
    mov byte [DIRTY50],1
.filled:
    mov eax,[SLOT50]
    cmp eax,[COUNT50]
    jne bad50
%ifdef BATCH62
%ifdef PEER_LAB
    mov edi,PAY45+16
    mov esi,PAY45+32
    call bind62
%endif
%endif
    mov esi,PAY45+16
    call validate50
    call pack50
    mov esi,PAY45
    mov edi,NEW49
    mov ecx,128
    cmp byte [DIRTY50],0
    je .compare
    mov ecx,64
.compare:
    repe cmpsq
    jne bad50
    mov edi,[COUNT50]
    shl edi,4
    add edi,LOG50
    mov esi,PAY45+16
    movsq
    movsq
    cmp byte [DIRTY50],0
    jne .next
    inc dword [COUNT50]
.next:
    inc dword [SLOT50]
    cmp dword [SLOT50],32
    jb .slot
    ret

; Accept either an exact old request or the single next one. A valid
; unsealed tail can only be retried with the identical payload.
classify50:
    mov byte [SEEN50],0
    movzx eax,byte [ITEM50+6]
    dec eax
    cmp eax,[COUNT50]
    ja bad50
    jb .replay
    mov esi,ITEM50
    call validate50
    cmp byte [DIRTY50],0
    je .done
    mov eax,[COUNT50]
    jmp .match
.replay:
    mov byte [SEEN50],1
.match:
    shl eax,4
    lea edi,[LOG50+rax]
    mov esi,ITEM50
    mov ecx,2
    repe cmpsq
    jne bad50
.done:
    ret

append50:
%ifdef KEEPER_LAB
    jmp accept51
%endif
    mov esi,ITEM50
    call pack50
    mov r13d,[COUNT50]
    lea r13d,[r13*2+65]
    mov r14d,NEW49
    call put_sector.link
    jc bad50
%ifdef TEST_LINK_PAY
    jmp bad50
%endif
    inc r13d
    mov r14d,INV49
    call put_sector.link
    jc bad50
%ifdef TEST_LINK_SEAL
    jmp bad50
%endif
    mov edi,[COUNT50]
    shl edi,4
    add edi,LOG50
    mov esi,ITEM50
    movsq
    movsq
    inc dword [COUNT50]
    mov byte [DIRTY50],0
    jmp stable50

; COM1, 115200 8N1, no serial interrupt. The keyboard remains independently
; polled while a partial or absent frame leaves the endpoint waiting.
uart50:
    mov dx,0x3fb
    mov al,0x80
    out dx,al
    mov dx,0x3f8
    mov al,1
    out dx,al
    inc dx
    xor al,al
    out dx,al
    mov dx,0x3fb
    mov al,3
    out dx,al
    mov dx,0x3f9
    xor al,al
    out dx,al
    mov dx,0x3fc
    mov al,3
    out dx,al
    mov dx,0x3fa
    mov al,7
    out dx,al
    ret

; Fixed 16-byte content plus complement. No length or port from the wire.
transmit50:
    mov esi,ITEM50
    mov edi,WIRE50
    movsq
    movsq
%ifdef PEER_LAB
    mov byte [WIRE50+4],'A'
%endif
%ifdef BATCH62
    mov rax,[RUN62]
    stosq
    mov esi,JOBS62
    mov ecx,8
    rep movsq
%endif
    mov esi,WIRE50
    mov ecx,FRAME50/16
.mirror:
    lodsq
    not rax
    stosq
    loop .mirror
    mov esi,WIRE50
    mov ecx,FRAME50
.byte:
    mov ebx,1000000
    mov dx,0x3fd
.ready:
    in al,dx
    cmp al,0xff
    je bad50
    test al,32
    jnz .put
    dec ebx
    jnz .ready
    jmp bad50
.put:
    mov dx,0x3f8
    lodsb
    out dx,al
    loop .byte
    ret

poll50:
    mov dx,0x3fd
    in al,dx
    test al,0x1e
    jnz bad50
    test al,1
    jz .done
    mov dx,0x3f8
    in al,dx
    cmp byte [MODE50],1
    jne .done                   ; idle data does not arm or confirm anything
    movzx edi,byte [LEN50]
    cmp edi,FRAME50
    jae bad50
    mov [WIRE50+rdi],al
    inc byte [LEN50]
    cmp byte [LEN50],FRAME50
    je .check
.done:
    ret
.check:
    mov byte [READY50],0
    mov esi,WIRE50
    mov edi,WIRE50+FRAME50/2
    mov ecx,FRAME50/16
.verify:
    lodsq
    not rax
    scasq
    jne bad50
    loop .verify
    call stable50
%ifdef BATCH62
    mov rax,[RUN62]
    cmp rax,[WIRE50+16]
    jne bad50
%ifdef PEER_LAB
    mov edi,WIRE50
    mov esi,WIRE50+24
    call bind62
%else
    mov esi,WIRE50+24
    mov edi,JOBS62
    mov ecx,8
    repe cmpsq
    jne bad50
%endif
%endif
%ifdef PEER_LAB
    mov esi,WIRE50
    mov edi,ITEM50
    movsq
    movsq
    call classify50
    ; A make observed before the preview may not authorize this request.
    ; Its later unmatched break cancels via the keyboard safety gate.
    mov byte [KEY_DOWN],0
    mov byte [MODE50],2
    mov esi,offer50
    cmp byte [SEEN50],0
    je show50
    mov esi,again50
    jmp show50
%else
    cmp byte [WIRE50+4],'A'
    jne bad50
    mov byte [WIRE50+4],'N'
    mov esi,WIRE50
    mov edi,ITEM50
    mov ecx,2
    repe cmpsq
    jne bad50
    call classify50
    cmp byte [SEEN50],0
    jne bad50
    call append50
    mov byte [MODE50],0
    mov esi,acked50
    jmp show50
%endif

key50:
%ifdef KEEPER_LAB
    cmp byte [MODE50],3
    jae key51
%endif
    cmp al,1
    je cancel50
%ifdef PEER_LAB
    cmp byte [MODE50],2
    jne .receive
    cmp al,0x15                   ; Y, never a wire command
    jne listen43
    mov byte [READY50],0
    call stable50
    call classify50
    cmp byte [SEEN50],0
    jne .reply
    call append50
.reply:
    call transmit50
    mov byte [MODE50],0
    mov esi,accepted50
    cmp byte [SEEN50],0
    je show50
    mov esi,repeated50
    jmp show50
.receive:
    cmp al,0x13                   ; R
%else
%ifdef HANDOFF_LAB
    cmp al,0x15                   ; Y after preview
    je approve60
%endif
    cmp al,0x14                   ; T
%endif
    jne listen43
    cmp byte [MODE50],0
    jne listen43
    call reset50
    call stable50
%ifndef PEER_LAB
    mov eax,[COUNT50]
    cmp eax,[TOTAL50]
    jae .full
    shl eax,4
    lea esi,[REF50+rax]
    mov edi,ITEM50
    movsq
    movsq
    call classify50
    cmp byte [SEEN50],0
    jne bad50
%ifdef HANDOFF_LAB
    mov byte [MODE50],2
    mov esi,preview60
    jmp show50
%else
    call transmit50
%endif
%endif
    mov byte [MODE50],1
    mov esi,waiting50
    jmp show50
%ifndef PEER_LAB
.full:
    mov esi,complete50
    jmp show50
%endif

reset50:
    mov dword [MODE50],0
%ifdef BATCH62
%ifdef PEER_LAB
    cmp dword [COUNT50],0
    jne .pinned
    cmp byte [DIRTY50],0
    jne .pinned
    mov byte [JOBS62],0
.pinned:
%endif
%endif
    mov edi,ITEM50
    mov ecx,(32+FRAME50)/8
    xor eax,eax
    rep stosq
    mov dx,0x3fa
    mov al,3                    ; discard any waiting RX bytes
    out dx,al
    ret
cancel50:
%ifdef KEEPER_LAB
    cmp byte [MODE50],3
    jae repair51
%endif
    call reset50
    mov esi,idle50
    jmp show50

bad50:
    jmp desk_halt
%ifndef HANDOFF_LAB
stop50:
    mov esp,STACK_TOP
    call clear43
    call blank46
    mov dword [MODE50],0
    mov edi,AT(6)
    mov esi,halt50
    mov ah,0x0c
    call text43
    mov edi,AT(9)
    mov esi,reason50
    mov ah,7
    call text43
    jmp park

%endif
show50:
    mov esp,STACK_TOP
%ifdef HANDOFF_LAB
    mov edi,AT(5)-6
    mov ecx,80*19
    mov ax,0x0720
    rep stosw
%endif
    mov [STATUS50],esi
    mov byte [READY50],0
    call clear43
    call blank46
    mov edi,AT(9)
    mov esi,count50
    mov ah,7
    call text43
    mov eax,[COUNT50]
    call number43
%ifndef PEER_LAB
    mov esi,of50
    mov ah,7
    call text43
    mov eax,[TOTAL50]
    call number43
%endif
    cmp byte [ITEM50+6],0
    je .tail
    mov edi,AT(11)
    mov esi,ordinal50
    mov ah,7
    call text43
    movzx eax,byte [ITEM50+6]
    call number43
    mov esi,queue50
    mov ah,7
    call text43
    mov ah,0x0f
    mov al,[ITEM50+8]
    stosw
    mov al,[ITEM50+9]
    stosw
    mov esi,job50
    mov ah,7
    call text43
    movzx eax,byte [ITEM50+10]
    call number43
    mov esi,opened50
    cmp byte [ITEM50+11],'3'
    je .action
    mov esi,escalated50
    cmp byte [ITEM50+11],'4'
    je .action
    mov esi,recovered50
.action:
    mov ah,0x0b
    call text43
.tail:
    cmp byte [DIRTY50],0
    je .info
    mov edi,AT(13)
    mov esi,tail50
    mov ah,0x0e
    call text43
.info:
%ifdef BATCH62
    mov edi,AT(15)
    mov esi,msg62
    mov ah,0x0e
    call text43
    mov esi,RUN62
    mov ecx,8
.hex:
    lodsb
    mov dl,al
    shr al,4
    call digit62
    mov al,dl
    and al,15
    call digit62
    loop .hex
%endif
    mov edi,AT(18)
    mov esi,limit50
    mov ah,7
    call text43
    mov edi,AT(21)
    mov esi,guide50
    mov ah,0x0b
    call text43
    mov edi,AT(6)
    mov esi,[STATUS50]
    mov ah,0x0a
    call text43
    mov byte [READY50],1
    jmp listen43

%ifdef PEER_LAB
idle50 db 'IDLE  /  No automatic acceptance.',0
offer50 db 'REVIEW  /  New request. Y saves and acknowledges this notice.',0
again50 db 'REPLAY  /  Already recorded. Y replies without another write.',0
accepted50 db 'ACCEPTED  /  Saved locally. Acknowledgment returned.',0
repeated50 db 'RECEIPT ONLY  /  Already recorded. No second write.',0
waiting50 db 'WAITING  /  One request. Nothing accepted yet.',0
count50 db 'Local acceptances: ',0
guide50 db 'R receive one    Y confirm    Esc cancel    F10 stop',0
%else
idle50 db 'IDLE  /  No automatic transmission.',0
waiting50 db 'WAITING  /  Request sent. Acceptance unknown until acknowledged.',0
acked50 db 'ACKNOWLEDGED  /  Matching receipt saved.',0
complete50 db 'COMPLETE  /  No local proposals awaiting a receipt.',0
count50 db 'Matching receipts: ',0
of50 db ' of ',0
%ifdef HANDOFF_LAB
guide50 db 'T preview next    Y send once    Esc cancel wait    F10 stop',0
%else
guide50 db 'T transmit next    Esc leave unconfirmed    F10 stop',0
%endif
%endif
%ifdef HANDOFF_LAB
limit50 db 'A matching reply does not verify its origin or prove human receipt.',0
%else
limit50 db 'A local record is not evidence that a person read anything.',0
%endif
ordinal50 db 'Notice ',0
queue50 db '     Queue ',0
job50 db '     Job ',0
opened50 db '     OPEN',0
escalated50 db '     ESCALATE',0
recovered50 db '     RECOVER',0
tail50 db 'Unconfirmed tail. Only an identical retry can finish it.',0
halt50 db 'STOPPED  /  Link closed. Check both histories before retrying.',0
reason50 db 'No further operation. A missing reply means unknown, not rejected.',0
%ifdef KEEPER_LAB
%include "x64/keeper.inc"
%ifdef BATCH62
%include "x64/batch62.inc"
%endif
%endif
%ifdef ROUTE_LAB
%include "x64/route.inc"
%endif

%ifdef BATCH62
digit62:
    cmp al,10
    jb .digit
    add al,7
.digit:
    add al,'0'
    mov ah,0x0b
    stosw
    ret
msg62 db 'Full simulated schedule travels both ways. Run: ',0
%endif
