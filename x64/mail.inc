; One local handle, bound to the kernel's current sender slot. The slot
; number isn't a bearer credential. Epoch is a dispatch, not wall time.
%define MBOX 0x100400
%define OWNER   MBOX
%define TARGET  MBOX+8
%define EPOCH   MBOX+16
%define ACTIVE  MBOX+24
%define USED    MBOX+32
%define STAGED  MBOX+40
%define CALLS   MBOX+48
%define OFFERS  MBOX+56
%define DROPS   MBOX+64
%define REASON  MBOX+72
%define COMMIT  MBOX+80
%define FINAL   MBOX+88
%define STAMP   MBOX+96
%define ARRIVAL MBOX+104

grant_init:
%ifdef REVIEW_TASK
    mov edi,REVIEW_FRAME
    xor eax,eax
    mov ecx,32
    rep stosq
%endif
%ifdef RULE_TASK
    mov edi,SHADOW
    xor eax,eax
    mov ecx,16
    rep stosq
%endif
    mov edi,MBOX
    xor eax,eax
    mov ecx,14
    rep stosq
    mov qword [OWNER],0
    mov qword [TARGET],2
%ifdef SWITCH_TASK
    ; Reviewer sees the proposed version number, not an activation grant.
    mov qword [STAMP],2
    mov qword [EPOCH],2
%else
    mov qword [STAMP],1
    mov qword [EPOCH],1
%endif
    mov qword [ACTIVE],1
%ifdef TEST_SMALL
    mov dword [INPUT],17
%endif
%ifdef TEST_REVOKED
    mov qword [ACTIVE],0
%endif
%ifdef TEST_EXPIRED
    inc qword [STAMP]
%endif
    ret

; INT 33. RDX=sender-local grant index; RSI=logical destination;
; RAX=offered integer. RAX becomes 1 (pending) or 0 (denied).
; No waits, copies from user memory or timer reloads. Interrupt gate
; clears IF while updating supervisor state, IRETQ restores caller flags.
send_scalar:
    cld
    cmp qword [rsp+8],UCS
    jne fail_task
    push rcx
    push rbx
    inc qword [CALLS]
    movzx ecx,byte [CURRENT]
    cmp rcx,[OWNER]
    jne .owner
    cmp rdx,1
    jne .handle
    cmp qword [ACTIVE],1
    jne .revoked
    mov rbx,[STAMP]
    cmp rbx,[EPOCH]
    jne .expired
    cmp qword [USED],0
    jne .spent
    cmp rsi,[TARGET]
    jne .target
%ifdef RULE_TASK
    push rax
    call expected_rule
    mov rbx,rax
    pop rax
    jc .value
%else
    mov ebx,[INPUT]
    add ebx,ebx
%endif
    cmp rax,rbx
    jne .value
    mov qword [USED],1
    mov [STAGED],rax
    inc qword [OFFERS]
    mov eax,1
    jmp .return
.owner:
    mov eax,1
    jmp .fail
.handle:
    mov eax,2
    jmp .fail
.revoked:
    mov eax,3
    jmp .fail
.expired:
    mov eax,4
    jmp .fail
.spent:
    mov eax,5
    jmp .fail
.target:
    mov eax,6
    jmp .fail
.value:
    mov eax,7
.fail:
    mov [REASON],rax
    inc qword [DROPS]
    xor eax,eax
.return:
    pop rbx
    pop rcx
    iretq

; Called only after sender teardown. Recheck all gate conditions and
; return evidence against independent kernel expectations at handoff.
settle_offer:
%ifdef TEST_LATE_REVOKE
    mov qword [ACTIVE],0
%endif
%ifdef TEST_LATE_EXPIRE
    inc qword [STAMP]
%endif
%ifdef TEST_CHANGED_ROUTE
    mov qword [TARGET],3
%endif
%ifdef REVIEW_TASK
    call review_log
%elifdef RULE_TASK
    call rule_log
%endif
    mov edx,21
    mov esi,default_log
%ifdef REVIEW_TASK
    cmp byte [CURRENT],REVIEWER
    jne .close
    call verdict
    jc .close
    cmp rax,[REVIEW_FRAME+56]
    jne .close
    cmp qword [REVIEW_FRAME],RETURN_VECTOR
    jne .close
    cmp qword [REVIEW_FRAME+40],UTOP
    jne .close
    call valid_sender
    jc .close
%else
    cmp qword [USED],1
    jne .close
    cmp byte [CURRENT],0
    jne .close
    cmp qword [OWNER],0
    jne .close
    cmp qword [ACTIVE],1
    jne .close
    cmp qword [TARGET],2
    jne .close
    mov rax,[STAMP]
    cmp rax,[EPOCH]
    jne .close
    cmp qword [EVENT],RETURN_VECTOR
    jne .close
    cmp qword [EVENT+40],UTOP
    jne .close
%ifdef RULE_TASK
    call expected_rule
    jc .close
%else
    mov eax,[INPUT]
    add eax,eax
%endif
    cmp [STAGED],rax
    jne .close
    cmp [EVENT+56],rax
    jne .close
%endif
    mov edx,eax
    mov esi,delivered_log
    inc qword [COMMIT]
.close:
    mov qword [STAGED],0
    mov qword [ACTIVE],0
    inc qword [STAMP]
    mov byte [CURRENT],1
    mov [INPUT],edx
    mov [FINAL],rdx
    mov rdi,rsi
    call puts64
    mov rax,[FINAL]
    call hex64
    mov rdi,eol
    jmp puts64

scalar_ok db 'USER ACCEPT VECTOR=',0
default_log db 'IPC DEFAULT INPUT=',0
delivered_log db 'IPC DELIVER INPUT=',0
