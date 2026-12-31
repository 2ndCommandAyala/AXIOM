; Seed 102: group input is read-only at CPL3. No new page or device.
; The receipt is supervisor-owned, volatile and never an authorization.
%define R102 (K101+0xf00)
%define SAMPLE102 (K101+0xd00)
%define TEST102 (K101+28)
%define TOTAL102 133

; Clear the outcome and metrics for a new choice or a role boundary.
reset102:
    push rax
    push rdi
    push rcx
    xor eax,eax
    mov edi,R102
    mov ecx,32
    rep stosq
    pop rcx
    pop rdi
    pop rax
    ret
; Source is chosen once at the prompt. Only the indicated operand of
; these two refusal controls may vary, and only before compilation.
diagnostic102:
    mov eax,[KIND101]
    cmp eax,2
    jb .done
    cmp eax,3
    ja .done
    mov esi,[sources101+rax*8]
    mov ecx,[sources101+rax*8+4]
    mov edi,SAMPLE102
    rep movsb
    mov al,[TEST102]
    add al,48
    mov [SAMPLE102+8],al
.done:
    ret
slot102:
    cmp al,2
    jb .ordinary
    cmp al,9
    ja .ordinary
    sub al,2
    mov edx,[KIND101]
    cmp edx,5
    jne .check
    cmp al,2
    ja screen77.wait
    jmp .set
.check:
    sub edx,2
    cmp edx,1
    ja screen77.wait
.set:
    mov [TEST102],al
    call diagnostic102
    mov esi,read101
    jmp screen77
.ordinary:
    jmp key101.compile

; Each count is zero; input strings are unavailable. Only the prefix
; through byte 95 and scalar at +3076 in each view can be consumed.
group102:
    sub eax,5
    cmp eax,128
    jae fail_task
    mov dword [INPUT],5
    cmp dword [KIND101],5
    jne .plain
    movzx ecx,byte [TEST102]
    cmp ecx,2
    ja fail_task
    cmp al,[stalls102+rcx]
    jne .plain
    mov dword [INPUT],6
.plain:
    shl eax,3
    movzx edx,word [P101]
    test edx,edx
    jz fail_task
    cmp edx,92
    ja fail_task
    mov ebx,D101
.copy:
    mov [rbx],dx
    mov [rbx+3076],eax
    lea edi,[rbx+4]
    mov esi,P101+2
    mov ecx,edx
    rep movsb
    inc eax
    add ebx,96
    cmp ebx,D101+8*96
    jb .copy
    jmp launch77

; Hardware has revoked UTEXT, USTACK and D before reading EVENT.
accept102:
    mov rax,[EVENT+56]
    mov rcx,rax
    shr rcx,32
    cmp rcx,1
    jne reject101
    cmp eax,255
    ja reject101
    mov edx,[STEP101]
    sub edx,5
    cmp edx,128
    jae fail_task
    shl edx,3
    mov ecx,8
.bit:
    mov ebx,eax
    and ebx,1
    mov [PENDING77+rdx],bl
    mov [SAVE101+rdx],bl
    shr eax,1
    inc edx
    loop .bit
    inc dword [STEP101]
    cmp dword [STEP101],TOTAL102
    jb invoke101
    mov byte [R102],2
    mov byte [MODE77],11
    mov esi,proposal101
    jmp screen77

; One atomic return per group: 1:byte or 0:0. User code receives no
; scheduler history, authority or hint about which gates will pass.
; Entry stubs and existing lisp.bin are one contiguous relocated RX span.
user102:
    test edi,edi
    jz .compiler
    mov r14d,edi
    xor r12d,r12d
    xor r13d,r13d
.next:
    cmp r14d,6
    jne .run
    cmp r12d,1
    jne .run
.stall:
    jmp .stall
