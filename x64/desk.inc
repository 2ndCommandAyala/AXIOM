; BIOS mode 3 verified in real mode. Only supervisor code accesses VGA/PS2.
%define VGA 0xb8000
%define ROW(n) (VGA+(n)*160+6)
%define SHIFT_STATE 0x100230
%define SUBMITTED 0x100234
%define LINE (PACKET+96)

%macro paint 3
    mov edi,ROW(%1)
    mov esi,%2
    mov ah,%3
    call draw_text
%endmacro

draw_text:
    lodsb
    test al,al
    jz .done
    stosw
    jmp draw_text
.done:
    ret

; EDX unsigned value, EDI destination. White decimal digits.
decimal:
    mov eax,edx
    mov ebx,10
    xor ecx,ecx
.push:
    xor edx,edx
    div ebx
    push rdx
    inc ecx
    test eax,eax
    jnz .push
.pop:
    pop rdx
    lea eax,[rdx+0xf30]
    stosw
    loop .pop
    ret

desk_start:
    mov edi,VGA
    mov ax,0x0720
    mov ecx,2000
    rep stosw
    mov dword [SHIFT_STATE],0
    mov dword [SUBMITTED],0
    paint 1,desk_title,0x0b
    paint 3,working,0x0e
    paint 6,help,0x07
    paint 7,example,0x0f
    paint 12,last,0x07
    paint 17,counter,0x07
    paint 20,keys,0x0b
    paint 22,scope,0x07
    ret

desk_ready:
    paint 3,matched,0x0a
    mov esi,welcome
    jmp desk_feedback
desk_syntax:
    mov esi,syntax
    jmp desk_feedback
desk_runtime:
    mov esi,runtime
    jmp desk_feedback
desk_timeout:
    mov esi,timeout
    jmp desk_feedback
desk_value:
    mov [LSIG],rcx
    mov esi,value
desk_feedback:
    ; Preserve only the compiler records, bounded supervisor diagnostics
    ; and the feedback on screen. No program state carries to another job.
    mov esp,STACK_TOP
    push rsi
    call desk_clear
    pop rsi
    mov edi,ROW(14)
    mov ah,0x0e
    cmp esi,value
    jne .print
    mov ah,0x0a
.print:
    call draw_text
    cmp qword [LSIG],0
    je .done
    mov edx,[LSIG]
    call decimal
.done:
    mov qword [LSIG],0
    mov edi,ROW(17)+24
    mov edx,[SUBMITTED]
    call decimal
    xor r12d,r12d
    xor r13d,r13d
    mov word [ROW(10)],0x1f5f
    paint 9,prompt,0x0a
    jmp key_loop

desk_clear:
    ; Wipe both program records plus padding and the whole packet page.
    xor eax,eax
    mov edi,BUILDS+3*656
    mov ecx,(FRAMES-BUILDS-3*656)/8
    rep stosq
    mov edi,COPY
    mov ecx,512
    rep stosq
    mov edi,ROW(10)
    mov ax,0x1720
    mov ecx,74
    rep stosw
    mov edi,ROW(14)
    mov ax,0x0720
    mov ecx,74
    rep stosw
    ret

desk_compile_timeout:
    mov esi,compiler_expired
    jmp desk_stop
desk_halt:
    mov esi,halted
    jmp desk_stop
desk_exit:
    mov esi,stopped_ui
desk_stop:
    cli
    cld
    mov esp,STACK_TOP
    push rsi
    call desk_clear
    paint 9,locked,0x0c
    pop rsi
    mov edi,ROW(14)
    mov ah,0x0c
    call draw_text
    jmp park

key_loop:
    in al,0x64
    test al,0xc0
    jnz desk_halt
    test al,1
    jnz .key
    pause
    jmp key_loop
.key:
    test al,0x20
    jnz desk_halt
    in al,0x60
    ; Never decode the second byte of an extended key as Enter or Shift.
    cmp byte [SHIFT_STATE+1],0
    je .prefix
    mov byte [SHIFT_STATE+1],0
    jmp key_loop
.prefix:
    cmp al,0xe0
    jne .base
    mov byte [SHIFT_STATE+1],1
    jmp .poison
.base:
    cmp al,0xe0
    ja desk_halt              ; Pause sequence or controller error
    cmp al,0x2a
    jne .right
    or byte [SHIFT_STATE],1
    jmp key_loop
.right:
    cmp al,0x36
    jne .leftup
    or byte [SHIFT_STATE],2
    jmp key_loop
.leftup:
    cmp al,0xaa
    jne .rightup
    and byte [SHIFT_STATE],2
    jmp key_loop
