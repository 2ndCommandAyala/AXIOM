; Two independent one-shot review records. Single CPU, keyboard only.
; Reuse the protected 48 workers, 54 clock and 55 idle wait. The prior
; sender and all its UART routines are absent from this image.
%define LEFT56   0x11a000
%define RIGHT56  0x11a040
%ifdef SHARED_LAB
%define SELECT56 0x11a180
%define TOTAL56  0x11a181
%define CLOCK56  0x11a184
%define VIEW56   0x11a188
%define TICK56   0x11a18c
%else
%define SELECT56 0x11a080
%define TOTAL56  0x11a081
%define CLOCK56  0x11a084
%define VIEW56   0x11a088
%define TICK56   0x11a08c
%endif
%define SCR56    0x11a100
%define ROUTED53 0x11afff
%define DATE54   0x11a814
%define LAST54   0x11a808
%ifdef TEST_PAIR56
%define TEST_NOW54 [CLOCK56]
%endif
%include "x64/rtc.inc"
%include "x64/idle.inc"

; RBP points to a supervisor-only lane. First 16 bytes are the canonical
; durable view: kind (0 empty 1 pending 2 cancelled 3 done), due, digits,
; results. RAM-only bytes: 16 disposition, 17 admissions, 18 ordinal,
; 19 exit vector, 20..23 time of admission, 24 final phase, 28 editor
; length, 32..35 editor, 40..43 proposer/reviewer vector and phase.
%define STATUS56 rbp+16
%define PAUSE56  0
%define ARMED56  1
%define FAILED56 2
%define LATE56   3
%define BAD56    4
%define RUN56    5
%define DONE56   6
%define CANCEL56 7
%define EMPTY56  8

pick56:
%ifdef SHARED_LAB
    cmp al,3
%else
    cmp al,1
%endif
    ja stop50
    mov [LANE56],al
    movzx ebp,al
    shl ebp,6
    add ebp,LEFT56
    ret

; SCR56 holds a proposed canonical view. No disk bytes are executable.
%ifdef REUSE_LAB
%include "x64/reuse.inc"
%else
pack56:
    mov edi,NEW49
    xor eax,eax
    mov ecx,64
    rep stosq
    mov rax,TAG56
    mov [NEW49],rax
    mov al,[LANE56]
    mov [NEW49+8],al
    mov al,[SCR56]
    mov [NEW49+9],al
    mov rax,[SCR56+4]
    mov [NEW49+12],rax
    mov eax,[SCR56+12]
    mov [NEW49+20],eax
    mov esi,NEW49
    mov edi,INV49
    mov ecx,64
.inv:
    lodsq
    not rax
    stosq
    loop .inv
    ret

; ECX is not preserved. AL=0 if empty, 1 if any data; carry on I/O error.
read56:
%ifdef SHARED_LAB
    movzx edx,byte [LANE56]
    cmp edx,3
    ja stop50
    lea r8d,[r8+rdx*4]
%endif
    mov edi,PAY45
    call ata_read
    jc .out
    inc r8d
    mov edi,SEAL45
    call ata_read
    jc .out
    xor eax,eax
    mov edi,PAY45
    mov ecx,128
    repe scasq
    setne al
    clc
.out:
    ret

compare56:
    call pack56
    mov esi,NEW49
    mov edi,PAY45
    mov ecx,128
    repe cmpsq
    ret

scan56:
    call media_check
%ifdef SHARED_LAB
    jc mediafail57
%else
    jc .bad
%endif
    mov qword [SCR56],0
    mov qword [SCR56+8],0
    mov r8d,1
    call read56
    jc .bad
    test al,al
    jz .suffix
    mov byte [SCR56],1
    mov eax,[PAY45+12]
    cmp eax,12
    jb .bad
    cmp eax,3155759996
    ja .bad
    mov [SCR56+4],eax
    mov eax,[PAY45+16]
    test eax,0xfcfcfcfc
    jnz .bad
    mov [SCR56+8],eax
    call compare56
    jne .bad
.suffix:
    mov r8d,3
    call read56
    jc .bad
    test al,al
    jz .ok
    cmp byte [SCR56],1
    jne .bad
    mov al,[PAY45+9]
    mov [SCR56],al
    cmp al,2
    je .check
    cmp al,3
    jne .bad
    ; One event per distinct job, no prior failures in this lane.
    ; Independently reconstruct all four actions even on a cold boot.
    xor ecx,ecx
