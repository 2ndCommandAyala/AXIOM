; Supervisor-only second vector, isolated from both restricted tasks.
%define WIT_RECORD 0xd400
%define WIT_RET   0x100b00
%define AGREED    0x100bd0
%define RAW_INPUT 0xdd00
%define WIT_TOTAL 0xda64

; Only after a valid first return and page revocation. Discard shape
; acceptance; the next invocation must earn its own normal return.
start_witness:
    cmp byte [CURRENT],0
    jne fail_task
    mov byte [PROOF],0
    mov byte [CURRENT],1
    page UTEXT,3
    page USTACK,3
    call flush
    jmp launch_user

check_agreement:
    cmp byte [CURRENT],1
    jne fail_task
    cmp byte [PROOF],1
    jne fail_task
    mov ecx,[WIT_TOTAL]
    test ecx,ecx
    jz fail_task
    cmp ecx,200
    ja fail_task
    mov esi,OBS_RET
    mov edi,WIT_RET
    repe cmpsb
    jne fail_task
    ret

; Validate the exact packed observation/action bytes and metadata in the
; supervisor staging sector. Preserve r10/r11 for the guarded ATA driver.
check_packed:
    cmp byte [AGREED],1
    jne fail_task
    call check_agreement
    mov rax,'AX31SEQ1'
    cmp [WIT_RECORD],rax
    jne fail_task
    cmp [WIT_RECORD+8],r10
    jne fail_task
    mov ecx,[WIT_TOTAL]
    cmp [WIT_RECORD+16],ecx
    jne fail_task
    mov eax,[OBS_FRAME+6]
    cmp [WIT_RECORD+20],eax
    jne fail_task
    mov esi,WIT_RECORD+24
    mov edi,RAW_INPUT
    mov edx,WIT_RET
.next:
    lodsb
    mov ah,al
    shr al,5
    scasb
    jne fail_task
    mov al,ah
    and al,31
    inc al
    scasb
    jne fail_task
    lodsb
    mov ah,al
    shr al,4
    scasb
    jne fail_task
    mov al,ah
    and al,15
    add al,'0'
    cmp al,[rdx]
    jne fail_task
    inc edx
    loop .next
    mov edi,esi
    mov ecx,WIT_RECORD+512
    sub ecx,edi
    xor eax,eax
    repe scasb
    jne fail_task
    ret
