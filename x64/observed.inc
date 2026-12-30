; One bounded serial session. The monitor verifies shape, not the correct
; decision. Only an external scorer can qualify the returned proposals.
%define OBS_FRAME 0x100500
%define OBS_COUNT (OBS_FRAME+4)
%define OBS_RET 0x100a00
%define OBS_EVENTS (USTACK+16)
%define OBS_OUT (USTACK+1280)
%ifdef MOTION_LAB
%define OBS_MAX 32
%elifdef STREAM_LAB
%define OBS_MAX 200
%define TOTAL_COUNT 0xda64
%else
%define OBS_MAX 400
%endif

%ifdef WITNESS_LAB
%include "x64/witness.inc"
%endif
obs_clear:
%ifdef WITNESS_LAB
    mov edi,WIT_RET
    mov ecx,27                  ; two hundred result bytes and agreement flag
    xor eax,eax
    rep stosq
%endif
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
%ifdef MOTION_LAB
    cmp dword [OBS_FRAME],'AX38'
%elifdef STREAM_LAB
    cmp dword [OBS_FRAME],'AX31'
%ifdef PROGRESS_LAB
    je .recognized
    cmp dword [OBS_FRAME],'AX37'
.recognized:
%endif
%elifdef RANK_LAB
    cmp dword [OBS_FRAME],'AX33'
%else
    cmp dword [OBS_FRAME],'AX30'
%endif
    jne fail_task
    movzx ecx,word [OBS_COUNT]
    test ecx,ecx
    jz fail_task
    cmp ecx,OBS_MAX
    ja fail_task
%ifdef MOTION_LAB
    imul ecx,ecx,5
    inc ecx
%else
    imul ecx,ecx,3
%ifdef STREAM_LAB
    add ecx,6
%endif
%endif
    call .bytes
    call .byte
    cmp al,bl
    jne fail_task
    call .byte
    cmp al,10
    jne fail_task
%ifdef MOTION_LAB
    call motion_init
%elifdef STREAM_LAB
    call stream_prepare
%endif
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

%ifdef MOTION_LAB
%include "x64/motion.inc"
%else
obs_stage:
%ifdef STREAM_LAB
    mov ecx,[TOTAL_COUNT]
%else
    movzx ecx,word [OBS_COUNT]
%endif
    mov [INPUT],ecx
    imul ecx,ecx,3
%ifdef STREAM_LAB
    mov esi,0xdd00              ; reconstructed observations only
%else
    mov esi,OBS_FRAME+6
%endif
    mov edi,OBS_EVENTS
    rep movsb
%ifdef WITNESS_LAB
%ifdef TEST_WIT_HANDOFF
    cmp byte [CURRENT],1
    jne .check
    xor byte [OBS_EVENTS+2],1
.check:
%endif
    mov ecx,[WIT_TOTAL]
    imul ecx,ecx,3
    mov edi,OBS_EVENTS
    mov esi,RAW_INPUT
    repe cmpsb
    jne fail_task
%endif
    ret

obs_capture:
    mov edi,OBS_RET
%ifdef WITNESS_LAB
    cmp byte [CURRENT],0
    je .first
    mov edi,WIT_RET
.first:
%endif
    mov esi,OBS_OUT
%ifdef STREAM_LAB
    mov ecx,[TOTAL_COUNT]
%else
    movzx ecx,word [OBS_COUNT]
%endif
    rep movsb
    ret

obs_return:
%ifdef STREAM_LAB
    mov ecx,[TOTAL_COUNT]
%else
    movzx ecx,word [OBS_COUNT]
%endif
    cmp rcx,[EVENT+56]
    jne rejected
    mov esi,OBS_RET
%ifdef WITNESS_LAB
    cmp byte [CURRENT],0
    je .check
    mov esi,WIT_RET
%endif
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
%ifdef WITNESS_LAB
    cmp byte [CURRENT],0
    je start_witness
    call check_agreement
    mov byte [AGREED],1
%endif
%ifdef STREAM_LAB
    call stream_finish
%else
    mov edi,obs_result
%endif
    call puts64
    movzx ecx,word [OBS_COUNT]
    mov esi,OBS_RET
%ifdef STREAM_LAB
    movzx eax,word [OBS_FRAME+10]
    add esi,eax
%endif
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

%ifdef RANK_LAB
obs_ready db 'RANK READY',13,10,0
%else
obs_ready db 'OBS READY',13,10,0
%endif
obs_shape db 'USER FRAME VECTOR=',0
%ifdef RANK_LAB
obs_result db 'GRADES ',0
%else
obs_result db 'ACTIONS ',0
%endif
%endif ; MOTION_LAB