.next:
    movzx eax,byte [SCR56+8+rcx]
    mov al,[first56+rax]
    mov [SCR56+12+rcx],al
    inc ecx
    cmp ecx,4
    jb .next
.check:
    call compare56
    jne .bad
.ok:
    clc
    ret
.bad:
    stc
    ret
first56 db '2330'

same56:
    call scan56
    jc quarantine56
    mov esi,SCR56
    mov edi,ebp
    mov ecx,2
    repe cmpsq
    jne quarantine56
    ret

; Only append a new input to an empty lane or a single terminal
; record to the exact pending view. Never rewrite the first record.
store56:
    call pack56
    mov r13d,1
    cmp byte [SCR56],1
    jne .end
    cmp byte [rbp],0
    jne stop50
    jmp .save
.end:
    cmp byte [rbp],1
    jne stop50
    mov r13d,3
.save:
%ifdef SHARED_LAB
    movzx eax,byte [LANE56]
    lea r13d,[r13+rax*4]
%ifdef TEST_REDIRECT57
    add r13d,TEST_REDIRECT57
%endif
%ifdef TEST_ROW57
    xor byte [NEW49+8],1
%endif
%endif
    mov r14d,NEW49
    call put_sector.pair
    jc quarantine56
%ifdef TEST_CUT56
    cmp r13d,TEST_CUT56
    je stop50
%endif
    inc r13d
%ifdef TEST_REDIRECT_SEAL57
    add r13d,TEST_REDIRECT_SEAL57
%endif
    mov r14d,INV49
    call put_sector.pair
    jc quarantine56
%ifdef TEST_CUT56
    cmp r13d,TEST_CUT56
    je stop50
%endif
    call install56
    call same56
    jmp reset56
%endif
install56:
%ifdef REUSE_LAB
    call cache58
%endif
    mov esi,SCR56
    mov edi,ebp
    mov ecx,2
    rep movsq
    movzx eax,byte [rbp]
    mov al,[states56+rax]
    mov [STATUS56],al
    mov byte [rbp+28],0
    mov dword [rbp+32],0
    ret
states56 db EMPTY56,PAUSE56,CANCEL56,DONE56

quarantine56:
%ifdef HANDOFF_LAB
    cmp byte [ROUTED53],0
    jne stop50
%endif
    mov esp,STACK_TOP
    mov byte [STATUS56],BAD56
    jmp reset56

load56:
    call pick56
    call scan56
    jnc install56
    mov byte [STATUS56],BAD56
    ret
start50:
    mov edi,LEFT56
    xor eax,eax
    mov ecx,512
    rep stosq
%ifdef TEST_PAIR56
    mov dword [CLOCK56],1000
%endif
%ifdef SHARED_LAB
    mov byte [SECOND46],0
%endif
    call load56
    mov al,1
    call load56
%ifdef SHARED_LAB
    mov al,2
    call load56
    mov al,3
    call load56
%endif
    jmp reset56

; Keyboard events are deliberately separate from work. Each command
; addresses only the selected lane. Digits are buffered per lane.
poll50:
%ifdef HANDOFF_LAB
    cmp byte [ROUTED53],1
    je receive60
%endif
    ret
cancel50:
%ifdef HANDOFF_LAB
    cmp byte [ROUTED53],1
    je cancel60
%endif
%ifdef REUSE_LAB
    call discard58
    jmp draw56
%endif
    jmp listen43
key50:
%ifdef HANDOFF_LAB
    cmp byte [ROUTED53],1
    je key60
    cmp al,0x3c                ; F2 requires four final decisions
    je enter60
%endif
%ifdef REUSE_LAB
    cmp al,0x10
    jb .old
    cmp al,0x13
    ja .old
    push rax
    call discard58
    pop rax
.old:
%endif
    cmp al,0x10                   ; Q
    je .left
    cmp al,0x11                   ; W
    je .right
%ifdef SHARED_LAB
    cmp al,0x12                  ; E
    je .third
    cmp al,0x13                  ; R
    je .fourth
%endif
%ifdef TEST_PAIR56
    cmp al,0x22                   ; G: release both deadlines in tests
    jne .other
    add dword [CLOCK56],10
    jmp tick56
.other:
    cmp al,0x14                   ; T: one guest second
    jne .other2
    inc dword [CLOCK56]
    jmp tick56
.other2:
    cmp al,0x21                   ; F: jump beyond both deadlines
    jne .other3
    add dword [CLOCK56],90
    jmp tick56
