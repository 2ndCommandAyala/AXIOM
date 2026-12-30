; INT 34, after checking the worker's cleared scratch windows.
; The final executor has neither a scanner nor access to TEXT_INPUT.
    cmp ebx,OUTPUT
    je .normal_sample
    push rcx
    push rdx
    push r8
    mov r8d,ebx
    sub r8d,FIRST
    shr r8d,1
    add r8d,TRAILS              ; 128-byte record per translator
    movzx ecx,byte [expression]
    mov rdx,r15
    shr rdx,32                  ; instrumented count of successful reads
    test r14,r14
    jz .complete_scan
    cmp r14,0x2151
    jne .bad_step
    cmp qword [rbx],0
    jne .bad_step
    cmp rdi,rcx
    jae .bad_step
    cmp edi,[r8]
    jne .bad_step
    lea ecx,[rdi+1]
    cmp edx,ecx
    jne .bad_step
%ifdef ORDER_TASK
    cmp r13,rcx
    jne .bad_step
    cmp rax,4095                ; state byte and emitted nibble
    ja .bad_step
%else
    mov rdx,rax
    shr rdx,8
    cmp rdx,rcx                 ; full-width check, no wrapped offsets
    jne .bad_step
%endif
    ; Independent decoding from the supervisor's original record.
    movzx edx,byte [expression+1+rdi]
    mov ecx,1
    cmp dl,'x'
    je .decoded
    sub edx,' '
    cmp edx,'9'-' '
    ja .bad_step
    movzx ecx,byte [.symbols+rdx]
    cmp cl,255
    je .bad_step
.decoded:
%ifdef ORDER_TASK
%include "x64/order.inc"
%else
    cmp al,cl
    jne .bad_step
%endif
    mov [r8+4+rdi*2],ax
    inc dword [r8]
    pop r8
    pop rdx
    pop rcx
    mov eax,1
    pop rbx
    iretq
.symbols:
    db 0,255,255,255,255,255,255,255,15,16,4,2,255,3,255,255
    db 5,6,7,8,9,10,11,12,13,14
.bad_step:
    pop r8
    pop rdx
    pop rcx
    jmp .bad
.complete_scan:
%ifdef ORDER_TASK
    cmp byte [STATE_BYTE],0
    jne .bad_step
%endif
    cmp ecx,[r8]
    jne .bad_step
    cmp ecx,edx
    jne .bad_step
    pop r8
    pop rdx
    pop rcx
.normal_sample:
    cmp rdi,51
    jae .bad
    cmp rdi,[rbx]
    jne .bad
    cmp rax,65536
    ja .bad
