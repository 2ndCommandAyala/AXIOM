; Two fixed one-shot jobs, single-core QEMU PC. Not a general scheduler.
; IRQ0 -> vector 40, masked for kernel work; IRQ1..15 always masked.
; Default divisor 59659 / 1193182 Hz = about 50 ms of virtual time.
%define CURRENT 0x100200
%ifdef REVIEW_TASK
; 0 = author, 1 = receiver. Keep their original history slots.
%define REVIEWER 2
%define REVIEW_FRAME 0x100600
%endif
%define INPUT   0x100204
%define PROOF   0x100208
%define HISTORY 0x100300
%define CANARY  0x6255444745543036
%ifndef BUDGET
%define BUDGET 59659
%endif
%if BUDGET<1 || BUDGET>65535
%error "invalid PIT interval"
%endif
start_pair:
    cli
    ; No floating-point/vector state is shared by the fixtures. Disable use
    ; instead of pretending to have a complete extended-state switch.
    mov rax,cr0
    or eax,8                   ; TS
    mov cr0,rax
    mov byte [CURRENT],0
    mov dword [INPUT],WORK
    mov byte [PROOF],0
%ifdef CONSTRAIN77
    jmp start77
%endif
%ifdef WORKSPACE63
    jmp start63
%endif
%ifdef OBS_TASK
%ifdef PAUSE_LAB
    call operator_gate
%endif
    call obs_read
%elifdef RESUME_TASK
    call clear_resume
%ifdef COLD_LAB
    call cold_start
%endif
%endif
%ifdef DUAL_TASK
    call streams_init
%ifdef SPLIT_TASK
    call split_init
%endif
%elifdef MAIL_TASK
    call grant_init
%endif
    jmp launch_user

timer_arm:
    ; Send mode 0 first to lower PIT OUT. Reinitialize both PICs at
    ; dispatch with interrupts disabled, clearing old in-service/IRR bits.
    mov al,0x30
    out 0x43,al
%ifdef GUARDED_DISPATCH
    ; Complete the mode change with a fresh maximum count before PIC
    ; reset; do not rely on mode selection alone retiring an old tick.
    xor eax,eax
    out 0x40,al
    out 0x40,al
%endif
    mov al,0x11
    out 0x20,al
    out 0xa0,al
    mov al,0x28
    out 0x21,al
    mov al,0x30
    out 0xa1,al
    mov al,4
    out 0x21,al
    mov al,2
    out 0xa1,al
    mov al,1
    out 0x21,al
    out 0xa1,al
    mov al,0xff
    out 0xa1,al
    out 0x21,al
    in al,0x21                 ; all IRQs masked before loading counter
    cmp al,0xff
    jne fail_task
%ifdef TEST_IRQ_A
%define INJECT_IRR 1
%elifdef TEST_IRQ_REVIEW
%define INJECT_IRR 1
%endif
%ifdef INJECT_IRR
    ; Force a real pending IRQ while masked. The normal IRR read below
    ; must reject startup; a polling timeout is NOT evidence of success.
%ifdef TEST_IRQ_A
    cmp byte [CURRENT],0
%else
    cmp byte [CURRENT],REVIEWER
%endif
    jne .normal
    mov al,0x30
    out 0x43,al
    mov al,32
    out 0x40,al
    xor eax,eax
    out 0x40,al
    mov al,0x0a
    out 0x20,al
    mov ecx,100000
.wait_irr:
    in al,0x20
    test al,1
    jnz .latched
    loop .wait_irr
    jmp fail_task
.latched:
    mov byte [PROOF],1
.normal:
%endif
    mov al,0x0a
    out 0x20,al
    in al,0x20
%ifdef TEST_ARM_REVIEW
    cmp byte [CURRENT],REVIEWER
    je fail_task
%elifdef TEST_ARM_A
    cmp byte [CURRENT],0
    je fail_task
%elifdef TEST_ARM_B
    cmp byte [CURRENT],1
    je fail_task
%endif
    test al,1
    jnz fail_task
    mov al,BUDGET & 255
    out 0x40,al
    mov al,BUDGET >> 8
    out 0x40,al
    mov al,0xfe
    out 0x21,al
