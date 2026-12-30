; Supervisor-only, outside link scratch. No disk state confers authority.
%define ARM54    0x11a800
%define KIND54   (ARM54+1)       ; 0 manual, 1 due, 2 cancelled
%define DUE54    (ARM54+4)
%define LAST54   (ARM54+8)
%define COUNT54  (ARM54+12)
%define WHEN54   (ARM54+16)
%define DATE54   (ARM54+20)
%define BASE54   (ARM54+28)
%define SAVED54  (ARM54+32)
%define TIME54   (ARM54+36)
%include "x64/rtc.inc"

; Bind to canonical queue identities, execution orders, the qualified
; rule fingerprint, every observation and all completed decisions.
pack54:
    mov edi,NEW49
    xor eax,eax
    mov ecx,64
    rep stosq
    mov rax,'AX54TM01'
    mov [NEW49],rax
    mov al,[KIND54]
    mov [NEW49+8],al
    mov al,[PC49]
    mov [NEW49+9],al
    mov eax,[DUE54]
    mov [NEW49+12],eax
    mov edi,NEW49+16
    mov esi,ID45
    mov ecx,4
    rep movsq
    mov esi,LOG49
    mov ecx,8
    rep movsq
    mov esi,CACHE45+80
    mov edx,[DONE44]
.copy:
    mov eax,[rsi+12]
    stosd
    add esi,48
    mov ecx,3
    rep movsq
    add esi,88
    sub edx,2
    jnz .copy
    mov esi,NEW49
    mov edi,INV49
    mov ecx,64
.inv:
    lodsq
    not rax
    stosq
    loop .inv
    ret

load54:
    call check49
    test al,1
    jz fail54
    inc eax
    cmp eax,[DONE44]
    jne fail54
    call checkraw49
    mov byte [SECOND46],1
    call media_check
    jc fail54
    movzx eax,byte [PC49]
    lea eax,[rax*2+63]
    mov [BASE54],eax
    mov byte [KIND54],0
    mov dword [DUE54],0
.slot:
    movzx eax,byte [KIND54]
    mov r8d,[BASE54]
    lea r8d,[r8+rax*2]
    mov edi,PAY45
    call ata_read
    jc fail54
    inc r8d
    mov edi,SEAL45
    call ata_read
    jc fail54
    xor eax,eax
    mov edi,PAY45
    mov ecx,128
    repe scasq                   ; PAY45 and SEAL45 are contiguous
    je .empty
    cmp byte [KIND54],0
    jne .check
    mov eax,[PAY45+12]
    cmp eax,12
    jb fail54
    cmp eax,3155759996
    ja fail54
    mov [DUE54],eax
.check:
    call pack54
    mov esi,NEW49
    mov edi,PAY45
    mov ecx,128
    repe cmpsq
    jne fail54
    inc byte [KIND54]
    cmp byte [KIND54],2
    jb .slot
    jmp .done
.empty:
    cmp byte [KIND54],0
    jne .done
    ; Cancellation cannot exist without its original deadline.
    mov r8d,[BASE54]
    add r8d,2
    mov edi,PAY45
    call ata_read
    jc fail54
    inc r8d
    mov edi,SEAL45
    call ata_read
    jc fail54
    xor eax,eax
    mov edi,PAY45
    mov ecx,128
    repe scasq
    jne fail54
.done:
    mov byte [SECOND46],0
    ret

same54:
    call load54
    mov eax,[DUE54]
    cmp eax,[TIME54]
    jne fail54
    mov al,[KIND54]
    cmp al,[SAVED54]
    jne fail54
    ret

save54:
    call pack54
    movzx eax,byte [KIND54]
    mov r13d,[BASE54]
    lea r13d,[r13+rax*2]
    mov byte [SECOND46],1
    mov r14d,NEW49
    call put_sector.due
    jc fail54
%ifdef TEST_PAY54
    jmp fail54
%endif
    inc r13d
    mov r14d,INV49
    call put_sector.due
    jc fail54
%ifdef TEST_SEAL54
    jmp fail54
