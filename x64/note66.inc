; The supervisor hands off only the selected application, never disk sectors.
%include "x64/clock.inc"
desk_start:
    ret
%ifdef COMPILE68
checked68:
%ifdef TEST_68_SNAPSHOT
    xor byte [0x118010],1        ; cache no longer matches disk at completion
%endif
    mov edi,7
    jmp console66
%endif
desk_ready:
%ifdef TEST_68_STALE
    xor byte [BUILDS+4],1        ; identical corruption of all retained copies
    xor byte [BUILDS+656+4],1
    xor byte [BUILDS+1312+4],1
%endif
    xor edi,edi
    jmp console66
desk_syntax:
    mov edi,1
    jmp console66
desk_runtime:
    mov edi,2
    jmp console66
desk_timeout:
    mov edi,3
    jmp console66
desk_value:
    mov edi,4
    jmp console66
desk_compile_timeout:
    mov edi,5
    jmp console66
desk_halt:
    mov edi,6
console66:
    cld
    mov esp,STACK_TOP
%ifdef COMPILE68
    cmp edi,7
%ifdef POLICY70
    mov esi,ecx
    jae .invoke
%elifdef TRIAL69
    mov esi,ecx                  ; pass checked byte count on direct entry
    jae .invoke
%else
    je .invoke                    ; retain reviewed snapshot through final check
%endif
%endif
    mov r8d,edi
    mov edx,ecx
    xor eax,eax
    mov edi,BUILDS+3*656
    mov ecx,(FRAMES-BUILDS-3*656)/8
    rep stosq
    mov edi,COPY
%ifdef EDIT67
    mov ecx,2560                   ; packet, editor and three journal pages
%else
    mov ecx,1024                   ; packet and notebook scratch
%endif
    rep stosq
    mov qword [LSIG],0
    mov edi,r8d
    mov esi,edx
.invoke:
    mov eax,0x10000
    call rax
%ifdef POLICY70
    cmp eax,2
    jne .ordinary
    mov dword [INPUT],4
    jmp obs_finish.next
.ordinary:
%endif
%ifdef COMPILE68
    cmp eax,1
    jne park
    mov dword [INPUT],2
    jmp obs_finish.next
%elifdef EDIT67
    jmp park                       ; no return path to application dispatch
%else
    test eax,eax
    jz park
    mov esi,BUILDS
    mov edi,BUILDS+656
    mov ecx,2*656/8
    repe cmpsq
    jne fail_task
    xor eax,eax
    mov edi,FRAMES+3*128
    mov ecx,3*128/8
    rep stosq
    mov dword [INPUT],2
    jmp obs_finish.next
%endif