%ifdef WORK78
    inc dword [0x100234]       ; timer arms, including proposer
%endif
%ifdef RETRY_TASK
    inc dword [ARMS]
%endif
    ret

deadline:
%ifdef IDLE_LAB
    cmp qword [rsp+8],CODE64
    je tickirq55
%endif
    cld
    push qword 0
    push qword 40
    cmp qword [rsp+24],UCS
    jne fail_task
    mov al,0x0b
    out 0x20,al
    in al,0x20
    test al,1                  ; genuine IRQ0 in service, not a user INT
    jz fail_task
    mov al,0x20
    out 0x20,al
    jmp user_denied

timer_stop:
    mov al,0xff
    out 0x21,al
    mov al,0x30
    out 0x43,al
    ret

timed_out:
    mov rdi,timeout_text
    jmp task_log

save_event:
%ifdef SPLIT_TASK
    mov edi,COMP_FRAME
    cmp byte [CURRENT],2
    je .record
%endif
%ifdef REVIEW_TASK
    mov edi,REVIEW_FRAME
    cmp byte [CURRENT],REVIEWER
    je .record
%endif
    mov edi,HISTORY
    cmp byte [CURRENT],0
    je .record
    add edi,128
.record:
    mov esi,EVENT
    mov ecx,16
    rep movsq
%ifdef TEST_PENDING
    ; Inject a real masked, expired timer before the second dispatch.
    cmp byte [CURRENT],0
    jne .done
    mov al,0x30
    out 0x43,al
    mov al,32
    out 0x40,al
    xor eax,eax
    out 0x40,al
    mov al,0x0a
    out 0x20,al
    mov ecx,100000
.wait:
    in al,0x20
    test al,1
    jnz .saw
    loop .wait
    jmp fail_task
.saw:
    mov byte [PROOF],1
.done:
%endif
    ret

timeout_text db 'USER TIMEOUT VECTOR=',0
second_ok db 'USER ACCEPT 42 VECTOR=',0

; Only the fixture bytes below are copied, never the dispatch logic.
%ifdef BUNDLE_TASK
section .workers start=0xc800 vstart=0xc000 ; origin 7c00 + disk offset 4c00
    db 'AXC1'
    dd 1, end_a-worker_a, 0
%endif
%ifdef LISP_LAB
%include "x64/lisp.inc"
%elifdef OBS_TASK
%include "x64/observed.inc"
%elifdef RESUME_TASK
%include "x64/resume.inc"
%elifdef RECEIPT_TASK
    ; Only the fixed 61-byte frame is staged for the task. The answer
    ; vector stays on supervisor pages. Default trace: delay2.
    db 'AXRT27:x'
receipt_frame:
    db 4, 0,0,1,'F', 1,0,2,'P', 2,0,2,'U', 3,0,2,'G'
    times 61-($-receipt_frame) db 0
receipt_want dq 0x13225
receipt_ok db 'USER MATCH VECTOR=',0
%endif
%ifdef WORKSPACE63
%include "x64/workspace.inc"
%endif
worker_a:
%ifdef WORKSPACE63
%include "x64/plan63.inc"
%elifdef LISP_LAB
%ifdef TEST_70_CELL
    cmp edi,5
    jne .normal
    cmp dword [LREAD+3076],TEST_70_CELL
    jne .normal
%ifdef TEST_70_SPIN
    jmp $
%else
    mov al,[0x117600]
%endif
.normal:
%elifdef TEST_69_CAND
    cmp edi,3
    jne .normal
    cmp word [LREAD],409         ; trial fixture differs from original
    je .normal
%ifdef TEST_69_SPIN
    jmp $
%else
    mov al,[0x118000]
%endif
.normal:
%elifdef TEST_68_FORBIDDEN
    cmp edi,TEST_68_FORBIDDEN
    jne .normal
    mov eax,0x118000           ; supervisor-only cached history
    mov al,[rax]
.normal:
%elifdef TEST_CLOCK_SPIN
    cmp edi,TEST_CLOCK_SPIN
    je $
%elifdef TEST_SELECT_SPIN
    cmp edi,5
    jne .normal
    cmp byte [LREAD+1028],4
    je $
