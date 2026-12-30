%ifdef BIND_TASK
%define LOCALS (VALUES+56)
    xor r10d,r10d
%endif
    mov r12d,edi
    xor edi,edi                 ; x
.again:
%ifdef ORDER_TASK
    mov r13,-1
%endif
%ifdef SPLIT_TASK
    mov esi,BCPAGE
%else
    mov esi,STREAM
%endif
    mov ebx,VALUES
.token:
    lodsd
    cmp eax,65535
    jbe .store
    cmp eax,65536
    jne .binary
    mov eax,edi
    jmp .store
.binary:
%ifdef ORDER_TASK
    cmp eax,65540
    jb .not_state
    cmp eax,65542
    ja .not_state
    mov edx,eax
    movzx eax,byte [STATE_BYTE]
    cmp edx,65540
    je .store
    cmp edx,65542
    je .tail_state
    and eax,3
    jmp .store
.tail_state:
    shr eax,2
    jmp .store
.not_state:
    cmp eax,0x2003a
    jne .not_pair
    cmp r13,-1
    jne .arithmetic
    sub ebx,8
    mov r13d,[rbx]
    mov eax,[rbx+4]
    jmp .store
.not_pair:
%endif
%ifdef READER_TASK
%ifndef CURSOR_TASK
    cmp eax,65537
    je .position
%endif
    cmp eax,65538
    je .length_atom
%ifndef CURSOR_TASK
    cmp eax,65539
    je .count
%endif
    cmp eax,0x90000
    jne .ordinary
    sub ebx,4
    mov eax,[rbx]
    cmp eax,60
    ja .arithmetic
    cmp al,[TEXT_INPUT]
    jae .arithmetic
%ifdef CURSOR_TASK
    cmp eax,edi                 ; only the current byte
    jne .arithmetic
%endif
    movzx eax,byte [TEXT_INPUT+1+rax]
    mov edx,1
    shl rdx,32
    add r15,rdx
    jmp .store
%ifndef CURSOR_TASK
.count:
    movzx eax,byte [ORDERED]
    jmp .store
%endif
.length_atom:
    movzx eax,byte [TEXT_INPUT]
    jmp .store
%ifndef CURSOR_TASK
.position:
    xor eax,eax
    test edi,edi                 ; slot zero is count metadata, never an offset
    jz .store
    movzx eax,byte [ORDERED+rdi]
    jmp .store
%endif
.ordinary:
%elifdef NESTED_TASK
    cmp eax,65539
    ja .ordinary
    je .how_many
    mov edx,eax
    movzx eax,byte [ORDERED+rdi]
    cmp edx,65537
    je .store
    cmp eax,'0'
    setb al
    jmp .store
.how_many:
    movzx eax,byte [ORDERED]
    jmp .store
.ordinary:
%elifdef TRANSLATE_TASK
    cmp eax,65539
    ja .ordinary
    mov edx,2
    cmp eax,65539
    je .read_input
    lea edx,[rax*2-131070]       ; p at +4, q at +6
.read_input:
    movzx eax,byte [TEXT_INPUT+rdx]
    jmp .store
.ordinary:
%endif
%ifdef BRANCH_TASK
%ifdef BIND_TASK
    cmp eax,0x60000
    je .bind
    cmp eax,0x80000
    je .unbind
    cmp eax,0x70000
    jae .load
%endif
    cmp eax,0x30000
    je .choose
    cmp eax,0x40000
    je .skip_else
    cmp eax,0x50000
    je .resume
    inc r15                    ; arithmetic operations actually attempted
%endif
    ; The parser emits exactly two subtrees before each operator.
    sub ebx,8
    mov edx,[rbx+4]
    mov r8d,eax
    mov eax,[rbx]
    cmp r8b,'+'
    je .add
    cmp r8b,'-'
    je .sub
    imul eax,edx                ; u16*u16 fits a full unsigned dword
    jmp .range
.add:
    add eax,edx
    jmp .range
