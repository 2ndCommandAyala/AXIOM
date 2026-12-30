; Six isolated invocations: A(B), B1(B), B2(B), B2(P), B3(P), run P.
; CURRENT remains 0 (same interpreter). INPUT carries only the phase.
%define LBOOT  0xc000
%define LREAD  0x114000
%define LPTE   (PT+((LREAD>>12)*8))
%define BUILDS 0x115000            ; five 656-byte records: length, code, zero padding
%define FRAMES 0x115d00            ; six 128-byte exit records
%define COPY   0x116000            ; 640 bytes, erased after each attempt
%define PACKET 0x116400            ; AX40 count:u16 x:u32 source sum LF
%define LSIG   0x100220

%ifdef WINDOW_LAB
%include "x64/window.inc"
%endif

obs_clear:
    xor eax,eax
    mov edi,COPY
    mov ecx,80
    rep stosq
    mov qword [LSIG],0
    ret
obs_read:
%ifdef FLOW_LAB
    call wipe48
%endif
%ifdef CLOCK_LAB
    call reset47
%endif
%ifdef WINDOW_LAB
    call window_reset
%endif
%ifdef DESK_LAB
    call desk_start
%endif
    mov edi,BUILDS
    mov ecx,1024
    xor eax,eax
    rep stosq
    mov [INPUT],eax
    mov [LSIG],rax
    movzx ecx,word [LBOOT]
    dec ecx
    cmp ecx,639
    ja fail_task
    movzx ecx,word [LBOOT+2]
    dec ecx
    cmp ecx,2047
    ja fail_task
    ret

obs_stage:
%ifdef POLICY70
    cmp dword [INPUT],5
    jb .compiling
    jne fail_task
    cmp dword [0x100258],0x7032
    jne fail_task
    cmp dword [PACKET+6],32
    jae fail_task
.compiling:
%elifdef COMPILE68
    cmp dword [INPUT],4
    ja fail_task                  ; no execution phase
%endif
    mov byte [PROOF],0
    page LREAD,3
    call flush
    mov edi,LREAD
    xor eax,eax
    mov ecx,512
    rep stosq
    mov eax,[INPUT]
%ifdef FLOW_LAB
    cmp eax,6
    jb .vm
    call stage48
    jmp .seal
.vm:
%endif
%ifdef TRIAL69
    ; Trial calls reuse the first compile slot (3), never the run slot.
    cmp eax,3
    jne .baseline
    mov esi,0x117c00
    cmp dword [0x100258],1
    jb .baseline
    cmp dword [0x100258],3
    jbe .code
    cmp dword [0x100258],4
    jne fail_task
.baseline:
%endif
    mov esi,LBOOT
    test eax,eax
    jz .code
    ; 1 <- B1, 2 <- B2, 3 <- B2, 4 <- B3, 5 <- second P.
%ifdef TEST_LISP_STALE
    cmp eax,3
    je .code                   ; try to compile tab-separated P with A
%endif
    cmp eax,5
    je .previous
    cmp eax,3
    jb .previous
    dec eax
.previous:
    dec eax
    imul esi,eax,656
    add esi,BUILDS
.code:
    movzx ecx,word [rsi]
%ifdef DESK_LAB
    test ecx,ecx
    jz fail_task
    cmp ecx,640
    ja fail_task
%endif
    mov [LREAD],cx
    cmp esi,LBOOT
    jne .generated
    add esi,2
.generated:
    add esi,2
    mov edi,LREAD+4
    call .transfer
    mov eax,[INPUT]
    cmp eax,5
    je .run
    mov esi,LBOOT+1028
    movzx ecx,word [LBOOT+2]
    cmp eax,3
    jb .source
    mov esi,PACKET+10
    movzx ecx,word [PACKET+4]
.source:
    mov [LREAD+2],cx
    mov edi,LREAD+1028
    call .transfer
    jmp .seal
.run:
%ifdef SELECT_LAB
    call select_stage
%elifdef WINDOW_LAB
    call window_stage
%else
    mov eax,[PACKET+6]
    mov [LREAD+3076],eax
%endif
.seal:
    mov dword [LPTE],LREAD|5    ; read-only, NX; launch_user reloads CR3
    ret
.transfer:
    mov r8d,ecx
    mov r9d,esi
    mov r10d,edi
    rep movsb
%ifdef TEST_LISP_COPY
    cmp dword [INPUT],5
    jne .compare
    xor byte [r10],1
.compare:
%endif
    mov esi,r9d
    mov edi,r10d
    mov ecx,r8d
    repe cmpsb
    jne fail_task
    ret

close_lisp:
    page LREAD,3
    call flush
    mov edi,LREAD
    mov ecx,512
    xor eax,eax
    rep stosq
    mov qword [LPTE],0
    call flush
    ret

obs_capture:
    mov rax,[LPTE]
    and al,0x9f                 ; ignore accessed and dirty bits
    mov rdx,0x8000000000114005
    cmp rax,rdx
    jne fail_task
    cmp dword [INPUT],5
    je .end
    mov esi,USTACK
    mov edi,COPY
    mov ecx,80
    rep movsq
.end:
    ret

obs_return:
    mov byte [PROOF],1
    mov edi,vm_return
    jmp task_log

obs_finish:
    mov esp,STACK_TOP
%ifdef FLOW_LAB
    cmp dword [INPUT],6
    jae finish48
%endif
    mov eax,[INPUT]
    shl eax,7
    lea edi,[rax+FRAMES]
    mov esi,EVENT
    mov ecx,16
    rep movsq
