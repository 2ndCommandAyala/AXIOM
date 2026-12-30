; Emulator-only, polled ATA primary master. All callers run in ring 0
; with IF clear, after the Seed 10 shadow trial and user page teardown.
%ifdef KEEP_LAB
%define IO_BUF 0x117800
%ifdef BATCH62
; Supervisor page zeroed once by start50. Outside both scratch buffers.
%define RUN62  0x11af80
%define JOBS62 0x11ae00
%endif
%ifdef TWIN_LAB
%define SECOND46 0x117a70
%ifdef SHARED_LAB
; Lane selection is not an ATA device selector. The pool has one
; drive except in Seed 59, which reserves the slave for witness sectors.
%define LANE56  0x11a190
%define TAG56   'AX57SLOT'
%else
%define LANE56  SECOND46
%define TAG56   'AX56LANE'
%endif
%define GATE46   0x117a71
%define REASON46 0x117a72
%define WORK46   0x117a78
%ifdef LEDGER_LAB
%define STORE49  0x119000
%define PC49     STORE49
%define RC49     (STORE49+1)
%define LOOSE49  (STORE49+2)
%define LOG49    (STORE49+16)
%define ACT49    (STORE49+48)
%define FSM49    (STORE49+80)
%define SNAP49   (STORE49+128)
%define IDX49    (STORE49+232)
%define QGAP49   (STORE49+236)
%define CUT49    (STORE49+237)
%define MIN49    (STORE49+238)
%define NEW49    (STORE49+1024)
%define INV49    (STORE49+1536)
%endif
%endif
%else
%define PAY 0xd000
%define SEAL 0xd200
%define NEW 0xd400
%define INV 0xd600
%define IO_BUF 0xd800
%define GEN 0xda00
%define CHOICE 0xda08
%define ENABLED 0xda10
%endif
%define ATA_DATA 0x1f0
%define ATA_STATUS 0x1f7

; Wait for BSY=0, ERR/DF clear and DRQ matching BL. Bound every poll.
ata_wait:
    mov dx,ATA_STATUS
%ifdef COLD_LAB
    ; Keep a finite ceiling even if a virtual write completes slowly.
    mov ecx,4000000
%else
    mov ecx,1000000
%endif
.poll:
    in al,dx
%ifdef TEST_BUSY
    cmp byte [0xda50],4
    jne .real_status
    mov al,0x80                  ; simulated BSY during invalidate flush
.real_status:
%endif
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
%ifdef COLD_LAB
    mov [0xda52],al
    mov [0xda54],ecx
%endif
    stc
    ret
.ok:
    clc
    ret

; r8b = fixed sector 0..4, r9b = command. Program all address bytes.
ata_issue:
    mov dx,0x1f6
    mov al,0xe0
%ifdef TWIN_LAB
    cmp byte [SECOND46],0
    je .role
%ifdef SHARED_LAB
%ifndef PROGRESS59_LAB
    jmp .invalid
%endif
%endif
    cmp byte [SECOND46],1
    jne .invalid
    mov al,0xf0
    jmp .role
.invalid:
    stc
    ret
.role:
%endif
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
%ifdef TWIN_LAB
    cmp byte [SECOND46],0
    je .serial_ok
    mov edi,serial46
.serial_ok:
%endif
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
%ifdef TWIN_LAB
    cmp byte [SECOND46],0
    je .marker_ok
    mov esi,marker46
.marker_ok:
%endif
    mov edi,IO_BUF
%ifdef BATCH62
    mov ecx,126
    repe cmpsd
    jne .fail
    mov rax,[rdi]
    test rax,rax
    jz .fail
    cmp qword [RUN62],0
    je .pin
    cmp rax,[RUN62]
    jne .fail
.pin:
    mov [RUN62],rax
    xor eax,eax
%else
    mov ecx,128
    repe cmpsd
    jne .fail
%endif
    clc
    ret