.run:
    ; VM has returned; no live native frame in this page.
    xor eax,eax
    mov edi,USTACK
    mov ecx,512
    rep stosq
    imul edi,r12d,96
    add edi,D101
    mov esi,USTACK
    mov edx,5
    call .eval
    mov rcx,rax
    shr rcx,32
    cmp rcx,1
    jne .bad
    cmp eax,1
    ja .bad
    mov ecx,r12d
    shl eax,cl
    or r13d,eax
    inc r12d
    cmp r12d,8
    jb .next
    mov eax,r13d
    bts rax,32
    jmp .report
.bad:
    xor eax,eax
    jmp .report
.compiler:
    mov edx,edi
    mov edi,D101
    mov esi,USTACK
    call .eval
.report:
    int 32
userReturn102:
    ud2
user102.eval: incbin 'build/lisp.bin'
endUser102:
    times -(((endUser102-user102)>4096)&1) db 0

; Last grant returned, not one that was only being prepared.
; Sample rejected returns separately; never add them to admitted cost.
sample102:
    mov eax,[STEP101]
    mov [R102+4],eax
    mov eax,[0x100234]
    mov [R102+8],eax
    mov eax,[EVENT]
    mov [R102+20],eax
    movzx eax,word [TICK80]
    mov [R102+24],eax
    movzx eax,byte [LATE77]
    mov [R102+28],eax
    ret
admit102:
    mov eax,[COST101]
    mov [R102+12],eax
    mov eax,[MAX101]
    mov [R102+16],eax
    ret

; Text uses decimal counters. Never print bytecode, returned values,
; operator input, work content or task addresses in this receipt.
halt102:
    cmp byte [R102],0
    je .clear
    mov byte [R102],5
    call show102
.clear:
    xor eax,eax
    mov edi,D101
    mov ecx,1024
    rep stosq
    ret
show102:
    movzx eax,byte [R102]
    test eax,eax
    jz .done
    cmp eax,14
    ja fail_task
    push rax
    mov edi,0xb8000+23*160
    mov ax,0x0720
    mov ecx,160
    rep stosw
    pop rax
    mov edi,0xb8000+23*160
    mov esi,[labels102+rax*4]
    call paint77
    mov eax,[R102+4]
    cmp dword [R102+8],0
    je .done
    cmp eax,5
    jb .build
    mov esi,range102
    call paint77
    mov eax,[R102+4]
    sub eax,5
    lea eax,[rax*8+1]
    push rax
    call number102
    mov ax,0x0b2d
    stosw
    pop rax
    add eax,7
    jmp .write
.build:
    mov esi,build102
    call paint77
    mov eax,[R102+4]
    inc eax
.write:
    call number102
    mov esi,arms102
    call paint77
    mov eax,[R102+8]
    call number102
    mov edi,0xb8000+24*160
    mov esi,spent102
    call paint77
    mov eax,[R102+12]
    call number102
    mov esi,peak102
    call paint77
    mov eax,[R102+16]
    call number102
    mov esi,last102
    call paint77
    mov eax,[R102+24]
    call number102
.done:
    ret
number102:
    mov ecx,10
    xor edx,edx
    div ecx
    push rdx
    test eax,eax
    jz .end
    call number102
.end:
    pop rax
    add ax,0x0b30
    stosw
    ret
labels102 dd 0,built102,table102,cancel102,leave102,stop102,invalid102,irq102,pending102,badtick102,busy102,refused102,checked102,active102,restored102
built102 db 'Compiled',0
table102 db 'Table complete',0
cancel102 db 'Cancelled',0
leave102 db 'Menu requested',0
stop102 db 'Operator stop',0
invalid102 db 'Invalid result',0
irq102 db 'Timer delivered',0
pending102 db 'Timer pending',0
badtick102 db 'Invalid tick count',0
busy102 db 'Source selected',0
refused102 db 'Gate refused',0
checked102 db 'Gate passed',0
active102 db 'Activated',0
restored102 db 'Withdrawn',0
range102 db ' / last rows ',0
build102 db ' / last build call ',0
arms102 db ' / total launches ',0
spent102 db 'Timed ticks ',0
peak102 db ' / peak ',0
last102 db ' / last latch ',0
stalls102 db 2,64,127
