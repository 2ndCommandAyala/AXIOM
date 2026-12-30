; Seed 10. Local QEMU COM1 only. All three tasks have been torn down.
; The rule in use is a finite table, not evaluator code. Role bytes
; live / pending / prior / reserved change via one aligned dword store.
%define ROLES 0x100700
%define QUERIES (ROLES+8)
%define CHANGES (ROLES+16)
%define DENIALS (ROLES+24)
%define V1 (ROLES+64)
%define V2 (ROLES+128)
%define INITIAL 0x000001
%define STAGED2 0x000201
%define TRIAL2  0x010002

switch_console:
    cld
    mov edi,ROLES
    xor eax,eax
    mov ecx,24
    rep stosq
    mov dword [ROLES],INITIAL
    xor eax,eax
.base:
    mov [V1+rax],al
    inc eax
    cmp eax,51
    jb .base
    ; Existing Seed 9 delivery is a shadow trial only. Check the actual
    ; receiver as well as the closed grant and version-bound review.
    call check_trial
    jc .ready
    mov edi,V2
    mov esi,RECEIPTS
    mov ecx,51
    rep movsb
    mov dword [ROLES],STAGED2
%ifdef TEST_DAMAGED
    dec byte [V2+50]
%elifdef TEST_OLD_VERSION
    dec qword [RUN_ID]
%elifdef TEST_LOST_RECEIPT
    dec byte [RECEIPTS+50]
%elifdef TEST_CHANGED_TRIAL
    inc qword [HISTORY+128+56]
%endif
.ready:
%ifdef VAULT_LAB
    call vault_load
%endif
    mov edi,operator_tag
    call puts64
    ; Discard any bytes already waiting before arming the console.
.drain:
    mov dx,0x3fd
    in al,dx
    test al,1
    jz .start
    mov dx,0x3f8
    in al,dx
    jmp .drain
.start:
    mov edi,control_tag
    call puts64
.line:
    xor ebx,ebx
    xor ecx,ecx
.wait:
    mov dx,0x3fd
    in al,dx
    test al,0x1e                ; overrun, parity, framing, break
    jz .status
    mov ecx,4                  ; reject entire line
.status:
    test al,1
    jz .wait
    mov dx,0x3f8
    in al,dx
    cmp al,10
    je .parse
    cmp ecx,4
    jae .wait
    inc ecx
    shl ebx,8
    mov bl,al
    jmp .wait
.parse:
    cmp ecx,3
    jne .deny
    cmp ebx,0x583030            ; X00 stop
    je .stop
    cmp ebx,0x413032            ; A02 activate only v2
    je .activate
    cmp ebx,0x523032            ; R02 revoke v2, restore v1
    je .rollback
%ifdef VAULT_LAB
    cmp ebx,0x433030            ; C00 explicitly checkpoint live/prior
    jne .not_save
    call vault_save
    jc .deny
    jmp .ok
.not_save:
%endif
    cmp ebx,0x533030            ; S00 status
    je .ok
    mov eax,ebx
    shr eax,16
    cmp al,'Q'
    jne .deny
    movzx esi,bh
    sub esi,'0'
    cmp esi,5
    ja .deny
    movzx eax,bl
    sub eax,'0'
    cmp eax,9
    ja .deny
    imul esi,10
    add esi,eax
    cmp esi,50
    ja .deny
    ; Queries never index using an unchecked selector or address.
    cmp dword [ROLES],TRIAL2
    je .trial
    cmp dword [ROLES],INITIAL
    je .original
    cmp dword [ROLES],STAGED2
    jne .deny
.original:
    call check_base
    jc .deny
    movzx ebp,byte [V1+rsi]
    jmp .answer
.trial:
    call check_table
    jnc .use
    ; Reject a damaged live table and answer from the verified prior.
    call restore_base
    jc .deny
    jmp .original
.use:
    movzx ebp,byte [V2+rsi]
.answer:
    inc qword [QUERIES]
    mov edi,answer_tag
    jmp .reply
.activate:
    cmp dword [ROLES],STAGED2
    jne .deny
    call check_base
    jc .cancel
    call check_trial
    jc .cancel
    call check_table
    jc .cancel
    mov dword [ROLES],TRIAL2
    inc qword [CHANGES]
%ifdef TEST_LIVE_DAMAGE
    dec byte [V2+50]
%elifdef TEST_PRIOR_DAMAGE
    inc byte [V1+50]
%endif
    jmp .ok
.cancel:
    mov dword [ROLES],INITIAL
    jmp .deny
.rollback:
    cmp dword [ROLES],TRIAL2
    jne .deny
    call restore_base
    jc .deny
.ok:
    mov edi,ok_tag
    jmp .state
.deny:
    inc qword [DENIALS]
    mov edi,no_tag
.state:
    xor ebp,ebp
.reply:
    call puts64
    mov ecx,3
    mov edi,ROLES
.role:
    mov al,[rdi]
    add al,'0'
    call put64
    inc edi
    loop .role
    mov al,' '
    call put64
    mov eax,ebp
    xor edx,edx
    mov ebx,10
    div ebx
    push rdx
    xor edx,edx
    div ebx
    push rdx
    add al,'0'
    call put64
    pop rax
    add al,'0'
    call put64
    pop rax
    add al,'0'
    call put64
    mov edi,eol
    call puts64
    jmp .line
.stop:
    ret

restore_base:
    call check_base
    jc .failed
    mov dword [ROLES],INITIAL
    inc qword [CHANGES]
.failed:
    ret
check_base:
    mov ecx,51
.next:
    lea eax,[rcx-1]
    cmp al,[V1+rax]
    jne .bad
    loop .next
    clc
    ret
.bad:
    stc
    ret
check_table:
    mov ecx,51
.next:
    mov al,[V2+rcx-1]
    cmp al,[contract+rcx-1]
    jne .bad
    loop .next
    clc
    ret
.bad:
    stc
    ret
check_trial:
    cmp qword [COMMIT],1
    jne .bad
    cmp qword [ACTIVE],0
    jne .bad
    cmp qword [STAMP],3
    jne .bad
    cmp qword [EPOCH],2
    jne .bad
    cmp qword [RUN_ID],2
    jne .bad
    cmp qword [REVIEW_FRAME+56],2
    jne .bad
    cmp qword [SEEN],51
    jne .bad
    cmp qword [POISON],0
    jne .bad
    cmp qword [HISTORY+128],RETURN_VECTOR
    jne .bad
    cmp qword [HISTORY+128+40],UTOP
    jne .bad
    movzx eax,byte [contract+WORK]
    cmp [HISTORY+128+120],rax
    jne .bad
    add eax,eax
    cmp [HISTORY+128+56],rax
    jne .bad
    mov ecx,51
.scan:
    mov al,[RECEIPTS+rcx-1]
    cmp al,[SAMPLES+rcx-1]
    jne .bad
    cmp al,[contract+rcx-1]
    jne .bad
    loop .scan
    clc
    ret
.bad:
    stc
    ret

%ifdef VAULT_LAB
operator_tag db 'SHADOW DONE / Q00..50 S00 A02 R02 C00 X00 / LF',13,10,0
%else
operator_tag db 'SHADOW DONE / Q00..50 S00 A02 R02 X00 / LF',13,10,0
%endif
control_tag db 'CONTROL',13,10,0
ok_tag db 'OK ',0
no_tag db 'NO ',0
answer_tag db 'Y ',0
