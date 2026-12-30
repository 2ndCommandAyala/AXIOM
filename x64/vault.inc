; Emulator-only, polled ATA primary master. All callers run in ring 0
; with IF clear, after the Seed 10 shadow trial and user page teardown.
%define PAY 0xd000
%define SEAL 0xd200
%define NEW 0xd400
%define INV 0xd600
%define IO_BUF 0xd800
%define GEN 0xda00
%define CHOICE 0xda08
%define ENABLED 0xda10
%define ATA_DATA 0x1f0
%define ATA_STATUS 0x1f7

; Wait for BSY=0, ERR/DF clear and DRQ matching BL. Bound every poll.
ata_wait:
    mov dx,ATA_STATUS
    mov ecx,1000000
.poll:
    in al,dx
    cmp al,0xff
    je .bad
    test al,al
    jz .bad
    test al,0x80
    jnz .again
    test al,0x21
    jnz .bad
    and al,8
    cmp al,bl
    je .ok
.again:
    loop .poll
.bad:
    stc
    ret
.ok:
    clc
    ret

; r8b = fixed sector 0..4, r9b = command. Program all address bytes.
ata_issue:
    mov dx,0x1f6
    mov al,0xe0
    out dx,al
    mov dx,0x3f6
    in al,dx
    in al,dx
    in al,dx
    in al,dx
    xor ebx,ebx
    call ata_wait
    jc .bad
    mov dx,0x1f2
    mov al,1
    out dx,al
    inc dx
    mov al,r8b
    out dx,al
    inc dx
    xor eax,eax
    out dx,al
    inc dx
    out dx,al
    mov dx,ATA_STATUS
    mov al,r9b
    out dx,al
    mov bl,8
    jmp ata_wait
.bad:
    ret
ata_read:
    mov r9b,0x20
ata_fetch:
    call ata_issue
    jc .out
    mov dx,ATA_DATA
    mov ecx,256
    rep insw
    xor ebx,ebx
    call ata_wait
.out:
    ret

; Check exact ATA serial, LBA28 capacity and all 512 marker bytes.
; No user-controlled addresses or data are accepted as ATA parameters.
media_check:
    xor r8d,r8d
    mov r9b,0xec
    mov edi,IO_BUF
    call ata_fetch
    jc .fail
    cmp dword [IO_BUF+120],2048
    jne .fail
    mov esi,IO_BUF+20
    mov edi,lab_serial
    mov ecx,10
.serial:
    lodsw
    xchg al,ah
    scasw
    jne .fail
    loop .serial
    mov edi,IO_BUF
    call ata_read
    jc .fail
    mov esi,lab_marker
    mov edi,IO_BUF
    mov ecx,128
    repe cmpsd
    jne .fail
    clc
    ret
.fail:
    stc
    ret

; r12d = payload sector (1 or 3); r13d = exact target; r14d = buffer.
; Re-identify before each write. Flush and read back before continuing.
put_sector:
    call media_check
    jc .bad
    lea eax,[r13-1]
    cmp eax,3
    ja .bad
    mov r8d,r13d
    mov r9b,0x30
    call ata_issue
    jc .bad
    mov dx,ATA_DATA
    mov esi,r14d
    mov ecx,256
    rep outsw
    xor ebx,ebx
    call ata_wait
    jc .bad
    mov al,0xe7
    out dx,al
    call ata_wait
    jc .bad
    mov edi,IO_BUF
    call ata_read
    jc .bad
%ifdef TEST_BAD_READBACK
    ; Force a mismatch after flushing the first (invalidation) write.
    xor byte [IO_BUF+511],1
%endif
    mov esi,r14d
    mov edi,IO_BUF
    mov ecx,128
    repe cmpsd
    jne .bad
    clc
    ret
.bad:
    stc
    ret

; Build a canonical record from verified RAM, never from disk code.
; r10 = generation, r11d = INITIAL or TRIAL2. V1 always present.
encode_record:
    call check_base
    jc .bad
    cmp r11d,INITIAL
    je .build
    cmp r11d,TRIAL2
    jne .bad
    call check_trial
    jc .bad
    call check_table
    jc .bad