.fail:
    stc
    ret

; r12d = payload sector (1 or 3); r13d = exact target; r14d = buffer.
; Re-identify before each write. Flush and read back before continuing.
put_sector:
%ifdef ROUTE_LAB
    cmp byte [0x11afff],0
    jne .bad
%elifdef LINK_LAB
    jmp .bad           ; frozen source, no queue or outcome writes
%endif
%ifdef COLD_LAB
    mov byte [0xda50],1          ; identify, command, transfer, flush, read, compare
    mov [0xda51],r13b
%endif
    call media_check
    jc .bad
    lea eax,[r13-1]
%ifdef KEEP_LAB
    ; Only the two sectors at the verified end of this append-only log.
    cmp eax,31
    ja .bad
    shr eax,1
    cmp eax,[DONE44]
    jne .bad
    mov eax,0x117400
    test r13b,1
    jnz .target
    add eax,512
.target:
    cmp eax,r14d
    jne .bad
%else
    cmp eax,3
    ja .bad
%endif
%ifdef PAUSE_LAB
    jmp .issue
; Distinct entry. The decision writer still cannot address sectors 5/6.
.control:
    mov byte [0xda50],1
    mov [0xda51],r13b
    call media_check
    jc .bad
    lea eax,[r13-5]
    cmp eax,1
    ja .bad
    cmp r14d,NEW
    jne .bad
.issue:
%endif
%ifdef LEDGER_LAB
    jmp .issue49
; Separate, narrow entry. Ordinary queue writes cannot address this area.
.ledger:
%ifdef ROUTE_LAB
    cmp byte [0x11afff],0
    jne .bad
%elifdef LINK_LAB
    jmp .bad
%endif
    call media_check
    jc .bad
    movzx eax,byte [SECOND46]
    movzx eax,byte [PC49+rax]
    cmp eax,16
    jae .bad
    cmp eax,[IDX49]
    jne .bad
    lea eax,[rax*2+33]
    mov edx,NEW49
    test r13b,1
    jnz .bound49
    inc eax
    mov edx,INV49
.bound49:
    cmp eax,r13d
    jne .bad
    cmp edx,r14d
    jne .bad
%ifdef ROUTE_LAB
    jmp .issue49          ; already checked as an outcome, not a link receipt
%endif
%ifdef LINK_LAB
%ifdef KEEPER_LAB
.link:
    call media_check
    jc .bad
    ; On the keeper, only a fresh keyboard-confirmed acceptance may
    ; append. On the view, only a committed keeper prefix may be copied.
    mov eax,[0x11a200]          ; COUNT50
    cmp byte [SECOND46],1
    jne .view51
    cmp byte [0x11a688],2       ; MODE50 after preview
    jne .bad
    cmp byte [0x11a68a],0       ; SEEN50
    jne .bad
    cmp eax,[0x11aa00]          ; LOCAL51 count
    jne .bad
    jmp .address51
.view51:
    cmp byte [SECOND46],0
    jne .bad
    mov edx,[0x11aa00]
    cmp edx,eax
    jae .bad
    mov eax,edx
.address51:
%else
.link:
%ifdef ROUTE_LAB
    cmp byte [0x11afff],1
    jne .bad
%endif
    cmp byte [SECOND46],0
    jne .bad
    call media_check
    jc .bad
%ifdef HANDOFF_LAB
    ; Only in send mode while waiting for the exact next receipt.
    cmp byte [0x11afff],1
    jne .bad
    cmp byte [0x119800+1672],1
    jne .bad
    cmp byte [0x119800+1674],0
    jne .bad
    mov eax,[0x119800+512]
    cmp eax,[0x119800+1664]
    jae .bad
    cmp eax,16
    jae .bad
%else
    mov eax,[0x11a200]          ; COUNT50, not from the frame
