; Separate supervisor page. The worker is copied to fresh user text.
%define LEN80     0x100230
%define TICK80    0x100232
%define TEXT80    0x100240
%define DIG80     0x100270
%define STATE80   0x1002a0       ; 0 empty, 1 in progress, 2 done, 3 failed
%define WHY80     0x1002a1
%define SIZE80    0x1002a2
%define FRONT80   0x1002a3
%define UNIT80    0x1002a4
%define TRIES80   0x1002a5
%define INDEX80   0x1002a6
%define FIRST80   0x1002a7
%define LAST80    0x1002a8       ; sequence plus one
%define LEVEL80   0x1002aa
%define NEED80    0x1002ac
%define DONE80    0x1002ae
%define FIN80     0x1002b0
%define ROW80     0x1002b2
%define LAB80     0x1002b6
%define NOUT80    0x1002b7
%define SLOT80    0x1002c0       ; job,run,signal,action+1,unit,visible,admitted,level
%define OUT80     0x100320       ; visible proposals only: job,run,action,review unit
%define OWN80     0x100350
%define LOG80     0x100c00

; EDI = run+1, signal, lab condition. RSI = up to four admitted
; (run+1,signal) pairs for this job, oldest first. No queue identifier.
work78:
    mov edx,edi
    shr edx,16
    cmp edx,2
    je .spin
    cmp edx,3
    je .fault
    movzx ecx,dil
    shr edi,8
    and edi,3
    mov r8d,3
    xor ebx,ebx
.history:
    test rsi,rsi
    jz .new
    movzx ebx,sil
    shr rsi,8
    movzx eax,sil
    shr rsi,8
    cmp ebx,ecx
    je .known
    cmp eax,3
    je .history
    mov r8d,eax
    jmp .history
.known:
    cmp eax,edi
    jne .conflict
.replay:
    mov eax,1
    jmp .return
.conflict:
    mov eax,7
    jmp .return
.new:
    cmp ecx,ebx
    jbe .replay
    mov eax,2
    cmp edi,3
    je .return
    xor eax,eax
    cmp edi,r8d
    je .return
    test edi,edi
    jz .verified
    mov eax,3
    cmp r8d,3
    je .return
    test r8d,r8d
    jz .return
    mov eax,4
    cmp edi,2
    je .return
    mov eax,6
    jmp .return
.verified:
    cmp r8d,3
    je .return
    mov eax,5
.return:
    cmp edx,1
    jne .ok
    xor eax,1
.ok:
    int 32
.fault:
    ud2
.spin:
    jmp .spin
endwork78:
    times -(((endwork78-work78)>4096)&1) db 0

latch78:
    xor eax,eax
    out 0x43,al
    in al,0x40
    mov ah,al
    in al,0x40
    xchg ah,al
    mov dx,BUDGET
    sub dx,ax
    mov [TICK80],dx
    ret

begin78:
    xor eax,eax
    mov [LEN80],al
    mov edi,TEXT80
    mov ecx,12
    rep stosq
    mov byte [MODE77],3
.edit:
    mov esi,type80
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
    jne .digit
    xor eax,eax
.digit:
    movzx edx,byte [LEN80]
    cmp edx,45
    jae .bad
    mov [DIG80+rdx],al
    add al,'0'
    mov [TEXT80+rdx],al
    inc byte [LEN80]
    jmp begin78.edit
.cancel:
    mov esi,cancel77
    jmp notice77
.bad:
    mov esi,bad80
    jmp notice77
.submit:
    ; Validate the entire input before replacing any prior results.
    movzx ecx,byte [LEN80]
    cmp ecx,13
    jb .bad
    sub ecx,5
    test ecx,3
    jnz .bad
    shr ecx,2
    mov r8d,ecx
    xor edx,edx
    xor ecx,ecx
.row:
    movzx eax,byte [DIG80+rcx]
    dec eax
    cmp eax,8
    jae .bad
    cmp ecx,2
    jae .due
    cmp eax,4
    jae .bad
    shl edx,2
    jmp .add
.due:
    shl edx,3
.add:
    add edx,eax
    inc ecx
    cmp ecx,4
    jb .row
    cmp byte [DIG80+4],6
    ja .bad
    xor ecx,ecx
    xor ebx,ebx
