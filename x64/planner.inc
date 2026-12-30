; Single integer argument, no access to supervisor input or state.
; Proposal encoding 0=stay, 1=left, 2=right. Fault tests affect tick 3.
    mov eax,edi
    shr eax,16
    cmp eax,3
    jne .plan
%ifdef TEST_PLAN_SPIN
.spin:
    jmp .spin
%elifdef TEST_PLAN_FAULT
    ud2
%elifdef TEST_PLAN_READ
    mov eax,[SIM_STATE]
%elifdef TEST_PLAN_WRONG
    mov eax,1
    int 32
%elifdef TEST_PLAN_INVALID
    mov rax,0x100000002
    int 32
%endif
.plan:
    mov edx,edi
    shr edx,8
    xor eax,eax
    cmp dl,dil
    je .return
    mov eax,1
    jb .return
    inc eax
.return:
    int 32
    ud2