.other3:
%ifdef SHARED_LAB
    cmp al,0x30                   ; B: regress shared clock
%else
    cmp al,0x13                   ; R: regress shared clock
%endif
    jne .other4
    sub dword [CLOCK56],3
    jmp tick56
.other4:
%endif
    mov dl,al
    mov al,[SELECT56]
    call pick56
    mov al,dl
    cmp byte [STATUS56],BAD56
    je listen43
%ifdef REUSE_LAB
    cmp byte [rbp],2
    jb .initial
%ifdef HANDOFF_LAB
    jmp listen43               ; no replacement in this single batch
%endif
    cmp byte [EDIT58],1
    je .input
    cmp al,0x31               ; N only on terminal jobs
    je replace58
    jmp listen43
.initial:
%endif
    cmp byte [rbp],0
    je .input
    cmp byte [rbp],1
    jne listen43
    cmp al,0x2e                   ; C
    je .cancel
    cmp byte [STATUS56],ARMED56
    je .armed
    cmp byte [STATUS56],PAUSE56
    jne listen43
    cmp al,0x1e                   ; A
    jne listen43
    call same56
    mov byte [STATUS56],ARMED56
    jmp draw56
.armed:
    cmp al,0x19                   ; P
    jne listen43
    mov byte [STATUS56],PAUSE56
    jmp draw56
.cancel:
    call same56
    mov byte [SCR56],2
    jmp store56
%ifdef SHARED_LAB
.third:
    mov byte [SELECT56],2
    jmp draw56
.fourth:
    mov byte [SELECT56],3
    jmp draw56
%endif
.left:
    mov byte [SELECT56],0
    jmp draw56
.right:
    mov byte [SELECT56],1
    jmp draw56
.input:
    cmp al,0x20                   ; D
    je .plan
    cmp al,1                      ; Esc clears the draft
    je .erase
    movzx edi,byte [rbp+28]
    cmp edi,4
    jae .erase
    cmp al,0x0b
    jne .digit
    mov al,1
.digit:
    dec al
    cmp al,3
    ja .erase
    mov [rbp+rdi+32],al
    inc byte [rbp+28]
    jmp draw56
.erase:
%ifdef REUSE_LAB
    mov byte [EDIT58],0
%endif
    mov byte [rbp+28],0
    mov dword [rbp+32],0
    jmp draw56
.plan:
    cmp byte [rbp+28],4
    jne .erase
    call same56
    call now54
    add eax,12
    cmp eax,3155759996
    ja clockfail54
    mov byte [SCR56],1
    mov [SCR56+4],eax
    mov eax,[rbp+32]
    mov [SCR56+8],eax
%ifdef REUSE_LAB
    call successor58
%endif
    jmp store56

; An admission consumes its own RAM-only grant before entering the
; first worker. Resample after each job, even if both were already due.
tick56:
    cmp byte [LEFT56+16],ARMED56
    je .clock
    cmp byte [RIGHT56+16],ARMED56
%ifdef SHARED_LAB
    je .clock
    cmp byte [LEFT56+128+16],ARMED56
    je .clock
    cmp byte [LEFT56+192+16],ARMED56
%endif
    jne sleep55
.clock:
    call now54
    mov [TICK56],eax
%ifdef SHARED_LAB
    mov r9d,4
%else
    mov r9d,2
%endif
    xor eax,eax
    call .visit
    mov al,1
    call .visit
%ifdef SHARED_LAB
    mov al,2
    call .visit
    mov al,3
    call .visit
    cmp r9d,4
%else
    cmp r9d,2
%endif
    je sleep55
    mov eax,r9d
    call pick56
    call same56
    call now54
    cmp eax,[rbp+4]
    jb clockfail54
    mov edx,eax
    sub edx,[rbp+4]
    cmp edx,3
    ja expired56
%ifdef PROGRESS59_LAB
    call claim59
%endif
    mov [rbp+20],eax
    cmp byte [rbp+17],0
    jne stop50
    inc byte [rbp+17]
%ifdef REUSE_LAB
    ; Saturate the old diagnostic byte, not the actual generation counter.
    cmp byte [TOTAL56],255
    je .saturated
    inc byte [TOTAL56]
.saturated:
%else
    inc byte [TOTAL56]
%endif
    mov al,[TOTAL56]
    mov [rbp+18],al
    mov byte [STATUS56],RUN56
    call wipe48
    mov byte [FLOW48],2
    mov byte [N48],4
    mov eax,[rbp+8]
    mov [RAW48],eax
    xor ecx,ecx
