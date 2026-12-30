; Only in the disposable journal lab. A confirmed input occupies an even
; slot; its result occupies the next odd slot. Never restore permissions.
%define PAY45    0x117000
%define SEAL45   0x117200
%define NEW45    0x117400
%define INV45    0x117600
%define DIRTY45  (DONE44+4)
%define SCAN45   (DONE44+8)
%define AGAIN45  (DONE44+12)
%define EDIT45   0x117a10
%define LEN45    0x117a11
%define LINE45   0x117a20
%define PARSED45 0x117a40
%define ROW45    0x117a60
%define CACHE45  0x117b00          ; 16 x 80 reserved, first 72 significant
%define ID45     0xdfe0
%define FIELD45  48
%define WIDTH45  24
%define MAX45    16

; RSI -> 24 canonical ASCII bytes. Only literal 0..9 and single spaces
; in these exact positions. Decode into scratch, not a live task page.
parse45:
    xor ecx,ecx
.char:
    mov al,[rsi+rcx]
    cmp byte [format45+rcx],' '
    jne .digit
    cmp al,' '
    jne .bad
    jmp .next
.digit:
    sub al,'0'
    cmp al,9
    ja .bad
.next:
    inc ecx
    cmp ecx,WIDTH45
    jb .char
    cmp word [rsi],'00'
    je .bad
    lea edx,[rsi+3]
    mov edi,PARSED45
    mov ecx,4
.job:
    mov al,[rdx]
    sub al,'1'
    cmp al,7
    ja .bad
    inc al
    stosb
    movzx eax,byte [rdx+2]
    sub eax,'0'
    imul eax,10
    add al,[rdx+3]
    sub al,'1'
    cmp al,19
    ja .bad
    inc al
    stosb
    add edx,5
    loop .job
    mov al,[rsi+23]
    sub al,'0'
    cmp al,2
    ja .bad
    stosb
    clc
    ret
.bad:
    stc
    ret

; Reject any previously admitted ID, including different work with that ID.
unused45:
    mov ax,[rsi]
    xor ecx,ecx
.loop:
    cmp ecx,[DONE44]
    jae .ok
    imul edi,ecx,80
    cmp ax,[CACHE45+FIELD45+rdi]
    je .dup
    add ecx,2
    jmp .loop
.dup:
    stc
    ret
.ok:
    clc
    ret

last45:
    imul esi,[DONE44],80
    add esi,CACHE45-80
    ret

; Construct a pair from RSI=line, EDX=claimed result (zero for input).
; No executable code is loaded from the disk. Validate historical choices
; against this rule and the saved row, not the current operator selection.
pair45:
    xor eax,eax
    mov edi,NEW45
    mov ecx,64
    rep stosq
    mov rax,'AX45IN01'
    mov [NEW45],rax
    mov eax,[DONE44]
    cmp eax,MAX45
    jae desk_halt
    mov [NEW45+8],al
    and al,1
    mov [NEW45+9],al
    mov [NEW45+12],edx
    mov edi,NEW45+FIELD45
    mov ecx,3
    rep movsq
    mov edi,NEW45+16
    mov esi,ID45
    mov ecx,4
    rep movsq
    mov esi,NEW45+FIELD45
    call parse45
    jc desk_halt
    test byte [DONE44],1
    jnz .result
    call unused45
    jc desk_halt
    cmp dword [NEW45+12],0
    jne desk_halt
    jmp .seal
.result:
    call last45
    add esi,FIELD45
    mov edi,NEW45+FIELD45
    mov ecx,3
    repe cmpsq
    jne desk_halt
    cmp dword [NEW45+12],0       ; explicit arrival
    je .seal
    mov eax,0x200               ; bound outside contract
    cmp byte [PARSED45+8],1
    jne .compare
    mov edi,PARSED45
    mov esi,TABLE
    call local_check
    cmp eax,24
    jae desk_halt
    mov ah,1
.compare:
    cmp eax,[NEW45+12]
    jne desk_halt
.seal:
    mov esi,NEW45
    mov edi,INV45
    mov ecx,64
.invert:
    lodsq
    not rax
    stosq
    loop .invert
    ret

