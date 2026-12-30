; Seed 31, protected history. Loaded by vault.inc at build time.
; d000..dfff is supervisor RW/NX. Up to 200 packed pairs and 600 raw bytes.
%define NONZERO 0xda38
%define ARCHIVE 0xdb00
%define RAW 0xdd00
%define STREAM_ID (OBS_FRAME+6)
%define BASE_POS (OBS_FRAME+10)
%define INCOMING (OBS_FRAME+12)
%define STREAM_LIMIT 200
%define REPEAT_FLAG 0xda60
%define TOTAL 0xda64
%define STREAM_OK 0xda68

; Only called after an exact complementary seal check. A structurally
; inconsistent *sealed* pair is a refusal, not a reason to reformat.
select_stream:
    mov rax,'AX31SEQ1'
    cmp rax,[PAY]
    jne fail_task
    mov r10,[PAY+8]
    test r10,r10
    jz fail_task
    mov r11d,[PAY+16]
    cmp r11d,STREAM_LIMIT
    ja fail_task
    cmp r10,r11
    ja fail_task
    mov eax,r10d
    and eax,1
    lea eax,[r12+rax*2]
    cmp eax,3
    jne fail_task
    mov eax,[STREAM_ID]
    cmp eax,[PAY+20]
    jne fail_task
    lea edi,[PAY+24+r11*2]
    mov ecx,PAY+512
    sub ecx,edi
    xor eax,eax
    repe scasb
    jne fail_task
    ; With two sealed slots, demand consecutive generations, strict
    ; growth, and a byte-identical common observation/decision prefix.
    mov rax,[GEN]
    test rax,rax
    jz .take
    mov ecx,[CHOICE]
    cmp r10,rax
    jb .older
    inc rax
    cmp rax,r10
    jne fail_task
    cmp r11d,ecx
    jbe fail_task
    call .prefix
    jmp .take
.older:
    dec rax
    cmp rax,r10
    jne fail_task
    cmp r11d,ecx
    jae fail_task
    mov ecx,r11d
    call .prefix
    ret
.prefix:
    mov esi,PAY+24
    mov edi,ARCHIVE
    repe cmpsw
    jne fail_task
    ret
.take:
    mov [GEN],r10
    mov [CHOICE],r11d
    mov esi,PAY+24
    mov edi,ARCHIVE
    mov ecx,r11d
    rep movsw
    ret

stream_prepare:
    cmp dword [STREAM_ID],0
    je fail_task
    call vault_load
    cmp byte [ENABLED],1
    jne fail_task
    mov ecx,[CHOICE]
    test ecx,ecx
    jnz .unpack
    cmp byte [NONZERO],0
    jne fail_task
    jmp .request
.unpack:
    mov esi,ARCHIVE
    mov edi,RAW
.next:
    lodsb
    mov edx,eax
    shr al,5
    stosb
    mov eax,edx
    and al,31
    inc al
    stosb
    lodsb
    shr al,4
    cmp al,3
    ja fail_task
    stosb
    loop .next
.request:
    movzx eax,word [BASE_POS]
    movzx ecx,word [OBS_COUNT]
    lea edx,[rax+rcx]
    cmp edx,STREAM_LIMIT
    ja fail_task
    mov esi,INCOMING
    imul ecx,ecx,3
    lea edi,[rax+rax*2+RAW]
    cmp eax,[CHOICE]
    ja fail_task
    jb .retry
%ifdef PROGRESS_LAB
    cmp dword [OBS_FRAME],'AX31' ; an AX37 query must already be on disk
    jne fail_task
%endif
    rep movsb
    mov [TOTAL],edx
    ret
.retry:
    cmp edx,[CHOICE]
    ja fail_task
    repe cmpsb
    jne fail_task
    mov eax,[CHOICE]
    mov [TOTAL],eax
    mov byte [REPEAT_FLAG],1
    ret

; Check recomputed prior actions only *after* normal return and revocation.
; The worker cannot read the archive or supervisor decision buffer.
stream_finish:
    mov ecx,[CHOICE]
    test ecx,ecx
    jz .append
    mov esi,ARCHIVE+1
    mov edi,OBS_RET
.verify:
    mov al,[rsi]
    and al,15
    add al,'0'
    scasb
    jne fail_task
    add esi,2
    loop .verify
    cmp byte [REPEAT_FLAG],1
    jne .append
    mov edi,receipt_tag
    jmp .ready
.append:
%ifdef PROGRESS_LAB
    cmp dword [OBS_FRAME],'AX31'
    jne fail_task
%endif
    call vault_save
    jc fail_task
    mov edi,obs_result
.ready:
    mov byte [STREAM_OK],1
    ret

; Construct the next record from the immutable supervisor input copy
; and the returned action vector. Never persist worker code or pointers.
encode_record:
    mov edi,NEW
    xor eax,eax
    mov ecx,64
    rep stosq
    mov rax,'AX31SEQ1'
    mov [NEW],rax
    mov [NEW+8],r10
    mov [NEW+16],r11d
    mov eax,[STREAM_ID]
    mov [NEW+20],eax
    mov ecx,r11d
    mov esi,RAW
    mov edi,NEW+24
    mov edx,OBS_RET
.pack:
    lodsb
    cmp al,8
    jae .bad
    shl al,5
    mov ah,al
    lodsb
    dec al
    cmp al,32
    jae .bad
    or al,ah
    stosb
    lodsb
    cmp al,3
    ja .bad
    shl al,4
    mov ah,[rdx]
    sub ah,'0'
    or al,ah
    stosb
    inc edx
    loop .pack
    clc
    ret
.bad:
    stc
    ret
receipt_tag db 'RECEIPT ',0
