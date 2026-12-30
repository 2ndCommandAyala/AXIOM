; The original VM and direct interpreter have both been torn down.
; Frame: length, compact postfix words, canonical zero padding to 51.
; No addresses, machine code, branches, calls, IO or activation rights.
prepare_generated:
    mov qword [PHASE],2          ; default deny, no generated dispatch
    mov esi,CHECKED
    mov edi,SOURCE_META
    mov ecx,6
    rep movsq
    xor eax,eax
    mov edi,CHECKED
    mov ecx,80                  ; metadata, reserved bytes and ACCEPTED
    rep stosq
    cmp qword [RESULT],1
    jne .bad
    cmp qword [RESULT+16],0
    jne .bad
    cmp qword [SOURCE_META],1
    jne .bad
    cmp qword [SOURCE_META+8],0
    jne .bad
    cmp qword [SOURCE_META+32],1
    jne .bad
%ifdef TEST_GEN_DRIFT
    inc dword [FIRST+24]
%endif
%ifdef TEST_INPUT_BOTH
%ifdef NESTED_TASK
    mov dword [FIRST+36],2
    mov dword [SECOND+36],2
%else
    mov dword [FIRST+28],2
    mov dword [SECOND+28],2
%endif
%endif
    mov esi,FIRST
    mov edi,SECOND
    mov ecx,32
    repe cmpsq
    jne .bad
    cmp qword [FIRST],51
    jne .bad
    cmp qword [FIRST+8],0
    jne .bad
    cmp qword [FIRST+240],1
    jne .bad
    mov ebp,[FIRST+16]
    test ebp,ebp
    jz .bad
    cmp ebp,50
    ja .bad
    mov ecx,50
    sub ecx,ebp
    jz .decode
    lea edi,[FIRST+20+rbp*4]
    xor eax,eax
    repe scasd
    jne .bad
.decode:
    mov esi,FIRST+20
    mov edi,ACCEPTED
    mov ecx,ebp
.word:
    lodsd
    test eax,eax
    jz .bad
    cmp eax,32767
    ja .bad
    cmp eax,4
    ja .literal
    mov eax,[compact_ops+rax*4-4]
    jmp .store
.literal:
    sub eax,5
.store:
    stosd
    loop .word
%ifdef TEST_LATE_STATE
%define TEST_LATE_AT 1
%elifdef TEST_LATE_PAIR
%define TEST_LATE_AT 1
%endif
%ifdef TEST_LATE_AT
    ; Structurally sound, but translation-only instructions are forbidden here.
%ifdef TEST_LATE_STATE
    mov dword [ACCEPTED],65540
    mov ecx,1
%elifdef TEST_LATE_PAIR
    mov dword [ACCEPTED],1
    mov dword [ACCEPTED+4],0
    mov dword [ACCEPTED+8],0x2003a
    mov ecx,3
%else
    mov dword [ACCEPTED],0
    mov dword [ACCEPTED+4],0x90000
    mov ecx,2
%endif
    call verify_stream.words
    jnc fail_task
    jmp .bad
%endif
    mov ecx,ebp
    call verify_stream.words
    jc .bad
%ifdef TRANSLATE_TASK
    call verify_translation
    jc .bad
%endif
    mov byte [CURRENT],0
    mov [INPUT],ebp
    mov qword [PHASE],1
    clc
    ret
.bad:
    xor eax,eax
    mov edi,CHECKED
    mov ecx,80
    rep stosq
    stc
    ret

; A complete, normally returned stream must satisfy the independent
; two-units-per-job contract on every input. No publication or grant.
compare_generated:
    mov qword [PHASE],5
    mov edi,output_incomplete
    cmp qword [OUTPUT+240],1
    jne .say
    cmp qword [OUTPUT],51
    jne .say
    cmp qword [OUTPUT+8],0
    jne .say
    cmp qword [EVENT+56],0
    jne .say
    xor ecx,ecx
.loop:
%ifdef TRANSLATE_TASK
    call expression_reference
%else
    movzx eax,byte [contract+rcx]
%endif
    cmp [OUTPUT+16+rcx*4],eax
    jne .mismatch
    inc ecx
    cmp ecx,51
    jb .loop
    mov qword [PHASE],3
%ifdef RETRY_TASK
    ret                         ; only the cleanup gate can announce success
%else
    mov edi,output_ok
%endif
.say:
    jmp puts64
.mismatch:
    mov [DIFFERENCE],rcx
    mov qword [PHASE],4
    mov edi,output_diff
    call puts64
    mov rax,[DIFFERENCE]
    call hex64
    mov edi,eol
    jmp puts64
compact_ops dd 65536,0x2002b,0x2002d,0x2002a
output_reject db 'GENERATED REFUSED',13,10,0
output_ok db 'GENERATED MATCH 51',13,10,0
output_diff db 'GENERATED MISMATCH X=',0
output_incomplete db 'GENERATED INCOMPLETE',13,10,0