%endif
%endif
    cmp eax,32
    jae .bad
    lea eax,[rax*2+65]
    mov edx,NEW49
    test r13b,1
    jnz .target50
    inc eax
    mov edx,INV49
.target50:
    cmp eax,r13d
    jne .bad
    cmp edx,r14d
    jne .bad
%ifdef HANDOFF_LAB
    jmp .issue60
%endif
%endif
%ifdef DUE_LAB
    jmp .issue49
.due:
    ; Only the secondary test device, two record pairs per round.
    cmp byte [SECOND46],1
    jne .bad
    cmp byte [0x11afff],0
    jne .bad
    call media_check
    jc .bad
    movzx eax,byte [PC49]
    test al,1
    jz .bad
    cmp eax,16
    jae .bad
    cmp al,[RC49]
    jne .bad
    lea eax,[rax*2+63]
    movzx edx,byte [0x11a801]
    cmp edx,1
    ja .bad
    lea eax,[rax+rdx*2]
    mov edx,NEW49
    test r13b,1
    jnz .bound54
    inc eax
    mov edx,INV49
.bound54:
    cmp eax,r13d
    jne .bad
    cmp edx,r14d
    jne .bad
%endif
.issue49:
%ifdef PAIR_LAB
    ; Deny every older writer in this image. The only entry is .pair.
    jmp .bad
%ifdef REUSE_LAB
.swap:
%ifdef HANDOFF_LAB
    cmp byte [0x11afff],0
    jne .bad
%endif
    call media_check
    jc mediafail57
    call authorize58
    jc .bad
%else
.pair:
    call media_check
%ifdef SHARED_LAB
    jc mediafail57
%else
    jc .bad
%endif
    mov rax,TAG56
    cmp [NEW49],rax
    jne .bad
    mov al,[LANE56]
%ifdef SHARED_LAB
    ; Independent of the caller's read/write address calculation:
    ; require the active row pointer, encoded identity and slot to
    ; agree. Require exactly the next legal transition from RAM.
    cmp al,3
    ja .bad
    movzx edx,al
    shl edx,6
    add edx,0x11a000
    cmp edx,ebp
    jne .bad
    cmp byte [NEW49+9],1
    jne .terminal57
    cmp byte [rbp],0
    jne .bad
    jmp .identity57
.terminal57:
    cmp byte [rbp],1
    jne .bad
    mov rdx,[NEW49+12]
    cmp rdx,[rbp+4]
    jne .bad
.identity57:
%endif
    cmp al,[NEW49+8]
    jne .bad
    movzx eax,byte [NEW49+9]
    dec eax
    cmp eax,2
    ja .bad
    test eax,eax
    setnz al
    lea eax,[rax*2+1]
%ifdef SHARED_LAB
    movzx edx,byte [NEW49+8]
    lea eax,[rax+rdx*4]      ; only LBAs 1..16, including the seals
%endif
    mov edx,NEW49
    test r13b,1
    jnz .bound56
    inc eax
    mov edx,INV49
.bound56:
    cmp eax,r13d
    jne .bad
    cmp edx,r14d
    jne .bad
%endif
%endif
%endif
%ifdef HANDOFF_LAB
.issue60:
%endif
    mov r8d,r13d
    mov r9b,0x30
%ifdef COLD_LAB
    mov byte [0xda50],2
%endif
    call ata_issue
    jc .bad
    mov dx,ATA_DATA
    mov esi,r14d
    mov ecx,256
    rep outsw
%ifdef COLD_LAB
    mov byte [0xda50],3
%endif
    xor ebx,ebx
    call ata_wait
    jc .bad
%ifdef COLD_LAB
    mov byte [0xda50],4
%endif
    mov al,0xe7
    out dx,al
    call ata_wait
    jc .bad
%ifdef COLD_LAB
    mov byte [0xda50],5
%endif
    mov edi,IO_BUF
    call ata_read
    jc .bad
%ifdef COLD_LAB
    mov byte [0xda50],6
%endif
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

