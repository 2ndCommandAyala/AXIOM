; 2 compiler -> 0 bytecode VM -> 1 direct interpreter. Reuse the two
; comparison streams only for execution. No send, activation or disk.
%define CHECKED 0x100b80
%define VIOLATION (CHECKED+8)
%define BC_COUNT (CHECKED+16)
%define PEAK (CHECKED+24)
%define VM_RAN (CHECKED+32)
%define VM_FLAGS (CHECKED+40)
%define ACCEPTED 0x100c00
split_init:
    mov byte [CURRENT],2
    xor eax,eax
    mov edi,COMP_FRAME
%ifdef RETRY_TASK
    mov ecx,(AUDIT-COMP_FRAME)/8    ; preserve supervisor retry record
%else
    mov ecx,160
%endif
    rep stosq
%ifdef GENERATE_TASK
%ifdef MODULE_TASK
    mov edi,MODULE_FLAGS
    mov ecx,4
    rep stosq
%endif
    mov edi,OUTPUT
    mov ecx,64
    rep stosq
    mov qword [DIFFERENCE],-1
%endif
    mov edi,HISTORY
%ifdef CURSOR_TASK
    mov ecx,64                   ; two frames plus two step receipts
%else
    mov ecx,32
%endif
    rep stosq
    ret

; Capture while the compiler is stopped, before erasing its pages.
; Do not read any variable amount based on an unchecked exit value.
capture_stream:
    cmp byte [CURRENT],2
    jne .not_compiler
    cmp qword [EVENT+56],127
    ja .done
    test r15,r15
    jnz .done
    mov ecx,[EVENT+56]
    mov esi,STREAM
    mov edi,ACCEPTED
    rep movsd
    ret
.not_compiler:
    cmp byte [CURRENT],0
    jne .done
    mov rax,[BCPTE]
    mov [VM_FLAGS],rax
.done:
    ret

; Called only after a normal return, intact stack and compiler teardown.
; Dword 0..65535 is a literal; 65536 is x. Only three exact operators.
verify_stream:
    cmp qword [VIOLATION],0
    jne .bad
    mov rcx,[EVENT+56]
    cmp qword [EVENT+112],0
    jne .source_failure
%ifdef GENERATE_TASK
.words:
%endif
    test rcx,rcx
    jz .bad
    cmp rcx,127
    ja .bad
    mov [BC_COUNT],rcx
    xor edx,edx
    mov esi,ACCEPTED
%ifdef BRANCH_TASK
%ifdef BIND_TASK
    xor r10d,r10d               ; count only bindings, not if0 frames
%endif
    xor r8d,r8d                 ; open control frames
    xor r9d,r9d                 ; protected operand floor
%endif
.next:
    lodsd
    cmp eax,65536
    jbe .push
%ifdef READER_TASK
    cmp eax,0x90000
    jne .not_at
    cmp qword [PHASE],0
    jne .bad
    cmp edx,r9d
    jbe .bad
    jmp .advance
.not_at:
%endif
%ifdef ORDER_TASK
    ; Pair and state observations are forbidden to the generated program.
    cmp eax,0x2003a
    jne .not_pair
    cmp qword [PHASE],0
    jne .bad
    jmp .binary
.not_pair:
    cmp eax,65540
    jb .not_state
    cmp eax,65542
    ja .not_state
    cmp qword [PHASE],0
    jne .bad
    jmp .push
.not_state:
%endif
%ifdef TRANSLATE_TASK
    cmp eax,65539
    ja .ordinary
%ifdef CURSOR_TASK
    cmp eax,65538                ; length only, no offset lookup atoms
    jne .bad
%endif
    cmp qword [PHASE],0         ; raw-byte atoms only in translator VM
    jne .bad
    jmp .push
.ordinary:
%endif
%ifdef BRANCH_TASK
%ifdef BIND_TASK
    cmp eax,0x60000
    je .bind
    cmp eax,0x80000
    je .unbind
    cmp eax,0x70000
    jb .not_load
    sub eax,0x70000
    cmp eax,r10d                ; strict unsigned distance < active names
    jae .bad
    jmp .push
.not_load:
%endif
    cmp eax,0x30000
    je .ifzero
    cmp eax,0x40000
    je .otherwise
    cmp eax,0x50000
    je .merge
%endif
    cmp eax,0x2002b
    je .binary
    cmp eax,0x2002d
    je .binary
    cmp eax,0x2002a
    jne .bad
.binary:
%ifdef BRANCH_TASK
    lea eax,[r9+2]
    cmp edx,eax
%else
    cmp edx,2
%endif
    jb .bad
    dec edx
    jmp .advance
.push:
    inc edx
    cmp edx,13
    ja .bad
    cmp rdx,[PEAK]
    jbe .advance
    mov [PEAK],rdx
.advance:
%ifdef BRANCH_TASK
    dec ecx
    jnz .next
    test r8d,r8d
    jnz .bad
%else
    loop .next
%endif
    cmp edx,1
    jne .bad
    mov qword [CHECKED],1
    clc
    ret
%ifdef BRANCH_TASK
%ifdef BIND_TASK
; Phase 2 can close only with UNBIND. A body cannot consume a value
; left by the enclosing expression or leave more than one result.
.bind:
    cmp r8d,12
    jae .bad
    cmp edx,r9d
    jbe .bad
    mov [0x100e00+r8*8],r9d
    mov dword [0x100e00+r8*8+4],2
    inc r8d
    inc r10d
    dec edx
    mov r9d,edx
    jmp .advance
.unbind:
    test r8d,r8d
    jz .bad
    dec r8d
    cmp dword [0x100e00+r8*8+4],2
    jne .bad
    dec r10d
    jmp .one_result