.normal:
%elifdef TEST_SELECT_FAULT
    cmp edi,5
    jne .normal
    cmp byte [LREAD+1028],4
    jne .normal
    ud2
.normal:
%elifdef TEST_SELECT_STATE
    cmp edi,5
    jne .normal
    cmp byte [LREAD+1028],4
    jne .normal
    mov byte [MODE],0
.normal:
%elifdef TEST_WINDOW_SPIN
    cmp edi,5
    je $
%elifdef TEST_WINDOW_FAULT
    cmp edi,5
    jne .normal
    ud2
.normal:
%elifdef TEST_DESK_SPIN
    cmp edi,5
    jne .normal
    cmp dword [LREAD+3076],99
    je $
.normal:
%elifdef TEST_NOTE_READ
    cmp edi,5
    jne .normal
    mov al,[0x117000]
.normal:
%elifdef TEST_DESK_VGA
    cmp edi,5
    jne .normal
    mov byte [0xb8000],'!'
.normal:
%elifdef TEST_DESK_KEY
    cmp edi,5
    jne .normal
    in al,0x60
.normal:
%elifdef TEST_LISP_SPIN
    cmp edi,1
    je $
%elifdef TEST_LISP_WRITE
    mov byte [LREAD],1
%elifdef TEST_LISP_EXEC
    mov eax,LREAD
    jmp rax
%endif
    mov edx,edi
    mov edi,LREAD
    mov esi,USTACK
    call .vm
%ifdef TEST_SELECT_WRONG
    bt rax,32
    jnc .done
    cmp byte [LREAD+1028],4
    jne .done
    xor rax,1
.done:
%elifdef TEST_SELECT_RANGE
    bt rax,32
    jnc .done
    cmp byte [LREAD+1028],4
    jne .done
    mov rax,0x100000018
.done:
%endif
    int 32
    ud2
.vm:
%ifdef CLOCK_LAB
%ifdef TEST_CLOCK_SIZE
    incbin 'build/lisp.bin'
%else
    incbin 'build/clock-vm.bin'
%endif
%else
    incbin 'build/lisp.bin'
%endif
%elifdef MOTION_LAB
%include "x64/planner.inc"
%elifdef OBS_TASK
    mov esi,edi
    mov edi,OBS_EVENTS
    mov edx,OBS_OUT
    call .entry
%ifdef TEST_OBS_LEN
    inc eax
%elifdef TEST_OBS_BAD
    mov byte [OBS_OUT],'?'
%elifdef TEST_RANK_WRONG
    xor byte [OBS_OUT],1         ; within the alphabet, numerically wrong
%elifdef TEST_OBS_VALID
    mov byte [OBS_OUT],'0'     ; legal shape, intentionally incorrect action
%elifdef TEST_NEW_LAST
    mov byte [OBS_OUT+rax-1],'0'
%elifdef TEST_MIDDLE_ACTION
    mov byte [OBS_OUT+3],'5'
%elifdef TEST_FALSE_RECOVER
    mov byte [OBS_OUT+1],'5'
%elifdef TEST_OBS_SPIN
.loop:
    jmp .loop
%elifdef TEST_OBS_FAULT
    ud2
%endif
    int 32
    ud2
.entry:
%ifdef RANK_LAB
    incbin 'build/rank.bin'
%else
    incbin 'build/observed.bin'
%endif
%elifdef RESUME_TASK
    mov r15,CANARY
    mov [USTACK],r15
    mov edi,FRAME_IN
    mov esi,STATE_IO
    call .entry
%ifdef TEST_BAD_STATE
    inc byte [STATE_IO+6]
%elifdef TEST_BAD_VECTOR
    xor eax,1
%elifdef TEST_LATE_FAULT
    ud2
%elifdef TEST_LATE_SPIN
.loop:
    jmp .loop
%elifdef TEST_BAD_SECOND
    cmp byte [STATE_IO+1],4
    jne .return
    inc byte [STATE_IO+1]
.return:
%elifdef TEST_READ_SLOT
    mov rax,[SLOTS]
%endif
    int 32
    ud2
.entry:
    incbin 'build/resume.bin'
%elifdef RECEIPT_TASK
    mov r15,CANARY
    mov [USTACK],r15
    mov edi,USTACK+16
%ifdef TEST_SPIN
.spin:
    jmp .spin
