; Seed 59: one exact snapshot per slot on a separately identified
; virtual slave.  A pending snapshot with a '!' in the last byte is
; an outstanding dispatch, never valid as a cold-start permission.
%define WBUF59 0x11ac00
%define FIRST59 17
%define CLAIM59 33

read59:
    mov byte [SECOND46],1
    call media_check
    jc mediafail57
    movzx r8d,byte [LANE56]
    cmp r8d,3
    ja stop50
    add r8d,FIRST59
    mov edi,WBUF59
    call ata_read
    mov byte [SECOND46],0
    jc mediafail57
    ret

; IO_BUF is the inverted primary seal, now checked against A or B.
; Accept an outstanding claim only during this boot's protected return.
match59:
    cmp byte [STATUS56],RUN56
    jne .compare
    cmp byte [IO_BUF+16],1
    jne .bad
    cmp byte [WBUF59+511],CLAIM59
    jne .bad
    mov byte [WBUF59+511],1
.compare:
    mov edi,WBUF59
    mov esi,IO_BUF
    mov ecx,64
    repe cmpsq
    jne .bad
    clc
    ret
.bad:
    stc
    ret

; R14 selects only the current proposal or a claim prepared directly
; from the validated primary sector. Never address a queue sector here.
write59:
    movzx r13d,byte [LANE56]
    add r13d,FIRST59
%ifdef TEST_REDIRECT59
    inc r13d
%endif
    mov byte [SECOND46],1
    call put_sector.swap
    mov byte [SECOND46],0
    jc quarantine56
    ret

; Called inside the selected lane's driver authorization, after identity
; and pointer checks. The ordinary record path also verifies transition.
target59:
    cmp byte [SECOND46],1
    jne .bad
    movzx eax,byte [LANE56]
    add eax,FIRST59
    cmp eax,r13d
    jne .bad
    clc
    ret
.bad:
    stc
    ret

authorize_claim59:
    call target59
    jc .bad
    cmp byte [STATUS56],ARMED56
    jne .bad
    cmp dword [rbp],1
    jne .bad
    cmp byte [WBUF59+511],CLAIM59
    jne .bad
    mov edi,PAY45
    call valid58
    jc .bad
    mov eax,[GEN58]
    cmp [PAY45+12],eax
    jne .bad
    mov esi,ebp
    mov edi,PAY45+16
    mov ecx,2
    repe cmpsq
    jne .bad
    mov edi,WBUF59
    mov esi,PAY45
    mov ecx,511
    repe cmpsb
    jne .bad
    clc
    ret
.bad:
    stc
    ret

claim59:
    ; same56 left a validated pending A in PAY45. Mark only the
    ; separately retained record, not the source slot.
    mov byte [WBUF59+511],CLAIM59
%ifdef TEST_BAD_CLAIM59
    inc byte [WBUF59+24]
%endif
    mov r14d,WBUF59
    call write59
%ifdef TEST_CLAIM59
    jmp stop50
%endif
%ifdef TEST_LATE59
    add dword [CLOCK56],4
%endif
    call now54
    cmp eax,[rbp+4]
    jb clockfail54
    mov edx,eax
    sub edx,[rbp+4]
    cmp edx,3
    ja quarantine56
    ret
