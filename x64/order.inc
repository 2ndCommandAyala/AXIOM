; CL = symbol from the original input. AX = the proposed transition.
; Each saved step is packed as (new state << 4) | emitted instruction.
; Reconstruct the previous state only from validated supervisor memory.
    xor edx,edx
    test edi,edi
    jz .prior_ok
    movzx edx,word [r8+2+rdi*2]
    shr edx,4
.prior_ok:
    cmp dl,[STATE_BYTE]
    jne .bad_step
    cmp cl,16
    je .pop_op
    cmp cl,15
    je .silent
    cmp cl,2
    jb .encode_order
    cmp cl,4
    ja .encode_order
    cmp edx,64                  ; no fifth operator
    jae .bad_step
    lea edx,[rdx*4+rcx-1]
.silent:
    xor ecx,ecx
    jmp .encode_order
.pop_op:
    mov ecx,edx
    and ecx,3
    jz .bad_step                ; empty stack or invalid digit
    inc ecx
    shr edx,2
.encode_order:
    shl edx,4
    or edx,ecx
    cmp edx,eax
    jne .bad_step
