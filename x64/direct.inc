; Ring 3. Re-read the source for every x. Each open list holds only
; its operator, operand phase and first value. No tokens or postfix VM.
%define FRAMES (USTACK+256)
    movzx r12d,byte [SOURCE]
    cmp r12d,127
    ja .length
    xor edi,edi
.restart:
    xor esi,esi                  ; byte offset
    xor ebp,ebp                  ; number of open lists
%ifdef BRANCH_TASK
    xor r10d,r10d               ; suppressed by parent?
%endif
    xor r11d,r11d                ; sticky arithmetic rejection
.value:
    call .skip
    cmp esi,r12d
    jae .syntax
    movzx eax,byte [SOURCE+1+rsi]
    inc esi
    cmp al,'('
    je .open
    cmp al,'x'
    je .x
    sub eax,'0'
    cmp eax,9
    ja .syntax
.number:
    cmp esi,r12d
    jae .reduce
    movzx ecx,byte [SOURCE+1+rsi]
    sub ecx,'0'
    cmp ecx,9
    ja .reduce
    ; Check before multiplying, rather than allowing a wrapped literal.
    cmp eax,6553
    ja .literal
    jb .append
    cmp ecx,5
    ja .literal
.append:
    lea eax,[rax+rax*4]
    lea eax,[rcx+rax*2]
    inc esi
    jmp .number
.open:
    cmp ebp,12
    jae .depth
    call .skip
    cmp esi,r12d
    jae .syntax
    movzx eax,byte [SOURCE+1+rsi]
    inc esi
%ifdef BRANCH_TASK
    cmp al,'i'
    jne .basic
    lea ecx,[rsi+2]
    cmp ecx,r12d
    ja .syntax
    cmp byte [SOURCE+1+rsi],'f'
    jne .syntax
    cmp byte [SOURCE+2+rsi],'0'
    jne .syntax
    add esi,2
    jmp .begin
.basic:
%endif
    cmp al,'*'
    je .begin
    cmp al,'+'
    je .begin
    cmp al,'-'
    jne .syntax
.begin:
    mov [FRAMES+rbp*8],eax      ; clears phase byte
%ifdef BRANCH_TASK
    mov [FRAMES+rbp*8+4],r10b
%endif
    inc ebp
.space:
    cmp esi,r12d
    jae .syntax
    cmp byte [SOURCE+1+rsi],' '
    jne .syntax
    jmp .value
.x:
    mov eax,edi
.reduce:
    test ebp,ebp
    jz .root
    lea r8,[FRAMES+rbp*8-8]
%ifdef BRANCH_TASK
    cmp byte [r8],'i'
    je .conditional
%endif
    cmp byte [r8+1],0
    jne .finish
    inc byte [r8+1]
    mov [r8+2],ax
    jmp .space
.finish:
    call .skip
    cmp esi,r12d
    jae .syntax
    cmp byte [SOURCE+1+rsi],')'
    jne .syntax
    inc esi
    dec ebp
%ifdef BRANCH_TASK
    cmp byte [r8],'i'
    je .join
    test r10b,r10b
    jnz .reduce
    test r11d,r11d              ; after rejection, parse only
    jnz .reduce
    inc r15
%endif
    mov bx,ax
    movzx eax,word [r8+2]
    cmp byte [r8],'+'
    je .plus
    cmp byte [r8],'-'
    je .minus
    mul bx
    jnc .reduce
    jmp .overflow
.plus:
    add ax,bx
    jnc .reduce
    jmp .overflow
.minus:
    sub ax,bx
    jnc .reduce
%ifdef BRANCH_TASK
    jmp .overflow
; Parse all three arguments, but mask arithmetic in an inactive arm.
; +4 parent suppression, +5 nonzero condition, +6 first arm's value.
.conditional:
    cmp byte [r8+1],2
    je .finish
    cmp byte [r8+1],1
    je .second
    test ax,ax
    setnz byte [r8+5]
    or r10b,[r8+5]
    inc byte [r8+1]
    jmp .space
.second:
    mov [r8+6],ax
    mov r10b,[r8+5]
    xor r10b,1
    or r10b,[r8+4]
    inc byte [r8+1]
    jmp .space
.join:
    mov r10b,[r8+4]
    cmp byte [r8+5],0
    jne .reduce
    movzx eax,word [r8+6]
    jmp .reduce
%endif
.overflow:
    ; Keep parsing: a source error takes precedence over arithmetic.
    mov r11d,1
    xor eax,eax
    jmp .reduce
.root:
    call .skip
    cmp esi,r12d
    jne .syntax
    test r11d,r11d
    jz .report
    mov eax,65536
.report:
%ifdef TEST_BAD_DIRECT
    cmp edi,34
    jne .send
    inc eax
.send:
%elifdef TEST_EMIT_ERROR
    mov eax,65536
%elifdef TEST_SHORT
    cmp edi,50
    je .ok
%elifdef TEST_STUCK
    jmp $
%elifdef TEST_READ_OTHER
    mov eax,[0x100810]
%elifdef TEST_SEND
    int 33
%elifdef TEST_BAD_INDEX
    bts rdi,32
%elifdef TEST_BAD_VALUE
    mov eax,65537
%elifdef TEST_BAD_STATUS
    mov eax,2
    int 32
%endif
    int 34
    test eax,eax
    jz .protocol
    inc edi
    cmp edi,51
    jb .restart
.ok:
    xor eax,eax
    int 32
    ud2
.skip:
    cmp esi,r12d
    jae .end
    cmp byte [SOURCE+1+rsi],' '
    jne .end
    inc esi
    jmp .skip
.end:
    ret
.length:
    mov eax,1
    int 32
.syntax:
    mov eax,2
    int 32
.depth:
    mov eax,3
    int 32
.literal:
    mov eax,4
    int 32
.protocol:
    mov eax,6
    int 32
    ud2