.build:
    xor eax,eax
    mov edi,NEW
    mov ecx,64
    rep stosq
    mov rax,'AX11TAB1'
    mov [NEW],rax
    mov [NEW+8],r10
    mov [NEW+16],r11d
    mov esi,V1
    mov edi,NEW+32
    mov ecx,51
    rep movsb
    cmp r11d,INITIAL
    je .ok
    mov esi,V2
    mov edi,NEW+96
    mov ecx,51
    rep movsb
.ok:
    clc
    ret
.bad:
    stc
    ret

vault_load:
    mov edi,PAY
    xor eax,eax
    mov ecx,512
    rep stosq
    call media_check
    jc .off
    mov r12d,1
.slot:
    mov r8d,r12d
    mov edi,PAY
    call ata_read
    jc .off
    inc r8d
    mov edi,SEAL
    call ata_read
    jc .off
    mov ecx,64
.sealed:
    mov rax,[PAY+rcx*8-8]
    not rax
    cmp rax,[SEAL+rcx*8-8]
    jne .next
    loop .sealed
    mov r10,[PAY+8]
    cmp r10,[GEN]
    jbe .next
    ; Odd generations belong only to pair 1, even to pair 3.
    mov eax,r10d
    and eax,1
    add eax,eax
    add eax,r12d
    cmp eax,3
    jne .next
    mov r11d,[PAY+16]
    call encode_record
    jc .next
    mov edi,PAY
    mov esi,NEW
    mov ecx,64
    repe cmpsq
    jne .next
    mov [GEN],r10
    mov [CHOICE],r11d
.next:
    add r12d,2
    cmp r12d,3
    je .slot
    mov byte [ENABLED],1
    ; A fresh candidate can be staged by this boot's trial, never
    ; by the journal. Only a valid active v2 selection changes live.
    cmp dword [CHOICE],TRIAL2
    jne .report
    mov dword [ROLES],TRIAL2
.report:
    mov edi,gen_tag
    call puts64
    mov rax,[GEN]
    call hex64
    mov edi,eol
    jmp puts64
.off:
    mov qword [GEN],0
    mov dword [CHOICE],0
    mov edi,off_tag
    jmp puts64

vault_save:
    cmp byte [ENABLED],1
    jne .deny
    mov r10,[GEN]
    inc r10
    jz .deny
    mov r11d,[ROLES]
    cmp r11d,STAGED2
    jne .pack
    mov r11d,INITIAL
.pack:
    call encode_record
    jc .deny
    mov r12d,1
    test r10b,1
    jnz .start
    mov r12d,3
.start:
    mov edi,INV
    xor eax,eax
    mov ecx,64
    rep stosq
    lea r13d,[r12+1]
    mov r14d,INV
    call put_sector
    jc .fault
%ifdef TEST_CUT1
    jmp cut_power
%endif
    mov r13d,r12d
    mov r14d,NEW
    call put_sector
    jc .fault
%ifdef TEST_CUT2
    jmp cut_power
%endif
    mov ecx,64
.invert:
    mov rax,[NEW+rcx*8-8]
    not rax
    mov [INV+rcx*8-8],rax
    loop .invert
    inc r13d
    mov r14d,INV
    call put_sector
    jc .fault
%ifdef TEST_CUT3
    jmp cut_power
%endif
    mov [GEN],r10
    mov [CHOICE],r11d
    clc
    ret
.fault:
    mov byte [ENABLED],0
.deny:
    stc
    ret

cut_power:
    mov edi,cut_tag
    call puts64
    jmp park
lab_serial db 'AXIOM11-TEST-0000001'
gen_tag db 'RECOVERY GEN=',0
off_tag db 'RECOVERY OFFLINE',13,10,0
cut_tag db 'HALT CUT',13,10,0
lab_marker db 'AXIOM11 DISPOSABLE QEMU ONLY'
times 512-($-lab_marker) db 0
