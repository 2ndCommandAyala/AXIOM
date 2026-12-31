; Read-only extra payload, loaded and CRC checked before role confirmation.
; D: one temporary user data page, NX. K: private supervisor records, NX.
; Only the original compiled VM and a tiny entry stub are executable at CPL3.
%define D101 0x18000
%define K101 0x19000
%define DP101 (PT+24*8)
%define STEP101 K101
%define KIND101 (K101+4)
%define COST101 (K101+8)
%define MAX101 (K101+12)
%define RET101 (K101+16)
%define C101 (K101+0x40)
%define B101 (K101+0x300)
%define P101 (K101+0x600)
%define SAVE101 (K101+0x900)

close101:
    push rax
    push rcx
    push rdi
    mov dword [DP101],D101|3
    call flush
    mov edi,D101
    xor eax,eax
    mov ecx,512
    rep stosq
    pop rdi
    pop rcx
    pop rax
    ret
clear101:
    push rax
    push rcx
    push rdi
    mov edi,K101
    xor eax,eax
    mov ecx,512
    rep stosq
    pop rdi
    pop rcx
    pop rax
    ret

choose101:
    ; Earlier dispatch logic handles F10, F9, F4 and every non-idle mode.
    xor edx,edx
    cmp al,38                       ; L
    je .choose
    inc edx
    cmp al,35                       ; H: earlier A threshold
    je .choose
    inc edx
    cmp al,59                       ; F1: value 2
    je .choose
    inc edx
    cmp al,60                       ; F2: no value
    je .choose
    inc edx
    cmp al,61                       ; F3: incomplete syntax
    je .choose
    inc edx
    cmp al,63                       ; F5: deliberate timeout at row 18
    jne screen77.learn101
.choose:
    call clear101
    mov [KIND101],edx
    mov byte [MODE77],9
    mov byte [CHECKED89],0
    mov dword [BAD77],0
    mov esi,read101
    jmp screen77

source101:
    mov eax,[KIND101]
    cmp eax,5
    ja fail_task
    mov esi,[sources101+rax*8]
    mov ecx,[sources101+rax*8+4]
    ret

legend101:
    cmp byte [MODE77],9
    jb .done
    mov edi,0xb8000+160*14
    mov ax,0x0720
    mov ecx,9*80
    rep stosw
    call source101
    mov edi,0xb8000+160*14
    mov edx,edi
.next:
    lodsb
    cmp al,10
    je .newline
    mov ah,0x0f
    stosw
    jmp .step
.newline:
    add edx,160
    mov edi,edx
.step:
    loop .next
    mov edi,0xb8000+160*10
    mov ax,0x0720
    mov ecx,240
    rep stosw
    mov edi,0xb8000+160*10
    mov esi,keys101
    call paint77
    cmp dword [KIND101],5
    jne .done
    mov esi,expiry101
    mov edi,0xb8000+160*12
    call paint77
.done:
    ret

leave101:
    call close101
    mov esi,left101
    jmp notice77
key101:
    cmp byte [K101+24],0
    jne leave101
    cmp al,1
    je .cancel
    cmp al,0x3e
    je rollback77
    cmp byte [MODE77],9
    jne .evaluate
    cmp al,64                       ; F6: two translations, no execution
    jne screen77.wait
    inc dword [MODEL77]
    mov esi,working101
    jmp .start
.evaluate:
    cmp byte [MODE77],10
    jne .submit
    cmp al,18                       ; E
    jne screen77.wait
    mov esi,running101
.start:
    mov edi,0xb8000+480
    mov ax,0x0720
    mov ecx,80
    rep stosw
    mov edi,0xb8000+480
    call paint77
    jmp invoke101
.cancel:
    mov esi,cancel77
    jmp notice77
.submit:
    cmp byte [MODE77],11
    jne fail_task
    cmp al,19                       ; R: explicit independent check
    jne screen77.wait
    cmp dword [STEP101],1029
    jne fail_task
    call same101
    mov edi,PENDING77
    mov esi,1024
    call checker77
    mov [BAD77],eax
    cmp eax,1027
    je .tie
    cmp eax,17
    je .unsafe
    test eax,eax
    jnz .bad
    ; Only the ordinary immutable source can be named on this format.
    cmp dword [KIND101],0
    jne .bad
    mov byte [CHECKED89],8
    mov byte [MODE77],1
    mov esi,ask77
    jmp screen77
.tie:
    mov esi,tie79
    jmp notice77
.unsafe:
    mov esi,badrow101
    jmp notice77
.bad:
    mov esi,unsafe77
    jmp notice77

confirm101:
    cmp dword [KIND101],0
    jne fail_task
    cmp dword [STEP101],1029
    jne fail_task
same101:
    mov esi,SAVE101
    mov edi,PENDING77
    mov ecx,128
    repe cmpsq
    jne fail_task
    ret

invoke101:
    ; The input mapping was reset and erased by the last revocation.
    mov byte [CURRENT],8
    mov dword [INPUT],0
    mov eax,[STEP101]
    test eax,eax
    jnz .again
    mov esi,bootstrap101
    mov edi,D101
    mov ecx,405                ; length, source length, compiler A only
    rep movsb
    jmp .self
.again:
    cmp eax,5
    jae .row
    mov esi,B101
    call code101
    cmp dword [STEP101],3
    jb .self
    call source101
    jmp .attach
.self:
    mov esi,compiler101
    mov ecx,1012
.attach:
    mov [D101+2],cx
    mov edi,D101+1028
    rep movsb
    jmp launch77
