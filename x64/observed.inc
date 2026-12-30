; One bounded serial session. The monitor verifies shape, not the correct
; decision. Only an external scorer can qualify the returned proposals.
%define OBS_FRAME 0x100500
%define OBS_COUNT (OBS_FRAME+4)
%define OBS_RET 0x100a00
%define OBS_EVENTS (USTACK+16)
%define OBS_OUT (USTACK+1280)
%define OBS_MAX 400

obs_clear:
    mov edi,OBS_FRAME
    mov ecx,(OBS_RET+OBS_MAX-OBS_FRAME)/8
    xor eax,eax
    rep stosq
    ret

obs_read:
    call obs_clear
    mov edi,obs_ready
    call puts64
    mov r9d,4000000             ; shared poll limit for the entire frame
    mov edi,OBS_FRAME
    mov ecx,6
    xor ebx,ebx
    call .bytes
    cmp dword [OBS_FRAME],'AX30'
    jne fail_task
    movzx ecx,word [OBS_COUNT]
    test ecx,ecx
    jz fail_task
    cmp ecx,OBS_MAX
    ja fail_task
    imul ecx,ecx,3
    call .bytes
    call .byte
    cmp al,bl
    jne fail_task
    call .byte
    cmp al,10
    jne fail_task
    ret
.bytes:
    call .byte
    stosb
    add bl,al
    loop .bytes
    ret
.byte:
    mov dx,0x3fd
.wait:
    dec r9d
    jz fail_task
    in al,dx
    test al,0x1e                ; break, framing, parity, overrun
    jnz fail_task
    test al,1
    jz .wait
    mov dx,0x3f8
    in al,dx
    ret

obs_stage:
    movzx ecx,word [OBS_COUNT]
    mov [INPUT],ecx
    imul ecx,ecx,3
    mov esi,OBS_FRAME+6
    mov edi,OBS_EVENTS
    rep movsb
    ret

obs_capture:
    mov edi,OBS_RET
    mov esi,OBS_OUT
    movzx ecx,word [OBS_COUNT]
    rep movsb
    ret

obs_return:
    movzx ecx,word [OBS_COUNT]
    cmp rcx,[EVENT+56]
    jne rejected
    mov esi,OBS_RET
.check:
    lodsb
    sub al,'0'
    cmp al,5
    ja rejected
    loop .check
    mov byte [PROOF],1          ; structural acceptance, never an oracle
    mov edi,obs_shape
    jmp task_log

obs_finish:
    cmp byte [PROOF],1
    jne fail_task
    mov edi,obs_result
    call puts64
    movzx ecx,word [OBS_COUNT]
    mov esi,OBS_RET
.send:
    lodsb
    call put64
    loop .send
    mov edi,eol
    call puts64
    mov edi,returned_text
    call puts64
    mov esp,STACK_TOP
    jmp park

obs_ready db 'OBS READY',13,10,0
obs_shape db 'USER FRAME VECTOR=',0
obs_result db 'ACTIONS ',0