%endif
; Each frame stores the outer floor and phase. At either boundary
; require exactly one result above the current branch floor.
.ifzero:
    cmp r8d,12
    jae .bad
    cmp edx,r9d
    jbe .bad
    mov [0x100e00+r8*8],r9
    inc r8d
    dec edx
    mov r9d,edx
    jmp .advance
.otherwise:
    test r8d,r8d
    jz .bad
    cmp dword [0x100e00+r8*8-4],0
    jne .bad
    mov dword [0x100e00+r8*8-4],1
    dec edx
    cmp edx,r9d
    jne .bad
    jmp .advance
.merge:
    test r8d,r8d
    jz .bad
    dec r8d
    cmp dword [0x100e00+r8*8+4],1
    jne .bad
.one_result:
    lea eax,[r9+1]
    cmp edx,eax
    jne .bad
    mov r9d,[0x100e00+r8*8]
    jmp .advance
%endif
.source_failure:
    cmp rcx,[EVENT+112]
    jne .bad
    dec rcx
    cmp rcx,3
    ja .bad
    mov qword [CHECKED],2
    clc
    ret
.bad:
    stc
    ret

next_stage:
    cmp byte [CURRENT],2
    jne .direct
    cmp qword [CHECKED],1
    jne .direct
    mov byte [CURRENT],0
    mov eax,[BC_COUNT]
    mov [INPUT],eax
    ret
.direct:
    mov byte [CURRENT],1
    mov dword [INPUT],WORK
    ret

install_stream:
    cmp qword [CHECKED],1
    jne .bad
    mov rcx,[BC_COUNT]
    dec rcx
    cmp rcx,126
    ja .bad
    inc rcx
    mov eax,[INPUT]
    cmp rax,rcx
    jne .bad
    page BCPAGE,3
    call flush
    xor eax,eax
    mov edi,BCPAGE
    mov ecx,512
    rep stosq
    mov esi,ACCEPTED
    mov edi,BCPAGE
    mov ecx,[BC_COUNT]
    rep movsd
%ifdef TEST_COPY_DAMAGE
    inc dword [BCPAGE+4]
%endif
%ifdef TEST_GEN_COPY
    cmp qword [PHASE],1
    jne .original
    inc dword [BCPAGE]
.original:
%endif
    mov dword [BCPTE],BCPAGE|5  ; read-only, NX remains set
    call flush
    mov edi,BCPAGE
    mov esi,ACCEPTED
    mov ecx,[BC_COUNT]
    repe cmpsd
    jne .bad
    mov qword [VM_RAN],1
    clc
    ret
.bad:
    stc
    ret

clear_stream:
    cmp qword [BCPTE],0
    je .done
    page BCPAGE,3
    call flush
    xor eax,eax
    mov edi,BCPAGE
    mov ecx,512
    rep stosq
    mov qword [BCPTE],0
    call flush
.done:
    ret

compiled_tag db 'COMPILER RETURN VECTOR=',0

; Only these bytes are copied to VM text. No parser or source.
%ifdef BUNDLE_TASK
section .workers
    db 'AXC1'
    dd 3, vm_end-vm_only, 0
%endif
vm_only:
    mov qword [USTACK],0x1300
%ifdef TEST_VM_WRITE
    mov byte [BCPAGE],0
%elifdef TEST_VM_EXEC
    mov eax,BCPAGE
    jmp rax
%elifdef TEST_VM_KERNEL
    mov eax,[ACCEPTED]
%elifdef TEST_VM_HANG
    jmp $
%endif
%ifdef GENERATE_TASK
    ; Control images only: default generator has more than 3 words.
%ifdef TEST_GEN_SPIN
%ifdef NESTED_TASK
    test esi,esi
%else
    cmp edi,3
%endif
    je $
%elifdef TEST_GEN_WRITE
%ifdef NESTED_TASK
    test esi,esi
%else
    cmp edi,3
%endif
    jne .normal_vm
    mov byte [BCPAGE],0
.normal_vm:
%elifdef TEST_GEN_EXEC
%ifdef NESTED_TASK
    test esi,esi
%else
    cmp edi,3
%endif
    jne .normal_vm
    mov eax,BCPAGE
    jmp rax
.normal_vm:
%elifdef TEST_GEN_EARLY
%ifdef NESTED_TASK
    test esi,esi
%else
    cmp edi,3
%endif
    jne .normal_vm
    xor eax,eax
    int 32
.normal_vm:
%endif
%endif
%ifdef TEST_MODULE_VM
    movzx eax,byte [SOURCE+1]
%elifdef TEST_MODULE_REUSE
    test esi,esi
    jnz .no_module_read
    movzx eax,byte [SOURCE+1]
.no_module_read:
%endif
%ifdef TEST_INPUT_WRITE
    mov byte [TEXT_INPUT+2],0
%elifdef TEST_INPUT_EXEC
    mov eax,TEXT_INPUT
    jmp rax
%elifdef TEST_INPUT_REUSE
%ifdef NESTED_TASK
    test esi,esi
%else
    cmp edi,3
%endif
    jne .normal_input
    movzx eax,byte [TEXT_INPUT+2]
.normal_input:
%endif
%ifdef CURSOR_TASK
    mov [SCANNING],sil
%elifdef NESTED_TASK
    test esi,esi
    jz .no_walk
%include "x64/walk.inc"
.no_walk:
%endif
    lea edi,[BCPAGE+rdi*4]
    %include "x64/run.inc"
.arithmetic:
    mov eax,65536
    jmp .report
.syntax:
.refused:
    mov eax,6
    int 32
    ud2
vm_end:
%ifdef BUNDLE_TASK
times 12288-($-$$) db 0
section .text
%endif