%elifdef TEST_FAULT
    ud2
%elifdef TEST_PRIVATE
    mov rax,[receipt_want]
    int 32
%endif
    call .entry                 ; SysV: RSP is 16-byte aligned before call
%ifdef TEST_WRONG
    xor eax,0x10               ; change the penultimate action only
%endif
    int 32
    ud2
.entry:
    incbin 'build/receipts.bin'
%elifdef MAIL_TASK
%ifdef RULE_TASK
    %include "x64/eval.inc"
%else
    %include "x64/sender.inc"
%endif
%else
    mov r15,CANARY
    mov rax,r15
    mov ecx,512
    mov edi,USTACK
    rep stosq
%ifdef TEST_FIRST_OK
    mov eax,68
    int 32
%elifdef TEST_BAD
    mov eax,102
    int 32
%elifdef TEST_FIRST_FAULT
    ud2
%elifdef TEST_CLI
    cli
    ud2
%elifdef TEST_SPOOF
    int 40
    ud2
%elifdef TEST_FPU
    fnop
    ud2
%elifdef TEST_PENDING
    mov eax,68
    int 32
%else
.loop:
    jmp .loop
%endif
%endif
end_a:
%ifdef OBS_TASK
    times -(((end_a-worker_a) > 4096) & 1) db 0
%elifdef RECEIPT_TASK
    times -(((end_a-worker_a) > 4096) & 1) db 0
%endif

%ifdef BUNDLE_TASK
times 4096-($-$$) db 0
    db 'AXC1'
    dd 2, end_b-worker_b, 0
%endif
worker_b:
%ifdef WITNESS_LAB
    mov esi,edi
    mov edi,OBS_EVENTS
    mov edx,OBS_OUT
    call .review
%ifdef TEST_WIT_LAST
    mov byte [OBS_OUT+rax-1],'0'
%elifdef TEST_WIT_LENGTH
    inc eax
%elifdef TEST_WIT_FORMAT
    mov byte [OBS_OUT],'?'
%elifdef TEST_WIT_SPIN
.loop:
    jmp .loop
%elifdef TEST_WIT_FAULT
    ud2
%elifdef TEST_GATE_IO
    in al,0x60                   ; user must not own keyboard I/O
%elifdef TEST_WIT_PRIVATE
    movzx ecx,byte [OBS_RET]
%elifdef TEST_WIT_ARCHIVE
    movzx ecx,byte [0xdb00]
%endif
    int 32
    ud2
.review:
    incbin 'build/witness.bin'
%else
%ifdef TEST_BUNDLE_USER
    mov eax,[0xe010]
%endif
%ifdef DUAL_TASK
    %include "x64/direct.inc"
%else
    ; Before using the stack, verify every non-input GPR, RSP and all
    ; 4096 bytes. Any failure takes a distinctive invalid instruction exit.
    or rax,rbx
    or rax,rcx
    or rax,rdx
    or rax,rsi
    or rax,rbp
    or rax,r8
    or rax,r9
    or rax,r10
    or rax,r11
    or rax,r12
    or rax,r13
    or rax,r14
    or rax,r15
    jnz .dirty
%ifndef MAIL_TASK
    cmp rdi,21
    jne .dirty
%endif
    mov r10d,edi
    cmp rsp,UTOP
    jne .dirty
    mov ecx,512
    mov edi,USTACK
    repe scasq
    jne .dirty
    mov r15,0x600d
%ifdef MAIL_TASK
    ; Leave evidence of the input observed inside the receiver.
    mov [USTACK],r10
%ifdef TEST_REVERSE
    mov edx,1
    mov esi,2
    mov eax,68
    int 33
    test rax,rax
    jnz .dirty
%endif
%endif
%ifdef TEST_BOTH
.hold:
    jmp .hold
%elifdef TEST_SECOND_FAULT
    ud2
%else
    mov eax,r10d
    add eax,eax
    int 32
%endif
.dirty:
    ud2
%endif
%endif
end_b:
%ifdef WITNESS_LAB
    times -(((end_b-worker_b) > 4096) & 1) db 0
%endif
%ifdef BUNDLE_TASK
times 8192-($-$$) db 0
section .text
%endif
