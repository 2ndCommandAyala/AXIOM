; Protected, read-only extension. Loaded and checked before first call.
; Each attempt gets a fixed source page. No source-controlled pointers.
retry_start:
    xor eax,eax
    mov edi,AUDIT
    mov ecx,32
    rep stosq
    mov dword [SELECTED],0xf000
    mov edi,candidate_tag
    jmp retry_begin

retry_reset:
    ; Only the non-executable diagnostic records survive between attempts.
    xor eax,eax
    mov edi,EVENT
    mov ecx,(AUDIT-EVENT)/8
    rep stosq
    ret

retry_begin:
    cli
    cld
    mov esp,STACK_TOP
    call puts64
    call retry_reset
    call validate_expression       ; malformed common input is never retried
    jc invalid_expression
    inc dword [ATTEMPTS]
    mov dword [ARMS],0
    call validate_module
    jc retry_record
    page UTEXT,3
    page USTACK,3
    call flush
    jmp start_pair

retry_done:
    ; User teardown must already have removed all five leaves and U/S.
    mov esp,STACK_TOP
    mov rax,[UPTE]
    or rax,[SPTE]
    or rax,[BCPTE]
    or rax,[TEXT_PTE]
    or rax,[MODULE_PTE]
    jnz retry_unsafe
    mov eax,[PML4]
    or eax,[0x2000]
    or eax,[0x3000]
    test al,4
    jnz retry_unsafe
    in al,0x21
    cmp al,0xff
    jne retry_unsafe
%ifdef TEST_RETRY_DIRTY
    ; Model one stale byte left by a broken teardown.
    page USTACK,3
    call flush
    mov byte [USTACK+1],1
%endif
    ; Audit physical staging pages while inaccessible to ring 3.
    page UTEXT,1
    page USTACK,1
    page BCPAGE,1
    page TEXT_INPUT,1
    call flush
    mov edi,UTEXT
    call .zero
    mov edi,USTACK
    call .zero
    mov edi,BCPAGE
    call .zero
    mov edi,TEXT_INPUT
    call .zero
    mov qword [UPTE],0
    mov qword [SPTE],0
    mov qword [BCPTE],0
    mov qword [TEXT_PTE],0
    call flush
    jmp retry_record
.zero:
    xor eax,eax
    mov ecx,512
    repe scasq
    jne retry_unsafe
    ret

retry_record:
    mov edi,AUDIT+32
    cmp dword [ATTEMPTS],1
    je .capture
    cmp dword [ATTEMPTS],2
    jne retry_unsafe
    add edi,64
.capture:
    ; Phase 0 = bad module, 2 = translation rejected, 3 = valid output,
    ; 4 = semantic mismatch, 5 = incomplete generated task.
%macro log_word 1
    mov eax,[%1]
    stosd
%endmacro
    log_word SELECTED
    log_word PHASE
    log_word ARMS
    log_word OUTPUT
    log_word DIFFERENCE
    log_word COMP_FRAME
    log_word HISTORY
    log_word HISTORY+128
    log_word EVENT
    log_word COMP_FRAME+56
    log_word HISTORY+56
    log_word HISTORY+128+56
    log_word HISTORY+112
    log_word HISTORY+128+112
    log_word TRAILS
    log_word TRAILS+128
    cmp qword [PHASE],3
    je .accept
    cmp dword [ATTEMPTS],1
    jne .stop
    mov dword [SELECTED],0x11000
    mov edi,prior_tag
    jmp retry_begin
.accept:
    cmp dword [WINNER],0
    jne retry_unsafe
    mov eax,[ATTEMPTS]
    mov [WINNER],eax
    mov edi,output_ok
    call puts64
    mov edi,returned_text
    jmp .say
.stop:
    call retry_reset
    mov edi,no_rule_tag
.say:
    call puts64
    mov esp,STACK_TOP
    jmp park
retry_unsafe:
    ; No retry or accepted output on an infrastructure failure.
    and dword [PML4],~4
    and dword [0x2000],~4
    and dword [0x3000],~4
    mov qword [UPTE],0
    mov qword [SPTE],0
    mov qword [BCPTE],0
    mov qword [TEXT_PTE],0
    mov qword [MODULE_PTE],0
    call flush
    call retry_reset
    mov edi,unsafe_tag
    jmp retry_record.say
candidate_tag db 'TRY CANDIDATE',13,10,0
prior_tag db 'TRY PRIOR',13,10,0
no_rule_tag db 'HALT NO_RULE',13,10,0
unsafe_tag db 'HALT CLEANUP',13,10,0
