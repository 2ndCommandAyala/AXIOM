; Seed 34. Trusted operator path: emulated PS/2 keyboard, never COM1.
; IF is clear. No worker has run. The state is a two-out-of-two enable,
; NOT a journal with fallback: an older RUN must never override a stop.
%define RUN_LEFT  'AX34RUN5'
%define RUN_RIGHT 'AX34RUN6'

read_gate:
    call media_check
    jc gate_error
    mov r8d,5
    mov edi,PAY
    call ata_read
    jc gate_error
    mov r8d,6
    mov edi,SEAL
    call ata_read
    jc gate_error
    xor r15d,r15d               ; 0 paused, 1 enabled, 2 mixed/invalid
    mov edi,PAY
    mov ecx,128
    xor eax,eax
    repe scasq
    je .done
    mov r15d,2
    mov edi,PAY
    mov ecx,64
    mov rax,RUN_LEFT
    repe scasq
    jne .done
    mov ecx,64
    mov rax,RUN_RIGHT
    repe scasq
    jne .done
    dec r15d
.done:
    ret

; Translated set-1 make/break codes on this QEMU PC. A bounded poll
; timeout returns zero. Never interpret a device error as a key.
gate_key:
    mov ecx,6000000
.wait:
    in al,0x64
    test al,0xc0
    jnz gate_error
    test al,1
    jnz .found
    loop .wait
    xor eax,eax
    ret
.found:
    test al,0x20
    jnz gate_error
    in al,0x60
    test al,al
    jz gate_error
    ret

gate_clean:
    in al,0x64
    test al,0xc1                 ; refuse old queued input, parity or timeout
    jnz gate_error
    ret

operator_gate:
    call obs_clear
    call read_gate
    call gate_clean
    mov edi,gate_prompt
    call puts64
    call gate_key
    cmp al,0x19                  ; P: stop or repair, even if mixed
    je .stop
    cmp al,0x13                  ; R: request resume from canonical pause
    je .resume
    test al,al                   ; no key: honor durable state
    jz .check
    cmp al,0x2e                  ; C: finish the wait early
    jne gate_error
.check:
    test r15d,r15d
    jz gate_paused
    cmp r15d,1
    jne gate_locked
    ret                          ; only entry to obs_read
.resume:
    cmp r15d,1
    je gate_error                ; not a pause; do not report a false lock
    test r15d,r15d
    jnz gate_locked
    call gate_key
    cmp al,0x93                  ; R released; no repeats
    jne gate_error
    call gate_clean
    mov edi,gate_confirm
    call puts64
    call gate_key
    cmp al,0x15                  ; fresh Y press required
    jne gate_error
    call gate_key
    cmp al,0x95
    jne gate_error
    mov r12d,1
    jmp .write
.stop:
    xor r12d,r12d
.write:
    mov r13d,5
.each:
    xor eax,eax
    test r12d,r12d
    jz .fill
    mov rax,RUN_LEFT
    cmp r13d,5
    je .fill
    mov rax,RUN_RIGHT
.fill:
    mov edi,NEW
    mov ecx,64
    rep stosq
    mov r14d,NEW
    call put_sector.control
    jc gate_error
    inc r13d
    cmp r13d,7
    je .verify
%ifdef TEST_GATE_CUT1
    jmp gate_cut
%endif
    jmp .each
.verify:
%ifdef TEST_GATE_CUT2
    jmp gate_cut
%endif
    call read_gate
    cmp r15d,r12d
    jne gate_error
    test r15d,r15d
    jz gate_paused
    mov edi,gate_resumed_text
    jmp gate_halt
gate_cut:
    mov edi,cut_tag
    jmp gate_halt
gate_error:
    mov edi,gate_error_text
    jmp gate_halt
gate_locked:
    mov edi,gate_locked_text
    jmp gate_halt
gate_paused:
    mov edi,gate_paused_text
gate_halt:
    mov esp,STACK_TOP
    push rdi
    call revoke_user
    pop rdi
    call puts64
    jmp park
gate_prompt db 'CONTROL P=PAUSE R=RESUME C=CHECK',13,10,0
gate_confirm db 'CONFIRM Y',13,10,0
gate_paused_text db 'HALT PAUSED',13,10,0
gate_locked_text db 'HALT LOCKED',13,10,0
gate_error_text db 'HALT CONTROL',13,10,0
gate_resumed_text db 'HALT RESUMED',13,10,0
