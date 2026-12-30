; Seed 44. Supervisor only. Reconstruct canonical records; never load state
; from saved code, an external cursor, or a recorded choice of rule.
%define PAY44 0x117000
%define SEAL44 0x117200
%define NEW44 0x117400
%define INV44 0x117600
%define DIRTY44 (DONE44+4)
%define SCAN44 (DONE44+8)
%define HASH44 0xdfe0
%define RESULT44 (NEW44+192)
%define SLOTS44 16

; al = historical disposition 0 (arrival) or 1 (checked). Construct the
; exact bytes from the immutable fixture; the caller compares all 512.
record44:
    cmp al,1
    ja desk_halt
    movzx ebp,al
    xor eax,eax
    mov edi,NEW44
    mov ecx,64
    rep stosq
    mov rax,'AX44LOG1'
    mov [NEW44],rax
    mov eax,[DONE44]
    mov [NEW44+8],al
    mov [NEW44+9],bpl
    mov esi,HASH44
    mov edi,NEW44+16
    mov ecx,4
    rep movsq
    imul esi,[DONE44],144
    add esi,RECORDS
    mov ecx,18
    rep movsq
    test ebp,ebp
    jz .seal
    xor ebp,ebp
.order:
    imul edi,ebp,9
    add edi,NEW44+48
    mov esi,TABLE
    call local_check
    cmp eax,24
    jae desk_halt
    mov ah,1
    mov [RESULT44+rbp*4],eax
    inc ebp
    cmp ebp,ROWS44
    jb .order
.seal:
    mov esi,NEW44
    mov edi,INV44
    mov ecx,64
.invert:
    lodsq
    not rax
    stosq
    loop .invert
    ret

; Inspect all slots, including everything beyond the first empty one.
recover44:
    call media_check
    jc desk_halt
    xor eax,eax
    mov [DONE44],rax
    mov [SCAN44],eax
.read:
    mov r8d,[SCAN44]
    lea r8d,[r8*2+1]
    mov edi,PAY44
    call ata_read
    jc desk_halt
    inc r8d
    mov edi,SEAL44
    call ata_read
    jc desk_halt
    xor eax,eax
    mov edi,SEAL44
    mov ecx,64
    repe scasq
    jne .committed
    mov edi,PAY44
    mov ecx,64
    repe scasq
    je .next
    ; Only a single unsealed tail is recoverable. It is NOT a result.
    mov eax,[SCAN44]
    cmp eax,[DONE44]
    jne desk_halt
    mov byte [DIRTY44],1
    jmp .next
.committed:
    mov eax,[SCAN44]
    cmp eax,[DONE44]
    jne desk_halt
    mov al,[PAY44+9]
    call record44
    mov esi,PAY44
    mov edi,NEW44
    mov ecx,128
    repe cmpsq
    jne desk_halt
    inc dword [DONE44]
.next:
    inc dword [SCAN44]
    cmp dword [SCAN44],SLOTS44
    jb .read
    ret

append44:
    ; No disk authority from the task. Revalidate the prefix before writing.
    push qword [DONE44]
    call recover44
    pop rax
    cmp rax,[DONE44]
    jne desk_halt
    cmp eax,SLOTS44
    jae desk_halt
    cmp byte [MODE],ACTIVE43
    sete al
    call record44
    mov esi,RESULT44
    mov edi,TEMP
    mov ecx,8
    repe cmpsq
    jne desk_halt
    mov r13d,[DONE44]
    lea r13d,[r13*2+1]
    mov r14d,NEW44
    call put_sector
    jc desk_halt
%ifdef TEST_KEEP_PAYLOAD
    jmp desk_halt
%endif
    inc r13d
    mov r14d,INV44
    call put_sector
    jc desk_halt
%ifdef TEST_KEEP_SEAL
    jmp desk_halt
%endif
    inc dword [DONE44]
    mov byte [DIRTY44],0
    ret

report44:
    mov edi,AT(15)
    mov esi,progress44
    mov ah,0x0b
    call text43
    mov eax,[DONE44]
    call number43
    mov esi,pending44
    cmp byte [DIRTY44],1
    jne .clean
    mov esi,retry44
.clean:
    cmp dword [DONE44],SLOTS44
    jne .show
    mov esi,full44
.show:
    mov ah,0x0b
    jmp text43
progress44 db 'PAUSED  /  Saved batches: ',0
pending44 db ' of 16. Waiting for a command.',0
retry44 db ' of 16. Unsealed tail; Enter retries.',0
full44 db ' of 16. Complete; writes disabled.',0
lab_serial db 'AXIOM44-TEST-0000001'
lab_marker db 'AXIOM44 DISPOSABLE QEMU ONLY'
times 512-($-lab_marker) db 0