.event:
    lea esi,[rcx*2+rcx]
    mov [EVENTS48+rsi],cl
    mov byte [EVENTS48+rsi+1],1
    mov al,[RAW48+rcx]
    mov [EVENTS48+rsi+2],al
    inc ecx
    cmp ecx,4
    jb .event
    mov dword [INPUT],5
    jmp obs_finish.next
.visit:
    call pick56
    cmp byte [STATUS56],ARMED56
    jne .skip
    cmp byte [rbp],1
    jne stop50
    mov eax,[TICK56]
    mov edx,[rbp+4]
    lea ecx,[rdx-12]
    cmp eax,ecx
    jb clockfail54
    cmp eax,edx
    jb .skip
    sub eax,edx
    cmp eax,3
    ja expired56
%ifdef SHARED_LAB
    cmp r9d,4
    je .take
    mov ecx,r9d
    shl ecx,6
    cmp edx,[LEFT56+rcx+4]
%else
    cmp r9d,2
    je .take
    cmp edx,[LEFT56+4]
%endif
    jae .skip
.take:
    movzx r9d,byte [LANE56]
.skip:
    ret
expired56:
    mov esp,STACK_TOP
    mov byte [STATUS56],LATE56
    jmp draw56

resume56:
    mov al,[LANE56]
    call pick56
    cmp byte [STATUS56],RUN56
    jne stop50
    cmp qword [UPTE],0
    jne stop50
    cmp qword [SPTE],0
    jne stop50
    cmp qword [LPTE],0
    jne stop50
    mov al,[EVENT]
    mov [rbp+19],al
    mov al,[INPUT]
    mov [rbp+24],al
    ret
accept56:
    call resume56
    call same56
    mov eax,[FINAL48]
    mov [SCR56+12],eax
    mov byte [SCR56],3
    jmp store56
reject56:
    mov esp,STACK_TOP
    call resume56
%ifdef PROGRESS59_LAB
    mov byte [STATUS56],BAD56  ; unresolved claim, no further dispatch
%else
    mov byte [STATUS56],FAILED56
%endif
reset56:
    call obs_clear
    call wipe48
    mov byte [FLOW48],5
%ifdef TEST_OVERRUN56
    cmp byte [TOTAL56],1
    jne draw56
    add dword [CLOCK56],4
%endif
    jmp draw56

%ifdef TEST_LANE56
fault56:
%ifdef TEST_SPIN56
    jmp $
%elifdef TEST_MEM56
    mov al,[LEFT56]
%elifdef TEST_SHARED56
    mov dword [USTACK],'0000'
    mov eax,4
    int 32
%else
    ud2
%endif
    ud2
faultend56:
%endif

; Publish a completed redraw only after both rows have been updated.
draw56:
    mov esp,STACK_TOP
    mov byte [VIEW56],0
    mov edi,AT(5)-6
    mov ax,0x0720
    mov ecx,80*19
    rep stosw
    mov edi,AT(6)
    mov esi,header56
    mov ah,0x0b
    call text43
    xor eax,eax
    mov edi,AT(8)
    call .row
%ifdef SHARED_LAB
    mov al,1
    mov edi,AT(9)
    call .row
    mov al,2
    mov edi,AT(10)
    call .row
    mov al,3
    mov edi,AT(11)
    call .row
%ifdef REUSE_LAB
    call info58
%else
    mov esi,full57
    xor ecx,ecx
.count:
    cmp byte [LEFT56+rcx+16],EMPTY56
    je .free
    add ecx,64
    cmp ecx,256
    jb .count
    jmp .capacity
.free:
    mov esi,available57
.capacity:
    mov ah,0x0b
    mov edi,AT(16)
    call text43
%endif
%else
    mov al,1
    mov edi,AT(10)
    call .row
%endif
    mov edi,AT(13)
    mov esi,legend56
    mov ah,7
    call text43
    mov edi,AT(15)
    mov esi,info56
    call text43
    mov edi,AT(18)
    mov esi,choose56
    mov ah,0x0b
    call text43
    mov edi,AT(20)
    mov esi,help56
    call text43
    mov edi,AT(22)
    mov esi,keys56
    call text43
    mov byte [VIEW56],1
    jmp listen43
.row:
    call pick56
    mov ah,0x0f
    cmp al,[SELECT56]
    jne .name
    mov word [rdi],0x0b3e
