; Outcomes for one disposable test pair. No device discovery or transport.
; The supervisor owns all buffers and consumes only a contiguous prefix.
start49:
    mov edi,STORE49
    mov ecx,512
    xor eax,eax
    rep stosq
    call scan45
    call compare46
    setc byte [QGAP49]
    call read49
    cmp byte [QGAP49],0
    je .outcomes
    call queuegate49
    jmp prompt46
.outcomes:
    mov al,[PC49]
    cmp al,[RC49]
    je .ok
    jmp prompt49
.ok:
    ret

; The previous queue must have its decision before admitting another.
; A pending queue may still get its checked order. Queue repair must be
; independent of outcome recovery: a single unfinished write at most.
queuegate49:
    movzx eax,byte [PC49]
    cmp al,[RC49]
    jne bad49
    cmp byte [LOOSE49],0
    jne bad49
    mov edx,[DONE44]
    movzx ecx,byte [QGAP49]
    sub edx,ecx
    and edx,0xfffffffe
    cmp edx,eax
    jne bad49
    ret

; Snapshot committed prefixes, never restore permission or an old result.
same49:
    mov esi,STORE49
    mov edi,SNAP49
    mov ecx,10
    rep movsq
    call read49
    mov esi,STORE49
    mov edi,SNAP49
    mov ecx,10
    repe cmpsq
    jne bad49
    ret

read49:
    mov byte [REASON46],9
    xor eax,eax
    mov edi,STORE49
    mov ecx,12
    rep stosq
    mov [IDX49],eax
.slot:
    mov byte [SECOND46],0
    call fetch49
    jz .loose
    ; A nonzero seal is never discarded. Require the complete canonical
    ; payload, even when both devices agree on the same wrong answer.
    mov eax,[IDX49]
    cmp al,[PC49]
    jne bad49
    or al,1
    cmp eax,[DONE44]
    jae bad49
    test byte [IDX49],1
    jnz .result
    mov eax,[IDX49]
    mov edx,[PAY45+96+rax*2]
    mov [LOG49+rax*2],edx
    test edx,0xfcfcfcfc
    jnz bad49
    jmp .canonical
.result:
    call predict49
.canonical:
    call build49
    call exact49
    inc byte [PC49]
    jmp .copy
.loose:
    call empty49
    je .copy
    mov eax,[IDX49]
    cmp al,[PC49]
    jne bad49
    or al,1
    cmp eax,[DONE44]
    jae bad49
    mov byte [LOOSE49],1
.copy:
    mov byte [SECOND46],1
    call fetch49
    jz .unsealed
    mov eax,[IDX49]
    cmp al,[RC49]
    jne bad49
    cmp al,[PC49]
    jae bad49
    call exact49
    inc byte [RC49]
    jmp .next
.unsealed:
    call empty49
    je .next
    ; An interrupted receipt may contain only the matching payload.
    mov eax,[IDX49]
    cmp al,[RC49]
    jne bad49
    cmp al,[PC49]
    jae bad49
    mov esi,PAY45
    mov edi,NEW49
    mov ecx,64
    repe cmpsq
    jne bad49
    mov byte [LOOSE49],2
.next:
    inc dword [IDX49]
    cmp dword [IDX49],16
    jb .slot
    mov byte [SECOND46],0
    movzx eax,byte [PC49]
    mov edx,[DONE44]
    test dl,1
    jnz .previous
    cmp byte [DIRTY45],0
    jne .previous
    sub edx,eax
    cmp edx,2
    ja bad49
    sub al,[RC49]
    cmp al,1
    ja bad49
    jb .ok
    cmp byte [LOOSE49],1
    je bad49
    jmp .ok
.previous:
    call queuegate49
.ok:
    mov byte [REASON46],0
    ret

fetch49:
    mov r8d,[IDX49]
    lea r8d,[r8*2+33]
    mov edi,PAY45
    call ata_read
    jc bad49
    inc r8d
    mov edi,SEAL45
    call ata_read
    jc bad49
    xor eax,eax
    mov edi,SEAL45
    mov ecx,64
    repe scasq
    ret
