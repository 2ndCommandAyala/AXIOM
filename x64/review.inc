; One boot, one proposal. Review progress is kernel-owned and bound to
; this grant epoch. A verdict is neither a pointer nor a reusable handle.
%define SEEN 0x100680
%define POISON (SEEN+8)
%define RUN_ID (SEEN+16)
%define RECEIPTS (SEEN+32)

; Recheck the saved sender, not the most recent (reviewer) exit frame.
valid_sender:
    cmp qword [USED],1
    jne .bad
    cmp qword [OWNER],0
    jne .bad
    cmp qword [ACTIVE],1
    jne .bad
    cmp qword [TARGET],2
    jne .bad
    mov rax,[STAMP]
    cmp rax,[EPOCH]
    jne .bad
    cmp qword [HISTORY],RETURN_VECTOR
    jne .bad
    cmp qword [HISTORY+40],UTOP
    jne .bad
    call expected_rule
    jc .bad
    cmp rax,[STAGED]
    jne .bad
    cmp rax,[HISTORY+56]
    jne .bad
    clc
    ret
.bad:
    stc
    ret

advance_review:
    cmp byte [CURRENT],REVIEWER
    je .finish
    call rule_log
    call valid_sender
    jc .finish
    cmp qword [POISON],0
    jne .finish
    mov rax,[STAMP]
    mov [RUN_ID],rax
    mov [INPUT],eax
    mov byte [CURRENT],REVIEWER
    ret
.finish:
%ifdef TEST_SWAP
    ; Supervisor test only: change a non-query byte after review.
    dec byte [SAMPLES+50]
%elifdef TEST_REBIND
    inc qword [STAMP]
    inc qword [EPOCH]
%elifdef TEST_REPLACE
    inc qword [STAGED]
%endif
    jmp settle_offer

; INT 35: RDX=run, RDI=position, RAX=checked value. Check full widths
; before indexing. No extra calls, including duplicates after approval.
review_sample:
    cld
    cmp qword [rsp+8],UCS
    jne fail_task
    cmp byte [CURRENT],REVIEWER
    jne .bad
    cmp qword [POISON],0
    jne .deny
    cmp rdx,[RUN_ID]
    jne .bad
    cmp rdx,[STAMP]
    jne .bad
    cmp rdi,51
    jae .bad
    cmp rdi,[SEEN]
    jne .bad
    cmp rax,100
    ja .bad
    cmp al,[SAMPLES+rdi]
    jne .bad
    mov [RECEIPTS+rdi],al
    inc qword [SEEN]
    mov eax,1
    iretq
.bad:
    mov qword [POISON],1
.deny:
    xor eax,eax
    iretq

; Check all bytes at normal return AND settlement. Preserve the default
; route in RSI and fallback value in RDX while testing the verdict.
verdict:
    cmp qword [POISON],0
    jne .bad
    cmp qword [SEEN],51
    jne .bad
    mov rax,[RUN_ID]
    cmp rax,[STAMP]
    jne .bad
    mov ecx,51
.check:
    mov al,[RECEIPTS+rcx-1]
    cmp al,[SAMPLES+rcx-1]
    jne .bad
    cmp al,[contract+rcx-1]
    jne .bad
    loop .check
    mov rax,[RUN_ID]
    clc
    ret
.bad:
    stc
    ret

review_log:
    mov rdi,review_tag
    call puts64
    mov rax,[SEEN]
    call hex64
    mov rdi,poison_tag
    call puts64
    mov rax,[POISON]
    call hex64
    mov rdi,eol
    jmp puts64
review_tag db 'REVIEW CHECKED=',0
poison_tag db ' INVALID=',0

; Separate ring-3 fixture. No parser, reference table or sender grant.
; Inspect the private copy in order against 0, 2, ... 100 by recurrence.
review_worker:
    mov rdx,rdi
    xor edi,edi
    xor ebx,ebx
    mov qword [USTACK],0x909
%ifdef TEST_CONTROL_WRITE
    mov byte [0x100700],2
%elifdef TEST_REVIEW_SEND
    mov edx,1
    mov esi,2
    mov eax,68
    int 33
    test eax,eax
    jnz .fault
    jmp .reject
%elifdef TEST_REVIEW_READ
    mov rax,[SAMPLES]
%elifdef TEST_REVIEW_WRITE
    mov byte [SAMPLES],0
%elifdef TEST_REVIEW_MASK
    cli
%elifdef TEST_BLIND
    jmp .approve
%elifdef TEST_STALE
    inc edx
%elifdef TEST_WIDE_RUN
    bts rdx,32
%endif
.next:
    movzx eax,byte [SOURCE+rdi]
    cmp eax,ebx
    jne .reject
%ifdef TEST_PARTIAL
    cmp edi,50
    je .approve
%elifdef TEST_SKIP_REVIEW
    inc edi
%elifdef TEST_WIDE_POS
    bts rdi,32
%elifdef TEST_WIDE_REVIEW
    bts rax,32
%elifdef TEST_WRONG_BYTE
    inc eax
%endif
    int 35
    test eax,eax
    jz .reject
    add ebx,2
    inc edi
    cmp edi,51
    jb .next
%ifdef TEST_REPLAY_REVIEW
    dec edi
    mov eax,100
    int 35
%elifdef TEST_REVIEW_HANG
    jmp $
%elifdef TEST_REVIEW_FAULT
    ud2
%elifdef TEST_REVIEW_STACK
    push rdx
%elifdef TEST_REVIEW_VETO
    jmp .reject
%elifdef TEST_WRONG_RUN
    inc rdx
%endif
.approve:
    mov rax,rdx
    int 32
.reject:
    xor eax,eax
    int 32
.fault:
    ud2
review_end:
