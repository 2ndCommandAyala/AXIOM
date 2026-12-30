; AX42: only nominal duration and deadline enter each user invocation.
; Header: 4-byte tag, source length, count and batch tag (each u16).
%define AT_ROW 0x100230
%define WINDOW_LOG 0x100500

window_reset:
    mov dword [AT_ROW],0
    mov edi,WINDOW_LOG
    xor eax,eax
    mov ecx,128
    rep stosq
    ret

window_row:
    movzx esi,word [PACKET+4]
    mov eax,[AT_ROW]
    lea esi,[rsi+rax*8+PACKET+10]
    ret

window_validate:
    call window_row
    movzx ecx,word [PACKET+6]
    shl ecx,2
.job:
    lodsb
    dec al
    cmp al,7
    ja fail_task
    lodsb
    dec al
    cmp al,19
    ja fail_task
    loop .job
    ret

window_stage:
    call window_row
    mov word [LREAD+2],104
    mov edi,LREAD+1028
    movsq
    mov esi,permutations
    mov ecx,12
    rep movsq
    ; x is zero from fresh staging. No labels, ordinal or batch ID.
    ret

window_result:
    cmp ecx,24
    jae fail_task
%ifdef TEST_WINDOW_WRONG
    xor ecx,1
%endif
    mov edx,[AT_ROW]
    shl edx,4
    add edx,WINDOW_LOG
    call window_row
    mov rax,[rsi]
    mov [rdx],rax
    mov [rdx+8],cl
    mov al,[AT_ROW]
    mov [rdx+9],al
    mov ax,[PACKET+8]
    mov [rdx+10],ax
    mov al,[EVENT]
    mov [rdx+12],al
    mov al,[EVENT+24]
    mov [rdx+13],al
    mov al,[EVENT+8]
    mov [rdx+14],al
    mov rbx,[rdx+8]
    mov edi,choice
    call puts64
    mov rax,rbx
    call hex64
    mov edi,eol
    call puts64
    inc dword [AT_ROW]
    movzx eax,word [PACKET+6]
    cmp eax,[AT_ROW]
    je .end
    mov dword [INPUT],4
    jmp obs_finish.next
.end:
    mov edi,returned_text
    call puts64
    jmp park
choice db 'ORDER ',0
; All arrangements, no preference or timing information.
permutations:
%assign a 0
%rep 4
%assign b 0
%rep 4
%assign c 0
%rep 4
%if a!=b && b!=c && a!=c
    db a,b,c,6-a-b-c
%endif
%assign c c+1
%endrep
%assign b b+1
%endrep
%assign a a+1
%endrep