.name:
    add edi,4
    add al,'1'
    stosw
    lea r10d,[rdi-6]
    movzx eax,byte [STATUS56]
    cmp eax,EMPTY56
    ja stop50
    mov esi,[names56+rax*4]
    lea edi,[r10+16]
    mov ah,0x0e
    call text43
    cmp byte [STATUS56],BAD56
    je .end
%ifdef REUSE_LAB
    lea edi,[r10+122]
    mov eax,[GEN58]
    call number43
%endif
    lea esi,[rbp+8]
    mov ecx,4
    cmp byte [rbp],0
    jne .digits
    lea esi,[rbp+32]
    movzx ecx,byte [rbp+28]
    jecxz .end
.digits:
    lea edi,[r10+46]
    mov ah,0x0f
.digit:
    lodsb
    add al,'0'
    stosw
    loop .digit
    cmp byte [rbp],0
    je .end
    lea edi,[r10+66]
    mov eax,[rbp+4]
    call number43
    cmp byte [rbp],3
    jne .end
    lea edi,[r10+98]
    lea esi,[rbp+12]
    mov ah,0x0a
    mov ecx,4
.letter:
    movzx edx,byte [rsi]
    inc esi
    mov al,[letters48-'0'+rdx]
    stosw
    loop .letter
.end:
    ret

clockfail54:
    mov esi,rtcerror56
    jmp stop54
stop50:
    mov esi,halt56
stop54:
    cli
    mov esp,STACK_TOP
    push rsi
    call timer_stop
    call obs_clear
    call wipe48
%ifdef HANDOFF_LAB
    mov edi,0x119800
    mov ecx,256
    xor eax,eax
    rep stosq
%endif
    mov edi,LEFT56
    xor eax,eax
    mov ecx,512
    rep stosq
    mov edi,AT(5)-6
    mov ax,0x0720
    mov ecx,80*19
    rep stosw
    mov edi,AT(6)
    pop rsi
    mov ah,0x0c
    call text43
    jmp park

names56 dd pause56,armed56,failed56,late56,bad56,running56,done56,cancel56,empty56
pause56 db 'PAUSED',0
armed56 db 'ARMED',0
failed56 db 'FAILED',0
late56 db 'EXPIRED',0
bad56 db 'CHECK DISK',0
running56 db 'CHECKING',0
done56 db 'DONE',0
cancel56 db 'CANCELLED',0
empty56 db 'EMPTY',0
%ifdef REUSE_LAB
header56 db '  JOB   STATE          INPUT     DUE (RTC)       REVIEW      VERSION',0
%else
header56 db '  JOB   STATE          INPUT     DUE (RTC)       REVIEW',0
%endif
legend56 db 'Inputs: 0 finished only   1 or 2 failure   3 verified',0
info56 db 'Results: H hold   O open   - quiet      RTC seconds since 2000',0
%ifdef SHARED_LAB
choose56 db 'Q W E R select 1-4   Type four digits   Esc clear selected draft',0
full57 db 'FULL  /  No empty slots. New input refused. No automatic reuse.',0
available57 db 'One shared disk. Use an EMPTY slot for new work.',0
mediafail57:
    mov esi,mediaerr57
    jmp stop54
mediaerr57 db 'STOPPED  /  Shared drive not verified. All permissions cleared.',0
%else
choose56 db 'Q select 1   W select 2   Enter four digits   Esc clear draft',0
%endif
help56 db 'D save (+12 s)   A arm   P pause   C cancel permanently   F10 stop',0
%ifdef HANDOFF_LAB
keys56 db 'One batch. F2 opens notices after all four are DONE or CANCELLED.',0
%elifdef REUSE_LAB
keys56 db 'N new draft on DONE or CANCELLED. D saves paused. No automatic reuse.',0
%else
keys56 db 'Restart pauses unfinished reviews. Local simulation only.',0
%endif
halt56 db 'STOPPED  /  Restart required. All permissions cleared.',0
%ifdef SHARED_LAB
rtcerror56 db 'STOPPED  /  Invalid clock. All permissions cleared.',0
%else
rtcerror56 db 'STOPPED  /  Invalid clock. Both permissions cleared.',0
%endif

%ifdef HANDOFF_LAB
%define key50 key60
%define poll50 receive60
%define cancel50 cancel60
%include "x64/link.inc"
%undef key50
%undef poll50
%undef cancel50
%endif
