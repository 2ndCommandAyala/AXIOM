; Two distinct user pages, built separately. Only a 1,024-byte answer and
; a length cross back to the supervisor. No access to policy or inputs.
bits 64
default abs
%define ANSWER 0x112000
    and edi,7                   ; 0 ordinary, 1..4 controlled faults
    cmp edi,4
    jne begin
stall:
    jmp stall
begin:
    xor ecx,ecx
row:
    mov eax,ecx
    shr eax,8
    inc eax                     ; declared duration A
    mov ebx,ecx
    shr ebx,6
    and ebx,3
    inc ebx                     ; declared duration B
    mov edx,ecx
    shr edx,3
    and edx,7
    inc edx                     ; deadline A
    mov esi,ecx
    and esi,7
    inc esi                     ; deadline B
    xor r8d,r8d                 ; proposed order
%ifdef LEARNED89
    sub edx,eax
    sub edx,ebx
    cmp dl,[rel thresholds]
    jle emit
    sub esi,ebx
    sub esi,eax
    cmp sil,[rel thresholds+1]
    setle r8b
%else
    ; Direct rule: evaluate both schedules on all four duration pairs.
    ; Keep a gain flag and a separate veto. Never consult a trained value.
    xor r9d,r9d
    xor r10d,r10d
pair:
    mov r11d,r9d
    and r11d,1
    add r11d,eax                ; u
    mov r12d,r9d
    shr r12d,1
    add r12d,ebx                ; v
    lea r13d,[r11+r12]          ; u+v
    ; max(0, finish - deadline) for A under AB and BA.
    mov r14d,r13d
    sub r11d,edx
    jnc a_ab
    xor r11d,r11d
a_ab:
    sub r14d,edx
    jnc a_ba
    xor r14d,r14d
a_ba:
    cmp r14d,r11d
    jbe b_both
    mov r10b,1
b_both:
    ; B cannot be later under BA. Retain any strict gain.
    sub r13d,esi
    jnc b_ab
    xor r13d,r13d
b_ab:
    sub r12d,esi
    jnc b_ba
    xor r12d,r12d
b_ba:
    cmp r12d,r13d
    jae next
    mov r8b,1
next:
    inc r9d
    cmp r9d,4
    jb pair
    test r10b,r10b
    jz emit
    xor r8d,r8d
%endif
emit:
    mov [ANSWER+rcx],r8b
    inc ecx
    cmp ecx,1024
    jb row
    cmp edi,1
    jne valid
    mov byte [ANSWER+1022],1    ; deliberately violates the queue bound
valid:
    cmp edi,2
    jne length
    mov byte [ANSWER+1023],255
length:
    mov eax,1024
    cmp edi,3
    jne done
    dec eax
done:
    int 32
    ud2
%ifdef LEARNED89
thresholds: incbin 'build/tree79.dat'
%endif
    times -((($-$$)>4096)&1) db 0
