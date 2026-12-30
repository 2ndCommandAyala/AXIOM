; Supervisor-only, single-dispatch evidence. COUNT is the next expected x.
%define SHADOW 0x100500
%define COUNT SHADOW
%define FAILURE (SHADOW+8)
%define LAST_Y (SHADOW+16)
%define SAMPLES (SHADOW+32)

; INT 34: RDI=x, RAX=y. A protocol violation permanently poisons the
; run, including any value already staged for delivery. Never trust a
; caller-supplied address, completion flag or user copy of a prior y.
sample:
    cld
    cmp qword [rsp+8],UCS
    jne fail_task
    cmp byte [CURRENT],0
    jne .no
    cmp qword [FAILURE],0
    jne .no
    cmp rdi,51
    jae .order
    cmp rdi,[COUNT]
    jne .order
    mov [LAST_Y],rax
    cmp rax,100
    ja .ceiling
    cmp rax,rdi
    jb .short
    test edi,edi
    jnz .next
    test eax,eax
    jnz .idle
    jmp .match
.next:
    cmp al,[SAMPLES+rdi-1]
    jb .decrease
.match:
    cmp al,[contract+rdi]
    jne .different
    mov [SAMPLES+rdi],al
    inc qword [COUNT]
    mov eax,1
    iretq
.order:
    mov eax,1
    jmp .bad
.ceiling:
    mov eax,2
    jmp .bad
.short:
    mov eax,3
    jmp .bad
.idle:
    mov eax,4
    jmp .bad
.decrease:
    mov eax,5
    jmp .bad
.different:
    mov eax,6
.bad:
    mov [FAILURE],rax
.no:
    xor eax,eax
    iretq

; Reused at offer, normal exit and commit. The receiver still doubles.
expected_rule:
    cmp qword [COUNT],51
    jne .bad
    cmp qword [FAILURE],0
    jne .bad
    movzx eax,byte [SAMPLES+WORK]
    clc
    ret
.bad:
    stc
    ret

rule_log:
    mov rdi,samples_tag
    call puts64
    mov rax,[COUNT]
    call hex64
    mov rdi,gate_tag
    call puts64
    mov rax,[FAILURE]
    call hex64
    mov rdi,lang_tag
    call puts64
    mov rax,[EVENT+112]
    call hex64
    mov rdi,eol
    jmp puts64
samples_tag db 'RULE MATCHED=',0
gate_tag db ' GATE=',0
lang_tag db ' VM=',0