.sub:
    sub eax,edx
.range:
    cmp eax,65535
    ja .arithmetic
.store:
    mov [rbx],eax
    add ebx,4
%ifdef BRANCH_TASK
.resume:
%endif
    cmp esi,r12d
    jb .token
    cmp ebx,VALUES+4
    jne .syntax
%ifdef BRANCH_TASK
    mov eax,[VALUES]           ; skipped markers can clobber EAX
%endif
%ifndef ORDER_TASK
    cmp rdi,r14
    jne .report
    mov r13d,eax
%endif
.report:
%ifdef BIND_TASK
    ; Scrub the operand area and all bindings, including early rejects.
    mov ecx,13
.scrub:
    mov qword [VALUES+rcx*8-8],0
    loop .scrub
    xor r10d,r10d
%ifdef TEST_DIRTY_VM
    mov byte [LOCALS+47],1
%endif
%endif
%ifdef CURSOR_TASK
    cmp byte [SCANNING],1
    jne .normal_evaluation
%include "x64/scan.inc"
.normal_evaluation:
%ifdef TEST_RETRY_SPIN
    cmp r11d,1
    jne .resume_test
    cmp edi,34
    je $
.resume_test:
%elifdef TEST_RETRY_FAULT
    cmp r11d,1
    jne .resume_test
    cmp edi,34
    jne .resume_test
    movzx eax,byte [SOURCE+1]
.resume_test:
%elifdef TEST_RETRY_WRONG
    cmp r11d,1
    jne .resume_test
    cmp edi,50
    jne .resume_test
    xor eax,1
.resume_test:
%endif
%endif
%ifdef TEST_VM_WRONG
    cmp edi,50
    jne .normal
    xor eax,1
.normal:
%endif
%ifdef TEST_SKIP
    inc edi
%elifdef TEST_WIDE_X
    bts rdi,32
%elifdef TEST_WIDE_Y
    bts rax,32
%elifdef TEST_EARLY
    cmp edi,35
    je .offer
%elifdef TEST_SPIN
    cmp edi,50
    je $
%endif
    int 34
    test eax,eax
    jz .refused
    inc edi
    cmp edi,51
    jb .again
.offer:
%ifdef DUAL_TASK
    xor eax,eax
    int 32
%else
    mov edx,1
    mov esi,2
    mov rax,r13
%ifdef TEST_FORGE
    inc eax
%endif
    int 33
%ifdef TEST_SELF_REVIEW
    int 35
%endif
%ifdef TEST_AFTER
    int 34
%elifdef TEST_HANG
    jmp $
%elifdef TEST_TRAP
    ud2
%endif
    mov rax,r13
%ifdef TEST_MISMATCH
    inc eax
%endif
    int 32
    ud2
%endif

%ifdef BRANCH_TASK
%ifdef BIND_TASK
.bind:
    sub ebx,4
    mov eax,[rbx]
    mov [LOCALS+r10*4],eax
    inc r10d
    jmp .resume
.load:
    sub eax,0x70000
    mov edx,r10d
    sub edx,eax
    mov eax,[LOCALS+rdx*4-4]
    jmp .store
.unbind:
    dec r10d
    mov dword [LOCALS+r10*4],0
    jmp .resume
%endif
; Matching markers only; never jump to an address supplied by a rule.
.choose:
    sub ebx,4
    cmp dword [rbx],0
%ifdef TEST_INVERT
    jne .resume
%else
    je .resume
%endif
    mov r9d,0x40000
    jmp .scan
.skip_else:
    mov r9d,0x50000
.scan:
    xor ecx,ecx
.forward:
    cmp esi,r12d
    jae .syntax
    lodsd
    cmp eax,0x30000
    jne .marker
    inc ecx
    jmp .forward
.marker:
    test ecx,ecx
    jnz .inside
    cmp eax,r9d
    je .resume
    jmp .forward
.inside:
    cmp eax,0x50000
    jne .forward
    dec ecx
    jmp .forward
%endif
