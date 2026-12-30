; Diagnostic area between the selection buffers and the end of the
; supervisor-only page. Six 16-byte records, one per invocation phase.
%define VALID47 0x100df0
%define WHY47   0x100df1
%define CLOCK47 0x100e00
; phase, disposition, programmed count, entry status, entry IRR,
; entry count, exit status, exit IRR, exit count, original vector, pad.
; Disposition 1=preflight, 2=armed, 3=on time, 4=IRQ, 5=late/invalid,
; 6=fault. An expiry or fault is never converted to a successful proof.
reset47:
    mov edi,VALID47
%ifdef FLOW_LAB
    mov ecx,18
%else
    mov ecx,14
%endif
    xor eax,eax
    rep stosq
    ret
slot47:
    mov edi,[INPUT]
%ifdef FLOW_LAB
    cmp edi,7
%else
    cmp edi,5
%endif
    ja fail_task
    shl edi,4
    add edi,CLOCK47
    ret
start47:
    call slot47
    mov word [VALID47],0x0100
    mov qword [rdi],0
    mov qword [rdi+8],0
    mov al,[INPUT]
    mov [rdi],al
    mov byte [rdi+1],1
    mov word [rdi+2],BUDGET
    ret

; Latch status and full count atomically for PIT channel 0, then read
; IRQ0 from the master PIC's request register without acknowledging it.
sample47:
    mov al,0xc2
    out 0x43,al
    in al,0x40
    mov [rdi],al
    in al,0x40
    mov [rdi+2],al
    in al,0x40
    mov [rdi+3],al
    mov al,0x0a
    out 0x20,al
    in al,0x20
    and al,1
    mov [rdi+1],al
    ret

armed47:
    call slot47
    mov byte [rdi+1],2
    add edi,4
    call sample47
%ifdef TEST_CLOCK_MARK
    ; Controlled ordinary-clock probe only. Mark exactly one stage on
    ; debugcon, then leave a short bounded observation window before IRET.
    cmp dword [INPUT],TEST_CLOCK_MARK
    jne .end
    mov al,'!'
    out 0xe9,al
    mov ecx,1000000
.window:
    xor eax,eax
    out 0x43,al
    in al,0x40
    mov ah,al
    in al,0x40
    xchg al,ah
    cmp ax,BUDGET-8000
    jbe .end
    loop .window
.end:
%endif
    ret

exit47:
    call slot47
    mov al,[rsp+8]
    mov [rdi+12],al
%ifdef TEST_CLOCK_LATE
    ; The user has already returned through INT 32. Keep IF clear at
    ; the boundary until the real IRQ is pending; do not forge a tick.
%ifdef TEST_70_LATE
    cmp dword [PACKET+6],TEST_70_LATE
    jne .sample
%endif
%ifdef TEST_69_MODE
    cmp dword [0x100258],TEST_69_MODE
    jne .sample
%endif
    cmp dword [INPUT],TEST_CLOCK_LATE
    jne .sample
    cmp al,RETURN_VECTOR
    jne .sample
    mov al,0x0a
    out 0x20,al
    mov ecx,5000000
.wait:
    in al,0x20
    test al,1
    jnz .sample
    loop .wait
    jmp fail_task
.sample:
%endif
    add edi,8
    call sample47
    sub edi,8
    mov byte [WHY47],0
    mov al,[rdi+12]
    cmp al,40
    je .irq
    cmp al,RETURN_VECTOR
    jne .fault
    ; Mode 0, binary, low/high, count loaded, OUT low and no IRQ0 pending.
    ; No duration inferred from a wrapped or expired down-counter.
    cmp word [rdi+4],0x0030
    jne .late
    cmp word [rdi+8],0x0030
    jne .late
    mov ax,[rdi+10]
    test ax,ax
    jz .late
    cmp ax,[rdi+6]
    ja .late
    cmp word [rdi+6],BUDGET
    ja .late
    mov byte [rdi+1],3
    mov byte [VALID47],1
    ret
.fault:
    mov byte [rdi+1],6
    ret
.irq:
    mov byte [rdi+1],4
    mov al,2
    jmp .refuse
.late:
    mov byte [rdi+1],5
    mov qword [EVENT+56],0
    mov al,3
.refuse:
    cmp dword [INPUT],5
%ifdef FLOW_LAB
    jae .end
%else
    je .end
%endif
    mov [WHY47],al
.end:
    ret

%ifdef NOTE66
; Notebook displays its own stop reason.
%elifndef WORKSPACE63
report47:
    call clear43
    call blank46
    mov edi,AT(6)
    mov esi,stoptext46
    mov ah,0x0c
    call text43
    mov edi,AT(9)
    mov esi,pre47
    cmp byte [WHY47],1
    je .show
    mov esi,irq47
    cmp byte [WHY47],2
    je .show
    mov esi,late47
.show:
    mov ah,0x0e
    call text43
    mov edi,AT(11)
    mov esi,phase47
    call text43
    mov eax,[INPUT]
    inc eax
    call number43
    mov esi,count47
    mov ah,7
    call text43
    mov eax,BUDGET
    call number43
    mov edi,AT(13)
    mov esi,nothing47
    mov ah,7
    call text43
    jmp park
pre47 db 'Timer preflight refused. No task accepted.',0
irq47 db 'Deadline interrupt during compiler startup.',0
late47 db 'Return refused: expired or inconsistent timer.',0
phase47 db 'Stage: ',0
count47 db ' of 5     Timer limit in ticks: ',0
nothing47 db 'No startup result released. No journal write.',0
%endif