%endif
    mov byte [SECOND46],0
    inc byte [SAVED54]
    mov eax,[DUE54]
    mov [TIME54],eax
    call same54
    jmp display54

open54:
    mov byte [ARM54],0
    call load54
    mov al,[KIND54]
    mov [SAVED54],al
    mov eax,[DUE54]
    mov [TIME54],eax
display54:
    call blank46
    mov edi,AT(21)
    mov ah,0x0b
    mov esi,manual54
    cmp byte [KIND54],0
    je .simple
    mov esi,cancelled54
    cmp byte [KIND54],2
    je .simple
    call now54
    call valid54
    mov edi,AT(18)
    mov esi,paused54
    cmp byte [ARM54],0
    je .state
    mov esi,armed54
.state:
    mov ah,0x0e
    call text43
    mov eax,[DUE54]
    call number43
    mov esi,keys54
    mov edi,AT(21)
    mov ah,0x0b
.simple:
    call text43
    jmp listen43

key54:
    cmp al,0x19                  ; P
    je pause54
    cmp al,0x20                  ; D
    je plan54
    cmp al,0x2e                  ; C
    je cancel54
    cmp al,0x1e                  ; A
    je arm54
    cmp al,0x2f                  ; V (only unscheduled or cancelled)
    jne listen43
    cmp byte [KIND54],1
    je listen43
    call same54
    jmp verify48
plan54:
    cmp byte [KIND54],0
    jne listen43
    call same54
    call now54
    add eax,12
    cmp eax,3155759996
    ja clockfail54
    mov [DUE54],eax
    jmp save54
cancel54:
    cmp byte [KIND54],1
    jne listen43
    mov byte [ARM54],0
    call same54
    jmp save54
pause54:
    mov byte [ARM54],0
    jmp display54
arm54:
    cmp byte [KIND54],1
    jne listen43
    call same54
    mov byte [ARM54],1
    jmp display54

valid54:
    mov edx,[DUE54]
    sub edx,12
    cmp eax,edx
    jb clockfail54
    add edx,15
    cmp eax,edx
    ja expired54
    ret

tick54:
    cmp byte [FLOW48],5
    jne fail54
    call now54
    call valid54
    cmp eax,[DUE54]
%ifdef IDLE_LAB
    jb sleep55
%else
    jb listen43
%endif
    jmp verify48

admit54:
    call same54
    cmp byte [KIND54],1
    jne .manual
    cmp byte [ARM54],1
    jne fail54
    call now54
    call valid54
    cmp eax,[DUE54]
    jb clockfail54
    mov [WHEN54],eax
    inc dword [COUNT54]
    mov byte [ARM54],0
.manual:
    ret

expired54:
    mov esp,STACK_TOP
    mov byte [ARM54],0
    mov byte [FLOW48],5
    call blank46
    mov edi,AT(6)
    mov ax,0x0720
    mov ecx,76
    rep stosw
    mov edi,AT(6)
    mov esi,late54
    mov ah,0x0e
    call text43
    jmp listen43
clockfail54:
    mov esi,timebad54
    jmp stop54
fail54:
    mov esi,bad54
stop54:
    cli
    mov esp,STACK_TOP
    mov byte [ARM54],0
    push rsi
    call clear43
    call blank46
    pop rsi
    mov edi,AT(6)
    mov ah,0x0c
    call text43
    jmp park

manual54 db 'D save a paused deadline (+12 s)    V review now    Esc close',0
cancelled54 db 'Cancelled. V manual review only. Esc close.',0
armed54 db 'ARMED   / due RTC seconds since 2000: ',0
paused54 db 'PAUSED  / due RTC seconds since 2000: ',0
keys54 db 'A arm    P pause    C cancel timer    Esc close and pause',0
late54 db 'EXPIRED  /  No dispatch. C cancels timer for manual review. Esc closes.',0
timebad54 db 'STOPPED  /  RTC invalid or reversed. No timer permission retained.',0
bad54 db 'STOPPED  /  Schedule or storage check failed. Inspect test media.',0
%ifdef IDLE_LAB
%include "x64/idle.inc"
%endif