%ifdef POLICY70
    cmp dword [INPUT],5
    jne .boot_path
    mov edi,9
    xor ecx,ecx
    cmp byte [PROOF],1
    jne console66
    mov rcx,[EVENT+56]
    mov rax,rcx
    shr rax,32
    cmp rax,1
    jne console66
    mov edi,8
    jmp console66
.boot_path:
%elifdef TRIAL69
    cmp dword [0x100258],0
    je .boot_path
    cmp dword [INPUT],3
    jne fail_task
    ; The ordinary handler has checked and revoked user pages. A bad
    ; return, timeout or page fault can never count as a translation.
    mov edi,9
    xor ecx,ecx
    cmp byte [PROOF],1
    jne console66
    mov rcx,[EVENT+56]
    cmp rcx,640
    ja fail_task
%ifdef TEST_69_CORRUPT
    cmp dword [0x100258],TEST_69_CORRUPT
    jne .unedited
    xor byte [COPY+1],1
.unedited:
%endif
    mov edi,8
    jmp console66
.boot_path:
%endif
%ifdef SELECT_LAB
    cmp dword [INPUT],5
    je select_check
%endif
%ifdef DESK_LAB
    cmp qword [EVENT],40
    jne .check_proof
%ifndef SELECT_LAB
    cmp dword [INPUT],5
    je desk_timeout
%endif
    jmp desk_compile_timeout
.check_proof:
%endif
    cmp byte [PROOF],1
    jne fail_task
    mov rcx,[EVENT+56]
    mov eax,[INPUT]
    cmp eax,5
    je .result
%ifdef DESK_LAB
    cmp eax,3
    jne .check_length
    test rcx,rcx
    jz desk_syntax
.check_length:
%endif
    test rcx,rcx
    jz fail_task
    cmp rcx,640
    ja fail_task
    imul ebx,eax,656
    add ebx,BUILDS
%ifdef TEST_68_BOTH
    cmp eax,3
    jb .sound
    xor byte [COPY+2],1           ; both tasks: same plausible wrong literal
.sound:
%endif
%ifdef TEST_LISP_REBUILD
    cmp eax,2
    jne .normal
    xor byte [COPY],1
.normal:
%elifdef TEST_LISP_PROGRAM
    cmp eax,4
    jne .normal
    xor byte [COPY],1
.normal:
%endif
    test eax,eax
    jnz .match
    cmp cx,[LBOOT]
    jne .save
    mov esi,COPY
    mov edi,LBOOT+4
    repe cmpsb
    je fail_task                 ; require a changed compiler
    jmp .save
.match:
    cmp eax,3
    je .save
    cmp cx,[rbx-656]
    jne fail_task
    mov esi,COPY
    lea edi,[rbx-656+2]
    repe cmpsb
    jne fail_task
.save:
    mov ecx,[EVENT+56]
    mov [rbx],cx
    lea edi,[rbx+2]
    mov esi,COPY
    rep movsb
    call obs_clear
%ifdef COMPILE68
    cmp dword [INPUT],4
    je checked68
%endif
%ifdef SELECT_LAB
    cmp dword [INPUT],4
    je select_ready
%endif
    cmp dword [INPUT],2
    jne .next
%ifdef DESK_LAB
    jmp desk_ready
%else
    call read_program
%endif
.next:
    inc dword [INPUT]
    page UTEXT,3
    page USTACK,3
    call flush
    jmp launch_user
.result:
%ifdef DESK_LAB
    test rcx,rcx
    jz desk_runtime
%endif
    mov rax,rcx
    shr rax,32
    cmp rax,1
    jne fail_task
%ifdef WINDOW_LAB
    jmp window_result
%elifdef DESK_LAB
    jmp desk_value
%else
    mov [LSIG],rcx
    mov edi,answer
    call puts64
    mov eax,[LSIG]
    call hex64
    mov edi,eol
    call puts64
    mov edi,returned_text
    call puts64
    jmp park
%endif

%ifndef DESK_LAB
read_program:
    mov edi,built
    call puts64
    mov edi,PACKET
    mov r9d,8000000
    xor ebx,ebx
    mov ecx,10
    call .bytes
%ifdef WINDOW_LAB
    cmp dword [PACKET],'AX42'
%else
    cmp dword [PACKET],'AX40'
%endif
    jne fail_task
    movzx ecx,word [PACKET+4]
    test ecx,ecx
    jz fail_task
    cmp ecx,2048
    ja fail_task
%ifdef WINDOW_LAB
    movzx eax,word [PACKET+6]
    dec eax
    cmp eax,63
    ja fail_task
    lea ecx,[rcx+rax*8+8]
%endif
    call .bytes
    call .get
    cmp al,bl
    jne fail_task
    call .get
    cmp al,10
    jne fail_task
%ifdef WINDOW_LAB
    call window_validate
%endif
    ret
.bytes:
    call .get
    stosb
    add bl,al
    loop .bytes
    ret
.get:
    mov dx,0x3fd
.wait:
    dec r9d
    jz fail_task
    in al,dx
    test al,0x1e
    jnz fail_task
    test al,1
    jz .wait
    mov dx,0x3f8
    in al,dx
    ret
%endif
vm_return db 'USER VM VECTOR=',0
%ifdef SELECT_LAB
%include "x64/select.inc"
%elifdef NOTE66
%include "x64/note66.inc"
%elifdef DESK_LAB
%include "x64/desk.inc"
%else
built db 'B1=B2=B3 PROGRAM?',13,10,0
answer db 'VALUE ',0
%endif