.rightup:
    cmp al,0xb6
    jne .plain
    and byte [SHIFT_STATE],1
    jmp key_loop
.plain:
    test al,0x80
    jnz key_loop
    cmp al,0x44             ; F10
    je desk_exit
    cmp al,1
    je .cancel
    cmp al,0x1c
    je .submit
    test r13d,r13d
    jnz key_loop
    cmp al,0x0e
    je .erase
    cmp r12d,72
    jae .poison
    cmp al,0x39
    ja .poison
    movzx eax,al
    cmp byte [SHIFT_STATE],0
    je .unshifted
    add eax,58
.unshifted:
    mov al,[keymap+rax]
    test al,al
    jz .poison
    mov [LINE+r12],al
    cmp al,9
    jne .echo
    mov al,0x1a
.echo:
    mov ah,0x1f
    mov [ROW(10)+r12*2],ax
    inc r12d
    mov word [ROW(10)+r12*2],0x1f5f
    jmp key_loop
.erase:
    test r12d,r12d
    jz key_loop
    dec r12d
    mov byte [LINE+r12],0
    mov dword [ROW(10)+r12*2],0x17201f5f
    jmp key_loop
.poison:
    mov r13d,1
    paint 9,invalid,0x0c
    jmp key_loop
.cancel:
    mov esi,cancel
    jmp desk_feedback
.submit:
    test r13d,r13d
    jnz .bad
    xor eax,eax
    xor edx,edx
.digit:
    cmp edx,r12d
    jae .bad
    movzx ecx,byte [LINE+rdx]
    cmp cl,' '
    je .separator
    sub ecx,'0'
    cmp ecx,9
    ja .bad
    imul rax,rax,10
    add rax,rcx
    mov rsi,rax
    shr rsi,32
    jnz .bad
    inc edx
    jmp .digit
.separator:
    test edx,edx
    jz .bad
    inc edx
    ; Admission is already complete; never trim an overlength prefix.
    ; Avoid spending recursive reader depth skipping trailing padding.
.trim:
    cmp edx,r12d
    jae .bad
    mov cl,[LINE+r12-1]
    cmp cl,' '
    je .shorter
    cmp cl,9
    jne .submit_source
.shorter:
    dec r12d
    jmp .trim
.submit_source:
    sub r12d,edx
    mov [PACKET+6],eax
    mov [PACKET+4],r12w
    lea esi,[LINE+rdx]
    mov edi,PACKET+10
    mov ecx,r12d
    rep movsb
    paint 9,busy,0x0e
    inc dword [SUBMITTED]
    jz fail_task
%ifdef TEST_DESK_DAMAGE
    cmp dword [SUBMITTED],2
    jne .verify
    xor byte [BUILDS+656],1
.verify:
%endif
    ; Compare all three retained records before reusing either compiler.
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
.bad:
    mov esi,format
    jmp desk_feedback

keymap:
    db 0,0,'1234567890-=',0,9,'qwertyuiop',0,0,0,0,'asdfghjkl;',0,0,0,0,'zxcvbnm',0,0,0,0,0,0,' '
    times -((($-keymap)!=58) & 1) db 0
    db 0,0,'!@#$%^&*()_+',0,9,'QWERTYUIOP',0,0,0,0,'ASDFGHJKL:',0,0,0,0,'ZXCVBNM<>?',0,0,0,' '
    times -((($-keymap)!=116) & 1) db 0
desk_title db 'AXIOM   /   LISP WORKBENCH                                  SEED 41',0
working db 'Building compiler...',0
matched db 'Compiler ready   /   3 matching builds',0
help db 'Enter x (0 to 4294967295), a space, then a Lisp expression.',0
example db 'Example:  40 (+ x 2)',0
prompt db 'READY   /   72 characters maximum          ',0
busy db 'RUNNING                                   ',0
invalid db 'INPUT REFUSED   /   Esc to clear          ',0
locked db 'STOPPED   /   reboot to restart           ',0
last db 'LAST RESULT',0
counter db 'Submitted:',0
keys db 'Enter  Run       Backspace  Edit       Esc  Clear       F10  Stop',0
scope db 'Read-only boot   /   local keyboard and display   /   no saved programs',0
welcome db 'No program submitted.',0
value db 'Value: ',0
syntax db 'Compiler refused the program.',0
runtime db 'Program stopped: invalid operation or resource limit.',0
timeout db 'Program stopped by the timer.',0
format db 'Input refused. Check the number, expression and length.',0
cancel db 'Cleared.',0
compiler_expired db 'Compiler time limit reached. Reboot to try again.',0
halted db 'Safety stop. No further program will run.',0
stopped_ui db 'Session ended.',0
