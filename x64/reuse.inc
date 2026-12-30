; Seed 58. Three fixed sectors per slot, one reserved. A = pending,
; B = terminal, C = complement of the one selected record. A successor
; always prepares the inactive bank. C never grants permission.
%define GEN58    rbp+36
%define PRIOR58  rbp+40
%define EDIT58   rbp+56
%define VERSION58 (SCR56+16)
%define BEFORE58  (SCR56+20)
%ifdef PROGRESS59_LAB
%define TAG58    'AX59WORK'
%include "x64/progress59.inc"
%else
%define TAG58    'AX58SWAP'
%endif

; Validate one canonical 16-byte job, including all padding. ESI points
; to kind, timestamp, four observations and (only if done) four results.
job58:
    mov eax,[rsi]
    dec eax
    cmp eax,2
    ja .bad
    cmp dword [rsi+4],12
    jb .bad
    cmp dword [rsi+4],3155759996
    ja .bad
    test dword [rsi+8],0xfcfcfcfc
    jnz .bad
    cmp byte [rsi],3
    je .done
    cmp dword [rsi+12],0
    jne .bad
    clc
    ret
.done:
    xor ecx,ecx
.loop:
    movzx edx,byte [rsi+8+rcx]
    mov al,[first58+rdx]
    cmp al,[rsi+12+rcx]
    jne .bad
    inc ecx
    cmp ecx,4
    jb .loop
    clc
    ret
.bad:
    stc
    ret
first58 db '2330'

; EDI points to an entire 512-byte record. Preserve the base in R8.
valid58:
    mov r8d,edi
    mov rax,TAG58
    cmp [rdi],rax
    jne .bad
    movzx eax,byte [LANE56]
    cmp eax,[rdi+8]
    jne .bad
    cmp dword [rdi+12],0
    je .bad
    lea esi,[rdi+16]
    call job58
    jc .bad
    mov al,[r8+16]
    cmp al,[r8+511]             ; transition tag repeated at last byte
    jne .bad
    cmp dword [r8+12],1
    je .first
    lea esi,[r8+32]
    cmp byte [rsi],2
    jb .bad
    call job58
    jc .bad
    jmp .padding
.first:
    mov rax,[r8+32]
    or rax,[r8+40]
    jnz .bad
.padding:
    lea edi,[r8+48]
    xor eax,eax
    mov ecx,463
    repe scasb
    jne .bad
    clc
    ret
.bad:
    stc
    ret

scan56:
%ifdef PROGRESS59_LAB
    call read59
%endif
    call media_check
    jc mediafail57
    movzx r8d,byte [LANE56]
    cmp r8d,3
    ja stop50
    lea r8d,[r8*4+1]
    mov edi,PAY45
    call ata_read
    jc .bad
    inc r8d
    mov edi,SEAL45
    call ata_read
    jc .bad
    inc r8d
    mov edi,IO_BUF
    call ata_read
    jc .bad
    xor eax,eax
    mov edi,SCR56
    mov ecx,9
    rep stosd
    mov edi,IO_BUF
    mov ecx,64
    repe scasq
    jne .committed
    ; Missing commit with non-empty media is not a fresh slot.
    mov edi,PAY45
    mov ecx,128
    repe scasq
    jne .bad
%ifdef PROGRESS59_LAB
    mov edi,WBUF59
    mov ecx,64
    repe scasq
    jne .bad
%endif
    clc
    ret
.committed:
    mov edi,IO_BUF
    mov ecx,64
.invert:
    not qword [rdi]
    add edi,8
    loop .invert
    mov edi,IO_BUF
    call valid58
    jc .bad
    mov edi,PAY45
    cmp byte [IO_BUF+16],1
    je .which
    mov edi,SEAL45
.which:
    mov esi,IO_BUF
    mov ecx,64
    repe cmpsq
    jne .bad
    ; A sealed terminal B remains authoritative even while preparing
    ; the next A. A pending A must account for B: never retry a job
    ; when an uncommitted terminal record may already exist.
    cmp byte [IO_BUF+16],1
    jne .copy
    mov edi,SEAL45
    mov eax,[IO_BUF+12]
    dec eax
    jnz .prior
    mov ecx,64
    repe scasq
    jne .bad
    jmp .copy
