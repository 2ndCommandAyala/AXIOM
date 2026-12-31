; G100: no data or fitted thresholds. Decode the same rows as W.
; Arguments, return slot, fault controls and supervisor bounds are identical.
bits 64
default abs
%define ANSWER 0x112000
    and edi,7
    cmp edi,4
    jne begin
stall:
    jmp stall
begin:
    xor ecx,ecx
row:
    mov eax,ecx
    shr eax,8
    inc eax
    mov ebx,ecx
    shr ebx,6
    and ebx,3
    inc ebx
    mov edx,ecx
    shr edx,3
    and edx,7
    inc edx
    mov esi,ecx
    and esi,7
    inc esi
    xor r8d,r8d
    lea eax,[rax+rbx+2]         ; both durations at declared maximum
    cmp edx,eax
    jb emit                    ; A may miss its own deadline
    cmp esi,eax
    setb r8b                   ; B gains strictly for some duration pair
emit:
    mov [ANSWER+rcx],r8b
    inc ecx
    cmp ecx,1024
    jb row
    cmp edi,1
    jne valid
    mov byte [ANSWER+1022],1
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
    times -((($-$$)>4096)&1) db 0