.validate:
    movzx eax,byte [DIG80+5+4*rcx]
    cmp eax,1
    ja .bad
    add ebx,eax
    cmp byte [DIG80+8+4*rcx],3
    ja .bad
    inc ecx
    cmp ecx,r8d
    jb .validate
    sub ecx,ebx
    cmp cl,[DIG80]
    jb .bad
    cmp bl,[DIG80+1]
    jb .bad
    mov edi,STATE80
    xor eax,eax
    mov ecx,44
    rep stosq
    mov edi,LOG80
    mov ecx,128
    rep stosq
    mov [TRACE77],eax
    mov [CHOICE77],edx
    mov al,[TABLE77+rdx]
    cmp al,1
    ja stop77
    mov [FIRST80],al
    mov [CURRENT],al
    mov byte [STATE80],1
    mov word [LEVEL80],0x0303
    mov [SIZE80],r8b
    mov esi,DIG80
    mov edi,ROW80
    mov ecx,5
    rep movsb
    mov edi,SLOT80
.parse:
    lodsb
    mov [rdi],al
    movzx ebx,al
    inc byte [NEED80+rbx]
    lodsb
    imul eax,eax,10
    add al,[rsi]
    inc esi
    mov [rdi+1],al
    lodsb
    mov [rdi+2],al
    add edi,8
    dec r8d
    jnz .parse
%ifdef REVIEW81
    mov al,[FIRST80]
    mov [0x1002b9],al            ; immutable request for this submitted shift
    test al,al
    jz grant80
    mov edi,SLOT80
    movzx esi,byte [SIZE80]
    movzx edx,byte [ROW80+2]
    movzx ecx,byte [ROW80+3]
    call prefix81
    cmp eax,10
    ja stop77
    mov [0x1002b8],al            ; first unsafe arrival, zero if BA permitted
    test al,al
    jz grant80
    mov byte [FIRST80],0
    mov byte [CURRENT],0
%endif
    jmp grant80

advance80:
%ifdef RUN95
    jmp key95
%else
%ifdef PAUSE94
    cmp al,25
    je pause94
%endif
    cmp al,57                    ; Space: at most one more grant
    je grant80
    mov esi,step80
    jmp screen77
%endif
grant80:
%ifdef RUN95
    call 0x13800
%ifdef MENU96
    cmp byte [UNIT80],0
    jne .continue96
    cmp byte [LEAVE96],0
    jne F10_TARGET
    jmp .clear
.continue96:
%else
    cmp byte [UNIT80],0
    je .clear
%endif
    cmp byte [LATCH95],0
    jne pause94
%else
    in al,0x64
    test al,1
    jz .clear
    in al,0x60
    cmp al,0x44
    je F10_TARGET
    jmp grant80
%endif
.clear:
    movzx ebx,byte [CURRENT]
    mov al,[DONE80+rbx]
    cmp al,[ROW80+rbx]
    ja over80
    cmp byte [TRIES80],10
    jae over80
    xor ecx,ecx
    xor edx,edx
    mov qword [OWN80],0
.find:
    cmp dl,[SIZE80]
    jae stop77
    lea esi,[SLOT80+rdx*8]
    cmp [rsi],bl
    jne .next
    cmp byte [rsi+3],0
    je .found
    cmp byte [rsi+6],0
    je .next
    cmp ecx,4
    jae stop77
    mov ax,[rsi+1]
    inc al
    mov [OWN80+rcx*2],ax
    inc ecx
.next:
    inc edx
    jmp .find
.found:
    mov [INDEX80],dl
    movzx eax,word [rsi+1]
    inc al
    movzx edx,byte [LAB80]
    test edx,edx
    jz .launch
    xor ecx,ecx
    cmp edx,3
    jbe .inject
    sub edx,3
    inc ecx
.inject:
    cmp cl,[UNIT80]
    jne .launch
    shl edx,16
    or eax,edx
.launch:
    mov [INPUT],eax
%ifdef JOURNAL82
    mov edi,1
    call 0x12000
    test eax,eax
    jz fail82
%endif
    jmp launch77