.row:
    sub eax,5
    cmp eax,1024
    jae fail_task
    mov [D101+3076],eax
    mov dword [INPUT],5
    cmp dword [KIND101],5
    jne .normal
    cmp eax,17
    jne .normal
    mov dword [INPUT],6
.normal:
    mov esi,P101
    call code101
    jmp launch77
code101:
    movzx ecx,word [rsi]
    test ecx,ecx
    jz fail_task
    cmp ecx,640
    ja fail_task
    mov [D101],cx
    add esi,2
    mov edi,D101+4
    rep movsb
    ret

select101:
    mov dword [DP101],D101|5
    mov esi,user101
    mov ecx,endUser101-user101
    ret

; Before revocation: verify actual program, copy only a bounded
; translation for compilation. No evaluation stack crosses to policy.
stage101:
    cmp byte [CURRENT],8
    jne stage90
    jmp text101
capture101:
    call text101
    jmp .input
text101:
    mov esi,user101
    mov edi,UTEXT
    mov ecx,endUser101-user101
    repe cmpsb
    jne fail_task
    ret
capture101.input:
    mov rax,[DP101]
    mov [RET101],rax
    and al,0x9f
    mov rdx,0x8000000000018005
    cmp rax,rdx
    jne fail_task
    cmp dword [STEP101],5
    jae .done
    mov rcx,[EVENT+56]
    test rcx,rcx
    jz .done
    cmp rcx,640
    ja .done
    mov [C101],cx
    mov edi,C101+2
    mov esi,USTACK
    rep movsb
.done:
    ret

finish101:
    mov qword [EVENT+120],0
    call 0x13800
    cmp byte [K101+24],0
    jne leave101
    mov esi,timeout101
    cmp qword [EVENT],40
    je notice77
    cmp byte [LATE77],0
    jne notice77
    movzx eax,word [TICK80]
    test eax,eax
    jz notice77
    cmp eax,59659
    ja notice77
    add [COST101],eax
    cmp [MAX101],eax
    jae .cost
    mov [MAX101],eax
.cost:
    cmp qword [EVENT],32
    jne reject101
    cmp qword [EVENT+40],UTOP
    jne reject101
    cmp qword [EVENT+16],UTEXT+userReturn101-user101
    jne reject101
    cmp dword [STEP101],5
    jae .value
    movzx eax,word [C101]
    test eax,eax
    jz reject101
    cmp [EVENT+56],rax
    jne reject101
    mov esi,compiler101
    mov ecx,1012
    cmp dword [STEP101],3
    jb .verify
    call source101
.verify:
    mov edi,esi
    mov esi,ecx
    mov edx,C101
    call check101
    test eax,eax
    jz reject101
    mov edi,B101
    cmp dword [STEP101],3
    jb .copy
    mov edi,P101
.copy:
    mov esi,C101
    mov ecx,82
    cmp dword [STEP101],0
    je .save
    cmp dword [STEP101],3
    je .save
    repe cmpsq
    jne reject101
    jmp .clear
.save:
    rep movsq
.clear:
    xor eax,eax
    mov edi,C101
    mov ecx,82
    rep stosq
    inc dword [STEP101]
    cmp dword [STEP101],5
    jb invoke101
    mov byte [MODE77],10
    mov esi,translated101
    jmp screen77
.value:
    mov rax,[EVENT+56]
    mov rcx,rax
    shr rcx,32
    cmp rcx,1
    jne reject101
    cmp eax,1
    ja reject101
    mov edx,[STEP101]
    sub edx,5
    cmp edx,1024
    jae reject101
    mov [PENDING77+rdx],al
    mov [SAVE101+rdx],al
    inc dword [STEP101]
    cmp dword [STEP101],1029
    jb invoke101
    mov byte [MODE77],11
    mov esi,proposal101
    jmp screen77
reject101:
    mov esi,invalid101
    jmp notice77

; A single invocation has a fresh stack, its own scalar and no I/O.
user101:
    cmp edi,6
    jne .enter
.stall:
    jmp .stall
.enter:
    mov edx,edi
    mov edi,D101
    mov esi,USTACK
    call .eval
    int 32
userReturn101:
    ud2
user101.eval: incbin 'build/lisp.bin'
endUser101:
    times -(((endUser101-user101)>4096)&1) db 0
check101: incbin 'build/check101.bin'
bootstrap101: incbin 'build/bootstrap.dat',0,405
compiler101: incbin 'lisp/compiler.lisp'
sources101:
    dd good101,bad101-good101,bad101,two101-bad101
    dd two101,loop101-two101,loop101,short101-loop101
    dd short101,end101-short101,good101,bad101-good101
good101: incbin 'workflows/window/direct101.lisp'
bad101: incbin 'build/unsafe101.lisp'
two101: db '2',10
loop101: db '(r x)',10
short101: db '(+ x',10
end101:
keys101 db 'F6 build   E evaluate   R check   Esc cancel   F9 menu    F10 stop',0
left101 db 'Proposal erased. F9 again for menu. Incumbent retained.',0
read101 db 'Read source. F6 builds only. No activation.',0
working101 db 'Rebuilding compiler and checking translation...',0
translated101 db 'Compiled twice. E evaluates 1024 rows. No authority.',0
running101 db 'Evaluating isolated rows. F10 requests stop.',0
proposal101 db 'Table ready. R checks it. No authority.',0
invalid101 db 'Lisp result refused. Proposal erased.',0
timeout101 db 'Lisp time expired. Proposal erased.',0
expiry101 db 'Test: force timer expiry on row 18.',0
badrow101 db 'Row 17 refused. Incumbent retained.',0
