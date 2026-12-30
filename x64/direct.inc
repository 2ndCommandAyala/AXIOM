; Ring 3. Re-read the source for every x. Each open list holds only
; its operator, operand phase and first value. No tokens or postfix VM.
%define FRAMES (USTACK+256)
%ifdef MODULE_TASK
%ifdef TEST_MODULE_DIRECT
    mov byte [SOURCE+1],0
%elifdef TEST_MODULE_JUMP
    mov eax,SOURCE+1
    jmp rax
%endif
    movzx r12d,word [SOURCE-1]
%else
    movzx r12d,byte [SOURCE]
%endif
%ifdef TRANSLATE_TASK
%ifdef TEST_DIRECT_WRITE
    mov byte [TEXT_INPUT],0
%endif
%ifdef MODULE_TASK
    cmp r12d,512
%elifdef ORDER_TASK
    cmp r12d,239
%elifdef CURSOR_TASK
    cmp r12d,191
%else
    cmp r12d,143
%endif
%else
    cmp r12d,127
%endif
    ja .length
%ifdef CURSOR_TASK
    mov byte [SCANNING],1
%elifdef NESTED_TASK
%define WALK_DIRECT 1
%include "x64/walk.inc"
%undef WALK_DIRECT
%endif
    xor edi,edi
.restart:
%ifdef ORDER_TASK
    mov r13,-1
%endif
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
%ifdef ORDER_TASK
    cmp al,'s'
    jb .not_state
    cmp al,'u'
    ja .not_state
    movzx ecx,byte [STATE_BYTE]
    cmp al,'t'
    je .top_state
    cmp al,'s'
    je .state
    shr ecx,2
    jmp .state
.top_state:
    and ecx,3
.state:
    mov eax,ecx
    jmp .reduce
.not_state:
%endif
%ifdef CURSOR_TASK
    cmp al,'n'
    jne .ordinary
    movzx eax,byte [TEXT_INPUT]
    jmp .reduce
.ordinary:
%elifdef READER_TASK
    cmp al,'p'
    je .position
    cmp al,'r'
    je .how_many
    cmp al,'n'
    jne .ordinary
    movzx eax,byte [TEXT_INPUT]
    jmp .reduce
.how_many:
    movzx eax,byte [ORDERED]
    jmp .reduce
.position:
    xor eax,eax
    test edi,edi                 ; slot zero is count metadata, never an offset
    jz .reduce
    movzx eax,byte [ORDERED+rdi]
    jmp .reduce
.ordinary:
%elifdef NESTED_TASK
    cmp al,'p'
    je .token_char
    cmp al,'q'
    je .token_type
    cmp al,'r'
    jne .ordinary
    movzx eax,byte [ORDERED]
    jmp .reduce
.token_char:
    movzx eax,byte [ORDERED+rdi]
    jmp .reduce
.token_type:
    xor eax,eax
    cmp byte [ORDERED+rdi],'0'
    setb al
    jmp .reduce
.ordinary:
%elifdef TRANSLATE_TASK
    cmp al,'p'
    je .lhs
    cmp al,'q'
    je .rhs
    cmp al,'r'
    jne .ordinary
    movzx eax,byte [TEXT_INPUT+2]
    jmp .reduce
.lhs:
    movzx eax,byte [TEXT_INPUT+4]
    jmp .reduce
.rhs:
    movzx eax,byte [TEXT_INPUT+6]
    jmp .reduce
.ordinary:
%endif
%ifdef BIND_TASK
    cmp al,'a'
    jb .not_name
    cmp al,'h'
    jbe .lookup
.not_name:
%endif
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
%ifdef READER_TASK
    cmp al,'a'
    jne .not_at
    cmp esi,r12d
    jae .syntax
    cmp byte [SOURCE+1+rsi],'t'
    jne .syntax
    inc esi
    jmp .begin
.not_at:
%endif
%ifdef BIND_TASK
    cmp al,'l'
    je .let
%endif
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
%ifdef ORDER_TASK
    cmp al,':'
    je .begin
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
%ifdef READER_TASK
    cmp byte [r8],'a'
    je .finish
%endif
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
%ifdef BIND_TASK
    cmp byte [r8],'l'
    jne .not_let
    mov qword [r8],0            ; body value already in AX
    jmp .reduce
.not_let:
%endif
%ifdef BRANCH_TASK
    cmp byte [r8],'i'
%ifdef BUNDLE_TASK
    je strict near .join              ; preserve Seed 15 encoding across sections
%else
    je .join
%endif
    test r10b,r10b
    jnz .reduce
    test r11d,r11d              ; after rejection, parse only
    jnz .reduce
%ifdef READER_TASK
    cmp byte [r8],'a'
    jne .math
    ; Check the full index before adding the header displacement.
    movzx ecx,byte [TEXT_INPUT]
    cmp eax,ecx
    jae .overflow
    cmp eax,61
    jae .overflow
%ifdef CURSOR_TASK
    cmp eax,edi                 ; only the current byte
    jne .overflow
%endif
    movzx eax,byte [TEXT_INPUT+1+rax]
    mov ecx,1
    shl rcx,32
    add r15,rcx
    jmp .reduce
.math:
%ifdef ORDER_TASK
    cmp byte [r8],':'
    jne .basic_math
    cmp r13,-1
    jne .overflow
    movzx r13d,word [r8+2]
    jmp .reduce
.basic_math:
%endif
%endif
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
%ifdef BUNDLE_TASK
    je strict near .finish              ; preserve Seed 15 encoding across sections
%else
    je .finish
%endif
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
%ifdef BIND_TASK
    jmp .report
; Interpret names independently, by inspecting active syntax frames.
; Frame phase 0 is the initializer, so that name is not yet visible.
.lookup:
    mov ecx,ebp
.outer:
    test ecx,ecx
    jz .syntax
    dec ecx
    cmp word [FRAMES+rcx*8],0x100+'l'
    jne .outer
    cmp al,[FRAMES+rcx*8+5]
    jne .outer
    movzx eax,word [FRAMES+rcx*8+2]
    jmp .reduce
.let:
    lea ecx,[rsi+3]
    cmp ecx,r12d
    ja .syntax
    cmp byte [SOURCE+1+rsi],'e'
    jne .syntax
    cmp byte [SOURCE+2+rsi],'t'
    jne .syntax
    cmp byte [SOURCE+3+rsi],' '
    jne .syntax
    add esi,3
    call .skip
    cmp esi,r12d
    jae .syntax
    mov cl,[SOURCE+1+rsi]
    inc esi
    cmp cl,'a'
    jb .syntax
    cmp cl,'h'
    ja .syntax
    mov [FRAMES+rbp*8+5],cl
    jmp .begin
%endif
.report:
%ifdef BIND_TASK
    mov ecx,12
.clean:
    mov qword [FRAMES+rcx*8-8],0
    loop .clean
%ifdef TEST_DIRTY_DIRECT
    mov byte [FRAMES+95],1
%endif
%endif
%ifdef CURSOR_TASK
%define SCAN_DIRECT 1
%include "x64/scan.inc"
%undef SCAN_DIRECT
%endif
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
%ifdef TEST_RETRY_DIRECT
    cmp word [SOURCE-1],242
    je $
%elifdef TEST_RETRY_CRASH
    cmp word [SOURCE-1],242
    jne .not_candidate
    ud2
.not_candidate:
%endif
%ifdef TEST_EMIT_STALL
    jmp $
%elifdef TEST_EMIT_CRASH
    ud2
%endif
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