empty49:
    xor eax,eax
    mov edi,PAY45
    mov ecx,64
    repe scasq
    ret
exact49:
    mov esi,PAY45
    mov edi,NEW49
    mov ecx,128
    repe cmpsq
    jne bad49
    ret

; Reconstruct one round in its recorded order, with state indexed by
; original job, not its position in this round. No saved state is trusted.
predict49:
    mov eax,[IDX49]
    imul edx,eax,80
    movzx edx,byte [CACHE45+12+rdx]
    cmp edx,24
    jae bad49
    lea esi,[TABLE+rdx*4]
    lea ebx,[rax*2-2]
    lea edi,[ACT49+rbx]
    mov ecx,4
.job:
    movzx edx,byte [rsi]
    inc esi
    cmp edx,3
    ja bad49
    lea eax,[rbx+rdx]
    movzx eax,byte [LOG49+rax]
    cmp eax,3
    ja bad49
    movzx r8d,byte [FSM49+rdx]
    lea eax,[r8*4+rax]
    mov r8b,[next48+rax]
    mov [FSM49+rdx],r8b
    mov al,[action48+rax]
    stosb
    loop .job
    ret

; Header, exact canonical queue result (including rule and original line),
; observations in job order, decisions in presentation order. Zero tail.
build49:
    mov edi,NEW49
    xor eax,eax
    mov ecx,64
    rep stosq
    mov rax,'AX49OC01'
    mov [NEW49],rax
    mov eax,[IDX49]
    mov [NEW49+8],eax
    or eax,1
    imul esi,eax,80
    add esi,CACHE45
    mov edi,NEW49+16
    mov ecx,9
    rep movsq
    mov esi,LOG49
    mov edi,NEW49+96
    mov ecx,8
    rep movsq
    mov esi,NEW49
    mov edi,INV49
    mov ecx,64
.invert:
    lodsq
    not rax
    stosq
    loop .invert
    ret

check49:
    call recheck46
    jc stale46
    cmp byte [DIRTY45],0
    jne bad49
    call same49
    movzx eax,byte [PC49]
    cmp al,[RC49]
    jne bad49
    cmp eax,16
    jae bad49
    mov [IDX49],eax
    ret

checkraw49:
    movzx ecx,byte [N48]
    mov esi,LOG49
    mov edi,RAW48
    repe cmpsb
    jne bad49
    ret

save49:
    mov al,[LEN48]
    cmp al,[N48]
    jne invalid48
    call check49
    lea edx,[rax+2]
    cmp edx,[DONE44]
    jne bad49
    mov edx,[RAW48+rax*2]
    test edx,0xfcfcfcfc
    jnz bad49
    mov [LOG49+rax*2],edx
    call checkraw49
    call append49
    jmp begin48

commit49:
    call check49
    inc eax
    cmp eax,[DONE44]
    jne bad49
    call checkraw49
    call predict49
    mov edi,ACT49
    mov esi,FINAL48
    mov ecx,4
    repe cmpsq
    jne bad49
    call append49
    ret

append49:
    call build49
    mov byte [CUT49],0
    mov byte [SECOND46],0
    call store49
    inc byte [PC49]
    mov byte [SECOND46],1
    call store49
    inc byte [RC49]
    mov byte [SECOND46],0
    mov byte [LOOSE49],0
    call recheck46
    jc bad49
    cmp byte [DIRTY45],0
    jne bad49
    jmp same49

store49:
    mov byte [REASON46],3
    mov r13d,[IDX49]
    lea r13d,[r13*2+33]
    mov r14d,NEW49
    call sector49
    inc r13d
    mov r14d,INV49
sector49:
    call put_sector.ledger
    jc desk_halt
%ifdef TEST_SAVE49
    inc byte [CUT49]
    cmp byte [CUT49],TEST_SAVE49
    je desk_halt
%endif
    ret

bad49:
    mov byte [REASON46],9
    jmp desk_halt