%ifdef INBOX_LAB
%include "x64/inbox.inc"
%elifdef KEEP_LAB
%include "x64/keep.inc"
%else
%ifdef STREAM_LAB
%include "x64/stream.inc"
%elifdef COLD_LAB
%include "x64/cold.inc"
%else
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

%endif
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
%ifdef COLD_LAB
    mov edi,PAY
    mov ecx,128
    xor eax,eax
    repe scasq
    je .pristine
    mov byte [NONZERO],1
.pristine:
%endif
    mov ecx,64
.sealed:
    mov rax,[PAY+rcx*8-8]
    not rax
    cmp rax,[SEAL+rcx*8-8]
    jne .next
    loop .sealed
%ifdef STREAM_LAB
    call select_stream
%else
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
%ifdef COLD_LAB
    mov rax,[PAY+24]
    mov [LEDGER],rax
    mov esi,PAY+32
    mov edi,RESTORED
    mov ecx,2
    rep movsq
%endif
%endif
.next:
    add r12d,2
    cmp r12d,3
    je .slot
    mov byte [ENABLED],1
%ifndef COLD_LAB
    ; A fresh candidate can be staged by this boot's trial, never
    ; by the journal. Only a valid active v2 selection changes live.
    cmp dword [CHOICE],TRIAL2
    jne .report
    mov dword [ROLES],TRIAL2
.report:
%endif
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
%ifdef STREAM_LAB
    mov r11d,[TOTAL]
%elifdef COLD_LAB
    mov r11d,r10d
%else
    mov r11d,[ROLES]
    cmp r11d,STAGED2
    jne .pack
    mov r11d,INITIAL
.pack:
%endif
    call encode_record
    jc .deny
%ifdef WITNESS_LAB
%ifdef TEST_PACK_ACTION
    xor byte [NEW+25],1
%elifdef TEST_PACK_INPUT
    xor byte [NEW+24],1
%elifdef TEST_PACK_COUNT
    inc byte [NEW+16]
%elifdef TEST_POST_COMPARE
    xor byte [OBS_RET],1
%endif
    call check_packed
%endif
%ifndef STREAM_LAB
%ifdef COLD_LAB
    ; Persist the task's verified output, not the reference fixture.
    mov rax,[NEXT_VECTOR]
    cmp rax,[NEW+24]
    jne .deny
    mov [NEW+24],rax
    mov esi,SLOTS
    mov edi,NEW+32
    mov ecx,16
    repe cmpsb
    jne .deny
    mov esi,SLOTS
    mov edi,NEW+32
    mov ecx,16
    rep movsb
%endif
%endif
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
%ifdef COLD_LAB
    ; Test-only irreversible park: discard the pending vault_save call.
    mov esp,STACK_TOP
%endif
    mov edi,cut_tag
    call puts64
    jmp park
%ifdef PAUSE_LAB
%include "x64/pause.inc"
lab_serial db 'AXIOM34-TEST-0000001'
%elifdef STREAM_LAB
lab_serial db 'AXIOM31-TEST-0000001'
%elifdef COLD_LAB
lab_serial db 'AXIOM29-TEST-0000001'
%else
lab_serial db 'AXIOM11-TEST-0000001'
%endif
gen_tag db 'RECOVERY GEN=',0
off_tag db 'RECOVERY OFFLINE',13,10,0
cut_tag db 'HALT CUT',13,10,0
%ifdef PAUSE_LAB
lab_marker db 'AXIOM34 DISPOSABLE QEMU ONLY'
%elifdef STREAM_LAB
lab_marker db 'AXIOM31 DISPOSABLE QEMU ONLY'
%elifdef COLD_LAB
lab_marker db 'AXIOM29 DISPOSABLE QEMU ONLY'
%else
lab_marker db 'AXIOM11 DISPOSABLE QEMU ONLY'
%endif
times 512-($-lab_marker) db 0
%endif