.prior:
    cmp [SEAL45+12],eax
    jne .bad
    call valid58
    jc .bad
    mov edi,SEAL45+16
    mov esi,IO_BUF+32
    mov ecx,2
    repe cmpsq
    jne .bad
.copy:
%ifdef PROGRESS59_LAB
    call match59
    jc .bad
%endif
    mov esi,IO_BUF+16
    mov edi,SCR56
    mov ecx,2
    rep movsq
    mov eax,[IO_BUF+12]
    stosd
    mov ecx,2
    rep movsq
    clc
    ret
.bad:
    stc
    ret

same56:
    call scan56
    jc quarantine56
    mov esi,SCR56
    mov edi,ebp
    mov ecx,2
    repe cmpsq
    jne quarantine56
    lea edi,[GEN58]
    mov ecx,5
    repe cmpsd
    jne quarantine56
    ret

cache58:
    mov eax,[VERSION58]
    cmp eax,[GEN58]
    je .same
    mov qword [rbp+16],0       ; no grant, exit, count, order or time
    mov dword [rbp+24],0
.same:
    mov byte [EDIT58],0
    mov esi,VERSION58
    lea edi,[GEN58]
    mov ecx,5
    rep movsd
    ret

discard58:
    mov al,[SELECT56]
    call pick56
    cmp byte [EDIT58],1
    jne .end
    mov byte [EDIT58],0
    mov byte [rbp+28],0
    mov dword [rbp+32],0
.end:
    ret
replace58:
    call same56
    cmp dword [GEN58],-1
    je draw56
    mov byte [EDIT58],1
    mov byte [rbp+28],0
    mov dword [rbp+32],0
    jmp draw56
successor58:
    cmp byte [rbp],0
    je .new
    cmp byte [EDIT58],1
    jne stop50
    cmp byte [rbp],2
    jb stop50
.new:
    mov eax,[GEN58]
    inc eax
    jz stop50
    mov [VERSION58],eax
    mov esi,ebp
    mov edi,BEFORE58
    mov ecx,2
    rep movsq
    mov dword [SCR56+12],0
    ret

store56:
    mov edi,NEW49
    xor eax,eax
    mov ecx,64
    rep stosq
    mov rax,TAG58
    mov [NEW49],rax
    movzx r13d,byte [LANE56]
    mov [NEW49+8],r13d
    lea r13d,[r13*4+1]
    mov eax,[VERSION58]
    mov [NEW49+12],eax
    mov edi,NEW49+16
    mov esi,SCR56
    mov ecx,2
    rep movsq
    add esi,4
    mov ecx,2
    rep movsq
    mov al,[SCR56]
    mov [NEW49+511],al
    cmp al,1
    je .payload
    inc r13d
.payload:
    mov edi,INV49
    mov esi,NEW49
    mov ecx,64
.inv:
    lodsq
    not rax
    stosq
    loop .inv
%ifdef TEST_REDIRECT58
    add r13d,4
%endif
%ifdef TEST_STALE58
    dec dword [NEW49+12]
%endif
    mov r14d,NEW49
%ifdef PROGRESS59_LAB
    push r13
    call write59
    pop r13
%ifdef TEST_PROGRESS59
    jmp stop50
%endif
%endif
    call put_sector.swap
    jc quarantine56
%ifdef TEST_AFTER58
%if TEST_AFTER58=1
    jmp stop50
%endif
%endif
    movzx r13d,byte [LANE56]
    lea r13d,[r13*4+3]
%ifdef TEST_COMMIT58
    add r13d,4
%endif
    mov r14d,INV49
    call put_sector.swap
    jc quarantine56
%ifdef TEST_AFTER58
%if TEST_AFTER58=2
    jmp stop50
%endif
%endif
    call install56
    call same56
    jmp reset56

; Inside the media-checking writer. Only the inactive bank, then the
; commitment, for this lane and this legal transition. Re-read the
; intended payload before allowing the commit; validate its complement.
authorize58:
    movzx eax,byte [LANE56]
    cmp eax,3
    ja .bad
    shl eax,6
    add eax,LEFT56
    cmp eax,ebp
    jne .bad
