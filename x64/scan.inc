; Shared ring-3 driver. Seed 21 returns (next << 8) | symbol; Seed 22
; returns the next position in R13 and a state/output pair in AX.
; EDI is the current byte offset, not an index into a position list.
; R12 is the evaluator bound, R15 the cumulative read/operation count.
    mov r14d,0x2151
%ifdef TEST_ORDER_STALE
    mov byte [STATE_BYTE],1
%elifdef TEST_ORDER_OVERSIZE
    bts eax,12
%elifdef TEST_ORDER_HIGH
    bts r13,32
%elifdef TEST_ORDER_MID
    cmp edi,6
    jne .uncorrupted
    inc byte [STATE_BYTE]
.uncorrupted:
%endif
%ifdef TEST_CURSOR_EARLY
    cmp edi,6
    je .send_packet
%elifdef TEST_CURSOR_SPIN
    cmp edi,6
    je $
%elifdef TEST_CURSOR_WIDE
    bts rax,32
%elifdef TEST_CURSOR_INDEX
    bts rdi,32
%elifdef TEST_CURSOR_REPLAY
    cmp edi,6
    jne .no_replay
    dec edi
.no_replay:
%endif
    push rax
    int 34
    test eax,eax
    pop rax
    jz .scan_bad
%ifdef ORDER_TASK
    ; The rule computes all state changes. No punctuation or operator
    ; cases here: install the approved state and emit a nonzero nibble.
    mov edi,r13d
    mov edx,eax
    shr edx,4
    mov [STATE_BYTE],dl
    and eax,15
    jz .scan_next
%else
    mov edi,eax
    shr edi,8                   ; advance only by the accepted proposal
    test al,al
    jz .scan_next               ; space
    movzx ecx,byte [DEPTH]
    cmp al,15
    je .scan_open
    cmp al,16
    je .scan_close
    cmp al,1
    je .append_token
    cmp al,4
    ja .append_token
    test ecx,ecx
    jz .scan_bad
    mov [PENDING_OP-1+rcx],al
    jmp .scan_next
.scan_open:
    cmp ecx,4
    jae .scan_bad
    mov byte [PENDING_OP+rcx],0
    inc byte [DEPTH]
    jmp .scan_next
.scan_close:
    test ecx,ecx
    jz .scan_bad
    dec byte [DEPTH]
    mov al,[PENDING_OP-1+rcx]
    mov byte [PENDING_OP-1+rcx],0
    test al,al
    jz .scan_bad
%endif
.append_token:
    movzx ecx,byte [POSTFIX]
    cmp ecx,21
    jae .scan_bad
    mov [POSTFIX+1+rcx],al
    inc byte [POSTFIX]
.scan_next:
    cmp dil,[TEXT_INPUT]
%ifdef SCAN_DIRECT
    jb .restart
%else
    jb .again
%endif
    jne .scan_bad
%ifdef ORDER_TASK
    cmp byte [STATE_BYTE],0
%else
    cmp byte [DEPTH],0
%endif
    jne .scan_bad
%ifdef TEST_CURSOR_LATE
    int 34
    jmp .scan_bad
%endif
%ifdef SCAN_DIRECT
%ifdef TEST_WALK_DIRECT
    mov byte [POSTFIX+1],14
%endif
%else
%ifdef TEST_WALK_VM
    mov byte [POSTFIX+1],14
%endif
%endif
.send_packet:
%ifdef TEST_ORDER_RESIDUE
    mov byte [STATE_BYTE],1
%endif
    xor r14d,r14d
    xor edi,edi
.publish:
    movzx eax,byte [POSTFIX+rdi]
%ifdef SCAN_DIRECT
%ifdef TEST_BAD_DIRECT
    cmp edi,34
    jne .unmodified
    inc eax
.unmodified:
%endif
%endif
    int 34
    test eax,eax
    jz .scan_bad
    inc edi
    cmp edi,51
    jb .publish
%ifdef SCAN_DIRECT
    jmp .ok
%else
    jmp .offer
%endif
.scan_bad:
    mov eax,6
    int 32
    ud2
