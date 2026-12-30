; MC146818, QEMU PC only. Read BCD, 24-hour, century 20. Neither set the
; clock nor infer elapsed time from iteration counts. UIP, invalid fields,
; different consecutive samples or a regression never qualify a dispatch.
%macro cmos54 1
    mov al,%1
    out 0x70,al
    in al,0x71
%endmacro
now54:
%ifdef TEST_NOW54
    mov eax,TEST_NOW54
%ifdef TEST_ADMIT54
    cmp byte [FLOW48],2
    jne .test
    mov eax,TEST_ADMIT54
.test:
%endif
%else
    call sample54
    mov r12d,eax
    call sample54
    cmp r12d,eax
    ja clockfail54
    jne .unstable
%endif
    cmp eax,[LAST54]
    jb clockfail54
    mov [LAST54],eax
    ret
.unstable:
    ; Both samples were well-formed, but a second may have rolled over.
    mov r12d,eax
    call sample54
    cmp eax,r12d
    jne clockfail54
    cmp eax,[LAST54]
    jb clockfail54
    mov [LAST54],eax
    ret

sample54:
    mov r11d,100000
.retry:
    dec r11d
    jz clockfail54
    cmos54 0x0a
    test al,0x80
    jnz .retry
    cmos54 0x0b
    and al,0x86
    cmp al,2
    jne clockfail54
    cmos54 0x0d
    test al,0x80
    jz clockfail54
    cmos54 0x32
    cmp al,0x20
    jne clockfail54
    xor r8d,r8d
.fields:
    mov al,[reg54+r8]
    out 0x70,al
    in al,0x71
    mov dl,al
    and al,15
    shr dl,4
    cmp al,9
    ja clockfail54
%ifdef TEST_BAD_BCD54
    mov dl,10
%endif
    cmp dl,9
    ja clockfail54
    imul edx,edx,10
    add al,dl
    cmp al,[max54+r8]
    ja clockfail54
    mov [DATE54+r8],al
    inc r8d
    cmp r8d,6
    jb .fields
    cmos54 0x0a
    test al,0x80
    jnz .retry
    movzx ecx,byte [DATE54+1]
    dec ecx
    js clockfail54
    movzx eax,byte [DATE54]
    lea edx,[rax+3]
    shr edx,2
    imul eax,eax,365
    add eax,edx
    movzx edx,word [months54+rcx*2]
    add eax,edx
    movzx edi,word [months54+rcx*2+2]
    sub edi,edx
    test byte [DATE54],3
    jnz .day
    cmp ecx,1
    jb .day
    je .feb
    inc eax
    jmp .day
.feb:
    inc edi
.day:
    movzx edx,byte [DATE54+2]
    dec edx
    cmp edx,edi
    jae clockfail54
    add eax,edx
    imul eax,eax,86400
    movzx edx,byte [DATE54+3]
    imul edx,edx,3600
    add eax,edx
    movzx edx,byte [DATE54+4]
    imul edx,edx,60
    add eax,edx
    movzx edx,byte [DATE54+5]
    add eax,edx
    ret
reg54 db 9,8,7,4,2,0
max54 db 99,12,31,23,59,59
months54 dw 0,31,59,90,120,151,181,212,243,273,304,334,365
