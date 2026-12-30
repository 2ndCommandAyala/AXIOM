; Seed 29. Reuse vault_load/vault_save and the guarded primary ATA driver.
; The complete read-only case (events + expected prefix results) is in the
; boot image. The only progress input is the disk, never a host-supplied cut.
%define RESTORED 0xda20
%define LEDGER 0xda30
%define NONZERO 0xda38
%define NEXT_VECTOR 0xda40

; Construct a canonical payload from the fixture. r10 is the offset.
; Never follow a disk-provided address. Only positions 1..length are legal.
encode_record:
    movzx eax,byte [cold_frame]
    test r10,r10
    jz .bad
    cmp r10,rax
    ja .bad
    cmp eax,15
    ja .bad
    mov edi,NEW
    xor eax,eax
    mov ecx,64
    rep stosq
    mov rax,'AX29JOB1'
    mov [NEW],rax
    mov [NEW+8],r10
    mov [NEW+16],r10d
    imul esi,r10d,24
    add esi,cold_expected
    mov edi,NEW+24
    mov ecx,3
    rep movsq
    mov esi,cold_frame
    mov ecx,61
    rep movsb
    clc
    ret
.bad:
    stc
    ret

cold_start:
    movzx eax,byte [cold_frame]
    dec eax
    cmp eax,14
    ja fail_task
    call vault_load
    cmp byte [ENABLED],1
    jne fail_task
    mov rax,[GEN]
    test rax,rax
    jnz .loaded
    ; Do not erase evidence of an unrecognizable or foreign history.
    cmp byte [NONZERO],0
    jne fail_task
    mov esi,initial_state
    mov edi,RESTORED
    mov ecx,2
    rep movsq
    mov qword [LEDGER],1
.loaded:
    cmp al,[cold_frame]
    jb .work
    ; An already complete history must not create another result or write.
    call revoke_user
    mov esp,STACK_TOP
    mov edi,done_tag
    call puts64
    jmp park
.work:
    ret

cold_stage:
    mov eax,[GEN]
    cmp al,[cold_frame]
    jae fail_task
    mov byte [FRAME_IN],1
    mov eax,[cold_frame+1+rax*4]
    mov [FRAME_IN+1],eax
%ifdef TEST_RESTORED
    inc byte [RESTORED+5]
%endif
    ; Check the actual recovered bytes against the protected prefix.
    imul esi,dword [GEN],24
    add esi,cold_expected
    mov rax,[LEDGER]
    cmp rax,[rsi]
    jne fail_task
    add esi,8
    mov edi,RESTORED
    mov ecx,16
    repe cmpsb
    jne fail_task
    mov esi,RESTORED
    mov edi,STATE_IO
    mov ecx,16
    rep movsb
    ret

cold_compare:
    ; Exactly one action. Join it to the actual stored prefix vector.
    mov rax,[EVENT+56]
    sub rax,16
    cmp rax,7
    ja .bad
    mov rdx,[LEDGER]
    shl rdx,4
    or rax,rdx
    imul esi,dword [GEN],24
    add esi,cold_expected+24
    cmp [rsi],rax
    jne .bad
    mov [NEXT_VECTOR],rax
    add esi,8
    mov edi,CANDIDATE
    mov ecx,16
    repe cmpsb
    jne .bad
    xor edx,edx
    clc
    ret
.bad:
    stc
    ret

cold_finish:
    cmp byte [ACCEPTS],1
    jne fail_task
    cmp byte [STAGED_COUNT],1
    jne fail_task
    mov esp,STACK_TOP
    call vault_save
    jc fail_task
    mov byte [SEALED],1
    mov edi,returned_text
    call puts64
    jmp park
done_tag db 'HALT COMPLETE',13,10,0