returned78:
    movzx eax,byte [TRIES80]
    imul eax,96
    lea edi,[LOG80+rax]
    mov esi,EVENT
    mov ecx,10
    rep movsq
    inc byte [TRIES80]
    mov ax,[TICK80]
    mov [rdi],ax
    movzx ebx,byte [CURRENT]
    mov [rdi+2],bl
    movzx edx,byte [INDEX80]
    mov [rdi+3],dl
    mov eax,[INPUT]
    mov [rdi+4],eax
    mov al,[LATE77]
    mov [rdi+9],al
    mov eax,[0x100234]
    mov [rdi+12],eax
    cmp byte [LATE77],0
    jne late80
    cmp qword [EVENT],40
    je late80
    cmp qword [EVENT],32
    jne fault80
    cmp qword [EVENT+40],UTOP
    jne fault80
    ; Independent lookup: admitted history by source index, saved level,
    ; and a supervisor transition matrix. Do not use the worker's packed RSI.
    lea esi,[SLOT80+rdx*8]
    movzx ecx,byte [rsi+1]
    movzx r8d,byte [rsi+2]
    mov r9d,SLOT80
.lookup:
    cmp r9d,esi
    je .fresh
    cmp byte [r9+6],1
    jne .next
    cmp [r9],bl
    jne .next
    cmp [r9+1],cl
    jne .next
    mov eax,7
    cmp [r9+2],r8b
    jne .verify
    jmp .replay
.next:
    add r9d,8
    jmp .lookup
.fresh:
    inc ecx
    cmp cl,[LAST80+rbx]
    ja .admit
.replay:
    mov eax,1
    jmp .verify
.admit:
    movzx eax,byte [LEVEL80+rbx]
    lea eax,[r8+rax*4]
    movzx eax,byte [matrix80+rax]
.verify:
    cmp [EVENT+56],rax
    jne wrong80
    mov byte [rdi+8],1
    cmp al,1
    je .no
    cmp al,7
    je .no
    mov byte [rsi+6],1
    mov [LAST80+rbx],cl
    cmp r8b,3
    je .no
    mov [LEVEL80+rbx],r8b
.no:
    mov dl,[LEVEL80+rbx]
    mov [rsi+7],dl
    inc eax
    mov [rsi+3],al
    inc byte [DONE80+rbx]
    inc byte [UNIT80]
    mov dl,[UNIT80]
    mov [rsi+4],dl
    ; Publish only contiguous verified results and ordered proposals.
.prefix:
    movzx ecx,byte [FRONT80]
    cmp cl,[SIZE80]
    jae .queue
    lea esi,[SLOT80+rcx*8]
    mov al,[rsi+3]
    test al,al
    jz .queue
    mov [rsi+5],dl
    inc byte [FRONT80]
    dec al
    cmp al,3
    jb .prefix
    cmp al,6
    ja .prefix
    movzx edi,byte [NOUT80]
    lea edi,[OUT80+rdi*4]
    mov cx,[rsi]
    mov [rdi],cx
    mov [rdi+2],al
    mov [rdi+3],dl
    inc byte [NOUT80]
    jmp .prefix
.queue:
    mov al,[DONE80+rbx]
    cmp al,[NEED80+rbx]
    jb .wait
    mov [FIN80+rbx],dl
    inc dword [COUNT77]
    mov al,bl
    add al,'A'
    cmp byte [TRACE77],0
    jne .complete
    mov [TRACE77],al
    xor byte [CURRENT],1
.wait:
%ifdef JOURNAL82
    mov edi,2
    call 0x12000
    test eax,eax
    jz fail82
%endif
    mov byte [MODE77],5
%ifdef RUN95
    cmp byte [LEFT95],0
    je .step95
    mov esi,running95
    jmp screen77
.step95:
%endif
    mov esi,step80
    jmp screen77
.complete:
    mov [TRACE77+1],al
    cmp dl,[FRONT80]
    jne stop77
    mov byte [STATE80],2
%ifdef JOURNAL82
    mov edi,2
    call 0x12000
    test eax,eax
    jz fail82
    jmp finished82
%endif
    mov esi,done80
    jmp notice77

over80:
    mov al,1
    jmp hold80
wrong80:
    mov al,2
    jmp hold80
fault80:
    mov al,3
    jmp hold80
late80:
    mov al,4
hold80:
    mov [WHY80],al
    mov byte [STATE80],3
    mov edi,TABLE77
    xor eax,eax
    mov ecx,256
    rep stosq
    mov byte [ACTIVE77],0
%ifdef JOURNAL82
    mov esi,failed82
    cmp byte [WHY80],1
    jne seal82
    mov esi,budget82
    jmp seal82
