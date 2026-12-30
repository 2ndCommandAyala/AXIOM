; Seed 28. One read-only fixture. Expected values are supervisor-only
; comparators, never the source of the restart record.
%define SLOTS 0x100400             ; 16 bytes per completed dispatch
%define CANDIDATE (SLOTS+32)
%define ACCEPTS (SLOTS+48)
%define STAGED_COUNT (SLOTS+49)
%define SEALED (SLOTS+50)
%define FRAME_IN (USTACK+16)
%define STATE_IO (USTACK+80)

%ifdef COLD_LAB
    db 'AXRS29:x'
cold_frame:
    db 4, 0,0,1,'F', 1,0,2,'P', 2,0,2,'U', 3,0,2,'G'
    times 61-($-cold_frame) db 0
cold_expected:
    dq 1
    db 1,0,0,0, 0,0,0,0,0,3, 0,0,0,0,0,3
    dq 0x13
    db 1,1,0,0, 1,0,0,1,1,1, 0,0,0,0,0,3
    dq 0x132
    db 1,2,1,0, 2,1,1,1,1,1, 0,0,0,0,0,3
    dq 0x1322
    db 1,3,2,0, 2,1,1,1,1,1, 0,0,0,0,0,3
    dq 0x13225
    db 1,4,3,0, 2,1,0,0,2,0, 0,0,0,0,0,3
    times 384-($-cold_expected) db 0
%else
    db 'AXRS28:x'
segments:
    db 2, 0,0,1,'F', 1,0,2,'P'
    times 61-($-segments) db 0
    db 2, 2,0,2,'U', 3,0,2,'G'
    times 122-($-segments) db 0
answers: dq 0x132,0x125
states:
    db 1,2,1,0, 2,1,1,1,1,1, 0,0,0,0,0,3
    db 1,4,3,0, 2,1,0,0,2,0, 0,0,0,0,0,3
%endif
initial_state: db 1,0,0,0, 0,0,0,0,0,3, 0,0,0,0,0,3
resume_ok db 'USER SEGMENT VECTOR=',0

clear_resume:
    mov edi,SLOTS
    mov ecx,7
    xor eax,eax
    rep stosq
    ret

stage_resume:
    movzx edx,byte [CURRENT]
    cmp edx,1
    ja fail_task
    cmp dl,[ACCEPTS]
    jne fail_task
    cmp dl,[STAGED_COUNT]
    jne fail_task
    ; Check the whole fresh stack before installing either argument.
%ifdef TEST_RESIDUE
    test edx,edx
    jz .clean
    inc byte [USTACK+4095]
.clean:
%endif
    xor eax,eax
    mov edi,USTACK
    mov ecx,512
    repe scasq
    jne fail_task
%ifdef COLD_LAB
    call cold_stage
%else
    mov esi,initial_state
    test edx,edx
    jz .copy
%ifdef TEST_FLIP
    inc byte [SLOTS+5]            ; extend a deadline without changing actions
%endif
    mov esi,SLOTS
    mov edi,states
    mov ecx,16
    repe cmpsb
    jne fail_task
    mov esi,SLOTS                 ; use actual prefix output, not the oracle
.copy:
    mov edi,STATE_IO
    mov ecx,16
    rep movsb
%ifdef TEST_DELIVERY
    test edx,edx
    jz .check
    inc byte [STATE_IO+1]
.check:
%endif
    sub esi,16
    mov edi,STATE_IO
    mov ecx,16
    repe cmpsb
    jne fail_task
    imul esi,edx,61
    add esi,segments
    mov edi,FRAME_IN
    mov ecx,61
    rep movsb
    test edx,edx
    jz .staged
%ifdef TEST_CLOCK
    mov byte [FRAME_IN+1],0       ; predates the last tick in the prefix
%elifdef TEST_OVERFULL
    mov byte [FRAME_IN],14        ; 2 + 14 crosses the total limit
    mov edi,FRAME_IN+9
    mov ecx,12
    mov eax,0x54020003           ; twelve valid polls for A/2 at tick 3
    rep stosd
%elifdef TEST_TAIL
    mov byte [FRAME_IN+8],'?'     ; error only after a valid first event
%endif
.staged:
%endif
    inc byte [STAGED_COUNT]
    ret

capture_resume:
    mov esi,STATE_IO
    mov edi,CANDIDATE
    mov ecx,16
    rep movsb
    ret

; Only reached after normal exit, validated selectors, stack and teardown.
accept_resume:
%ifdef COLD_LAB
    call cold_compare
    jc rejected
%else
    movzx edx,byte [CURRENT]
    mov rax,[EVENT+56]
    test rax,rax
    jz rejected
    cmp rax,[answers+rdx*8]
    jne rejected
    shl edx,4
    lea edi,[states+rdx]
    mov esi,CANDIDATE
    mov ecx,16
    repe cmpsb
    jne rejected
%endif
    lea edi,[SLOTS+rdx]
    mov esi,CANDIDATE
    mov ecx,16
    rep movsb
    mov edi,CANDIDATE
    mov ecx,2
    xor eax,eax
    rep stosq
    inc byte [ACCEPTS]
    mov edi,resume_ok
    jmp task_log