; Retain the canonical prefix for a complete comparison before appending.
; Caller has checked ALL bytes of the pair, including reserved zeros.
note45:
    imul edi,[DONE44],80
    add edi,CACHE45
    mov esi,NEW45
    mov ecx,9
    cmp byte [AGAIN45],0
    je .save
    repe cmpsq
%ifdef TWIN_LAB
    jne difference46
%else
    jne desk_halt
%endif
    jmp .row
.save:
    rep movsq
.row:
    mov esi,PARSED45
    mov edi,ROW45
    movsq
    movsb
    inc dword [DONE44]
    mov byte [DIRTY45],0
    ret

boot45:
    mov edi,PAY45
    mov ecx,512
    xor eax,eax
    rep stosq
%ifdef TWIN_LAB
    jmp start46
%endif
scan45:
%ifdef TWIN_LAB
    mov byte [REASON46],1
%endif
    call media_check
    jc desk_halt
%ifdef TWIN_LAB
    mov byte [REASON46],2
%endif
    xor eax,eax
    mov [DONE44],rax
    mov [SCAN45],eax
.read:
    mov r8d,[SCAN45]
    lea r8d,[r8*2+1]
    mov edi,PAY45
    call ata_read
    jc desk_halt
    inc r8d
    mov edi,SEAL45
    call ata_read
    jc desk_halt
    xor eax,eax
    mov edi,SEAL45
    mov ecx,64
    repe scasq
    jne .confirmed
    mov edi,PAY45
    mov ecx,64
    repe scasq
    je .next
    mov eax,[SCAN45]
    cmp eax,[DONE44]
    jne desk_halt
    mov byte [DIRTY45],1
    jmp .next
.confirmed:
    mov eax,[SCAN45]
    cmp eax,[DONE44]
    jne desk_halt
    mov esi,PAY45+FIELD45
    mov edx,[PAY45+12]
    call pair45
    mov esi,PAY45
    mov edi,NEW45
    mov ecx,128
    repe cmpsq
    jne desk_halt
    call note45
.next:
    inc dword [SCAN45]
    cmp dword [SCAN45],MAX45
    jb .read
    ret

; Save an input or an output, never both in response to one command.
write45:
%ifdef TWIN_LAB
    call recheck46
    jc stale46
%ifdef LEDGER_LAB
    call same49
    call queuegate49
%endif
    mov rax,[DONE44]
%else
    push qword [DONE44]
    mov byte [AGAIN45],1
    call scan45
    mov byte [AGAIN45],0
    pop rax
    cmp rax,[DONE44]
    jne desk_halt
%endif
    cmp eax,MAX45
    jae desk_halt
    test al,1
    jnz .result
    cmp byte [EDIT45],2
    jne desk_halt
    mov esi,LINE45
    xor edx,edx
    jmp .encode
.result:
    cmp byte [EDIT45],0
    jne desk_halt
    call last45
    add esi,FIELD45
    mov edx,[TEMP]
    test edx,edx
    setnz al
    cmp byte [MODE],ACTIVE43
    sete cl
    cmp al,cl
    jne desk_halt
.encode:
    call pair45
%ifdef TWIN_LAB
    mov byte [REASON46],3
%endif
    mov r13d,[DONE44]
    lea r13d,[r13*2+1]
    mov r14d,NEW45
    call put_sector
    jc desk_halt
%ifdef TEST_INBOX_PAY
    jmp desk_halt
%endif
    inc r13d
    mov r14d,INV45
    call put_sector
    jc desk_halt
%ifdef TEST_INBOX_SEAL
    jmp desk_halt
%endif
%ifdef TWIN_LAB
    call store46
    mov byte [REASON46],0
%endif
    jmp note45

%include "x64/editor.inc"
format45 db '00 0 00 0 00 0 00 0 00 0'
%ifdef TWIN_LAB
%include "x64/twin.inc"
%else
lab_serial db 'AXIOM45-TEST-0000001'
lab_marker db 'AXIOM45 DISPOSABLE QEMU ONLY'
times 512-($-lab_marker) db 0
%endif