%ifdef PROGRESS59_LAB
    cmp r14d,WBUF59
    je authorize_claim59
%endif
    mov edi,NEW49
    call valid58
    jc .bad
    movzx r10d,byte [LANE56]
    lea r10d,[r10*4+1]
    mov eax,[GEN58]
    cmp byte [NEW49+16],1
    jne .terminal
    inc eax
    jz .bad
    cmp [NEW49+12],eax
    jne .bad
    cmp byte [rbp],1
    je .bad
    cmp byte [rbp],0
    je .draft
    cmp byte [EDIT58],1
    jne .bad
.draft:
    cmp byte [rbp+28],4
    jne .bad
    mov edx,[rbp+32]
    cmp edx,[NEW49+24]
    jne .bad
    mov esi,ebp
    jmp .prior
.terminal:
    inc r10d
    cmp byte [rbp],1
    jne .bad
    cmp dword [NEW49+16],3
    jne .cancel
    cmp byte [STATUS56],RUN56
    jne .bad
    jmp .check
.cancel:
    cmp byte [STATUS56],RUN56
    je .bad
.check:
    cmp [NEW49+12],eax
    jne .bad
    mov rdx,[rbp+4]
    cmp [NEW49+20],rdx
    jne .bad
    lea esi,[PRIOR58]
.prior:
    mov edi,NEW49+32
    mov ecx,2
    repe cmpsq
    jne .bad
%ifdef PROGRESS59_LAB
    cmp byte [SECOND46],0
    je .primary
    cmp r14d,NEW49
    jne .bad
    jmp target59
.primary:
%endif
    cmp r14d,NEW49
    jne .commit
    cmp r10d,r13d
    jne .bad
    clc
    ret
.commit:
    cmp r14d,INV49
    jne .bad
    movzx eax,byte [LANE56]
    lea eax,[rax*4+3]
    cmp eax,r13d
    jne .bad
    mov r8d,r10d
    mov edi,PAY45
    call ata_read
    jc .bad
    mov esi,PAY45
    mov edi,NEW49
    mov ecx,64
    repe cmpsq
    jne .bad
    mov esi,NEW49
    mov edi,INV49
    mov ecx,64
.checkinv:
    lodsq
    not rax
    scasq
    jne .bad
    loop .checkinv
    clc
    ret
.bad:
    stc
    ret

; Terminal rows remain visible throughout editing; selected prior is
; a checked summary, never a runnable job.
info58:
    mov al,[SELECT56]
    call pick56
    mov edi,AT(16)
    mov ah,0x0e
    mov esi,badinfo58
    cmp byte [STATUS56],BAD56
    je .text
    cmp byte [EDIT58],1
    je .draft
    mov esi,noinfo58
    cmp dword [GEN58],2
    jb .text
    mov esi,prev58
    call text43
    mov eax,[GEN58]
    dec eax
    call number43
    mov ah,0x0e
    mov esi,cancelled58
    cmp byte [PRIOR58],2
    je .text
    mov esi,done58
    call text43
    lea esi,[PRIOR58+12]
    mov ecx,4
.prior:
    movzx eax,byte [rsi]
    inc esi
    mov al,[letters48-'0'+rax]
    mov ah,0x0a
    stosw
    loop .prior
    ret
.draft:
    mov esi,new58
    call text43
    lea esi,[rbp+32]
    movzx ecx,byte [rbp+28]
    jecxz .cursor
.loop:
    lodsb
    add al,'0'
    mov ah,0x0f
    stosw
    loop .loop
.cursor:
    mov ax,0x0b5f
    stosw
    ret
.text:
    jmp text43
prev58 db 'Prior version ',0
cancelled58 db '   CANCELLED',0
done58 db '   DONE    ',0
%ifdef PROGRESS59_LAB
badinfo58 db 'Unconfirmed review. Preserve both disks. No retry or replacement.',0
%else
badinfo58 db 'Record conflict. No replacement allowed.',0
%endif
noinfo58 db 'No prior version. Only an explicit arm can start a review.',0
new58 db 'Replacement draft (D save paused / Esc discard): ',0