%endif
    mov byte [MODE77],4
    mov esi,held80
    jmp screen77
locked78:
    cmp al,49
    je .ack
    mov esi,blocked80
    jmp screen77
.ack:
    mov esi,ack80
    jmp notice77

; Paint only the released prefix. Keep EBP (the final status line) intact.
show78:
%ifdef JOURNAL82
    call badge82
%endif
%ifdef REVIEW81
    cmp byte [STATE80],0
    je .entry
    mov edi,0xb8000+1280
    mov esi,ab81
    cmp byte [0x1002b9],0
    je .order
    mov esi,ba81
    cmp byte [0x1002b8],0
    je .order
    mov esi,guard81
    call paint77
    mov esi,0x1002b8
    call number80
    jmp .entry
.order:
    call paint77
.entry:
%endif
    mov edi,0xb8000+2240
    mov esi,entry80
    call paint77
    mov esi,TEXT80
    call paint77
    mov edi,0xb8000+2400
    mov esi,stats80
    call paint77
    mov esi,UNIT80
    call number80
    mov esi,FRONT80
    call number80
    mov esi,NOUT80
    call number80
    mov esi,FIN80
    call number80
    inc esi
    call number80
    mov esi,WHY80
    call number80
    xor ebx,ebx
.line:
    cmp bl,[FRONT80]
    jae .legend
    mov eax,ebx
    xor edx,edx
    mov ecx,5
    div ecx
    imul eax,80
    imul edx,160
    lea edi,[0xb8000+2560+rax]
    add edi,edx
    lea esi,[SLOT80+rbx*8]
    mov al,[rsi]
    add al,'A'
    mov ah,0x0e
    stosw
    movzx eax,byte [rsi+1]
    mov dl,10
    div dl
    mov dl,ah
    add al,'0'
    mov ah,0x0e
    stosw
    lea eax,[rdx+'0']
    mov ah,0x0e
    stosw
    movzx eax,byte [rsi+2]
    mov al,[signals80+rax]
    mov ah,0x0e
    stosw
    add edi,2
    movzx eax,byte [rsi+3]
    mov esi,[words80-4+rax*4]
    call paint77
    mov esi,at80
    call paint77
    lea esi,[SLOT80+5+rbx*8]
    call number80
    inc ebx
    jmp .line
.legend:
    mov edi,0xb8000+3520
    mov esi,hint80
    call paint77
    mov edi,0xb8000+3680
    mov esi,key80
    jmp paint77
number80:
    movzx eax,byte [rsi]
    mov al,[digits+rax]
    mov ah,0x0e
    stosw
    add edi,2
    ret

matrix80 db 0,3,3,2, 5,0,4,2, 5,6,0,2, 0,3,3,2
signals80 db 'VFCD'
words80 dd quiet80,replay80,holdword80,open80,escalate80,recover80,update80,refuse80
quiet80 db 'quiet',0
replay80 db 'replay',0
holdword80 db 'hold',0
open80 db 'open',0
escalate80 db 'escalate',0
recover80 db 'recover',0
update80 db 'update',0
refuse80 db 'refuse',0
at80 db ' @',0
entry80 db 'Input: ',0
stats80 db 'Units / visible / notices / finish A B / error (hex): ',0
hint80 db 'Header: costs AB, due AB, lab 0. Reports: 0 A / 1 B, run 00-99, signal 0-3.',0
key80 db '0 verified  1 failed  2 critical  3 finished    @ review unit   No delivery',0
%ifdef REVIEW81
ab81 db 'Last shift: AB requested and selected.',0
ba81 db 'Last shift: BA passed the review check.',0
guard81 db 'Last shift: BA declined. AB protects report (hex) ',0
%ifdef CRITICAL88
prefix81: incbin 'build/prefix88.bin'
%else
prefix81: incbin 'build/prefix81.bin'
%endif
%endif
type80 db 'Enter header and reports. Enter runs one. Esc cancels.',0
bad80 db 'Invalid shift. No work started.',0
step80 db 'Step verified. Space runs one more. F10 stops.',0
done80 db 'Shift complete. Ordered review only.',0
held80 db 'INCOMPLETE. Policy withdrawn. N acknowledges; no retry.',0
blocked80 db 'INCOMPLETE. Blocked until N. F10 stops.',0
ack80 db 'Acknowledged. Start a fresh shift.',0
