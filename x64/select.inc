; Trusted simulation state. This image has no serial input, writable
; disk or control path from a worker. Only READY_OUTPUT marks a result.
%define REF 0xd400
%define TABLE 0xd540
%define COUNT 0xd600
%define RECORDS (COUNT+2)
%ifdef KEEP_LAB
%define DONE44 0x117a00
%define ROWS44 16
%endif
%define MODE 0x100230
%define KEY_DOWN 0x100231
%define READY_OUTPUT 0x100232
%define CUR 0x100234
%define CHANGED 0x100238
%define SKIPPED 0x10023c
%define OUTPUT 0x100500
%define TEMP 0x100900
%define PREVIEW 0x39
%define ACTIVE43 0xcc
%define BLOCKED 0xf0
%define SCREEN 0xb8000
%define AT(n) (SCREEN+160*n+6)
%define TXT(label) (0xe000+label-screen_text)
%macro label43_at 3
    mov edi,AT(%1)
    mov esi,TXT(%2)
    mov ah,%3
    call text43
%endmacro

text43:
    lodsb
    test al,al
    jz .end
    stosw
    jmp text43
.end:
    ret
number43:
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
    mov edi,SCREEN
    mov ax,0x0720
    mov ecx,2000
    rep stosw
    label43_at 1,title43,0x0b
    label43_at 3,label43,7
    label43_at 6,boot43,0x0e
    label43_at 18,gate43,7
    label43_at 21,guide43,0x0b
    mov dword [MODE],0
    ret

desk_compile_timeout:
%ifdef TWIN_LAB
    mov byte [0x117a72],8
    jmp desk_halt
%endif
desk_syntax:
desk_runtime:
desk_value:
desk_halt:
    cli
    cld
    mov esp,STACK_TOP
    mov dword [MODE],BLOCKED
%ifdef LINK_LAB
    jmp stop50
%endif
%ifdef TWIN_LAB
    jmp stop46
%endif
    call clear43
    label43_at 6,halt43,0x0c
    jmp park

; Stage only the frozen source. No operator-chosen code or input addresses.
desk_ready:
    mov word [PACKET+4],875
    mov esi,0xd000
    mov edi,PACKET+10
    mov ecx,875
    rep movsb
    jmp obs_finish.next

pin43:
    mov esi,REF
    mov edi,BUILDS+3*656
    mov ecx,292
    repe cmpsb
    jne .bad
    mov esi,REF
    mov edi,BUILDS+4*656
    mov ecx,292
    repe cmpsb
    jne .bad
    cmp word [REF],290
    ret
.bad:
    ret

select_ready:
    call pin43
    jne desk_halt
%ifdef INBOX_LAB
    ; There must be no preloaded queues, including after the count field.
    xor eax,eax
    mov edi,COUNT
    mov ecx,(0xdfe0-COUNT)/8
    repe scasq
    jne desk_halt
    mov edi,RECORDS
    mov esi,TABLE
    call local_check
    cmp eax,24
    jae desk_halt
%ifdef ROUTE_LAB
    call boot53
%elifdef LINK_LAB
    jmp start50
%else
    call boot45
%endif
%else
    movzx eax,word [COUNT]
    dec eax
    cmp eax,255
    ja desk_halt
    ; Validate the order table even when the candidate is never selected.
    mov edi,RECORDS
    mov esi,TABLE
    call local_check
    cmp eax,24
    jae desk_halt
    call clear43
    movzx ecx,word [COUNT]
    mov esi,RECORDS
.row:
    mov edx,4
.job:
    lodsb
    dec al
    cmp al,7
    ja desk_halt
    lodsb
    dec al
    cmp al,19
    ja desk_halt
    dec edx
    jnz .job
%ifdef KEEP_LAB
    cmp byte [rsi],1
    jne desk_halt
%endif
    inc esi
    loop .row
%ifdef KEEP_LAB
    cmp word [COUNT],256
    jne desk_halt
    call recover44
%endif
%endif
    jmp arrival43_mode

clear43:
    mov byte [READY_OUTPUT],0
    xor eax,eax
    mov edi,CUR
    stosd
    stosd
    stosd
    mov edi,OUTPUT
    mov ecx,256
    rep stosq
    mov edi,SCREEN+160*6
    mov ecx,80*10
    mov ax,0x0720
    rep stosw
    ret

arrival43_mode:
    mov byte [MODE],0
redraw43:
    call clear43
    call display_mode
%ifndef INBOX_LAB
    label43_at 9,empty43,7
%endif
%ifdef KEEP_LAB
    call report44
%endif
    jmp listen43

display_mode:
    mov esi,TXT(arrival43)
    mov ah,0x0b
    cmp byte [MODE],0
    je .draw
    mov esi,TXT(preview43)
    mov ah,0x0e
    cmp byte [MODE],PREVIEW
    je .draw
    mov esi,TXT(active43)
    mov ah,0x0a
    cmp byte [MODE],ACTIVE43
    je .draw
    mov esi,TXT(locked43)
    mov ah,0x0c
    cmp byte [MODE],BLOCKED
    jne desk_halt
.draw:
    mov edi,AT(6)
    jmp text43

; Require matching make and break, no chord or intervening make.
listen43:
%ifdef ROUTE_LAB
    cmp byte [0x11afff],0
    je .local
    call poll50
.local:
%elifdef LINK_LAB
    call poll50
%endif
    in al,0x64
    test al,0xc0
    jnz desk_halt
    test al,1
    jnz .input
%ifdef PAIR_LAB
%ifdef HANDOFF_LAB
    cmp byte [0x11afff],1
    je listen43
%endif
    jmp tick56
%endif
%ifdef DUE_LAB
    cmp byte [0x11a800],1
    jne .idle
    cmp byte [KEY_DOWN],0
    jne .idle
    jmp tick54
.idle:
%ifdef IDLE_LAB
    cmp byte [0x118000],5
    je sleep55
%endif
%endif
    pause
    jmp listen43
.input:
    test al,0x20
    jnz desk_halt
    in al,0x60
    cmp al,0xe0
    jae desk_halt
    test al,0x80
    jnz .up
    cmp byte [KEY_DOWN],0
    jne listen43.cancel
    mov [KEY_DOWN],al
    jmp listen43
.up:
    and al,0x7f
    cmp al,[KEY_DOWN]
    jne listen43.cancel
    mov byte [KEY_DOWN],0
    cmp al,0x44                  ; F10
    je desk_halt
%ifdef ROUTE_LAB
    cmp byte [0x11afff],0
    jne key50
%elifdef LINK_LAB
    jmp key50
%endif
%ifdef INBOX_LAB
%ifdef TWIN_LAB
    cmp byte [0x117a71],0
    jne recovery_key46
%endif
    jmp key45
command45:
%endif
    cmp byte [MODE],PREVIEW
    jne .normal
    cmp al,0x15                  ; Y
    jne arrival43_mode
    call pin43
    jne withdraw43
    mov byte [MODE],ACTIVE43
    jmp redraw43
.normal:
    cmp al,0x1c                  ; Enter
    je run43
    cmp byte [MODE],BLOCKED
    je listen43
    cmp al,0x13                  ; R
    je arrival43_mode
    cmp al,0x19                  ; P
    jne listen43
    cmp byte [MODE],0
    jne listen43
    call pin43
    jne withdraw43
    mov byte [MODE],PREVIEW
    jmp redraw43
listen43.cancel:
    mov byte [KEY_DOWN],0
%ifdef ROUTE_LAB
    cmp byte [0x11afff],0
    jne cancel50
%elifdef LINK_LAB
    jmp cancel50
%endif
%ifdef INBOX_LAB
%ifdef TWIN_LAB
    cmp byte [0x117a71],0
    jne prompt46
%endif
    jmp cancel45
%endif
    cmp byte [MODE],PREVIEW
    je arrival43_mode
    jmp listen43

run43:
%ifdef INBOX_LAB
    test byte [DONE44],1
    jz listen43
%endif
%ifdef KEEP_LAB
    cmp dword [DONE44],16
    jae listen43
%endif
    call clear43
    call display_mode
    label43_at 9,work43,0x0e
    cmp byte [MODE],ACTIVE43
    jne publish43                ; zero records denote arrival
next43:
%ifdef TEST_SELECT_DAMAGE
    cmp dword [CUR],1
    jne .intact
    xor byte [BUILDS+4*656+2],1
.intact:
%endif
    call pin43
    jne withdraw43
    call get_row
    cmp byte [rsi+8],1
    jne skip43
    mov dword [INPUT],4
    jmp obs_finish.next

get_row:
%ifdef INBOX_LAB
    mov esi,0x117a60
%else
    imul esi,[CUR],9
%ifdef KEEP_LAB
    imul eax,[DONE44],144
    add esi,eax
%endif
    add esi,RECORDS
%endif
    ret

select_stage:
    call get_row
    mov word [LREAD+2],104
    mov edi,LREAD+1028
    movsq
    mov esi,TABLE
    mov ecx,12
    rep movsq
    ret

select_check:
    call pin43
    jne withdraw43
    cmp byte [PROOF],1
    jne withdraw43
    mov rax,[EVENT+56]
    shr rax,32
    cmp rax,1
    jne withdraw43
    cmp dword [EVENT+56],24
    jae withdraw43
    call get_row
    mov edi,esi
    mov esi,TABLE
    call local_check
    cmp eax,[EVENT+56]
    jne withdraw43
    mov ah,1                   ; verified candidate, including zero index
    test al,al
    jz record43
    inc dword [CHANGED]
    jmp record43
skip43:
    inc dword [SKIPPED]
    mov eax,0x200              ; bound unavailable or out of contract
record43:
    mov ecx,[CUR]
    mov [TEMP+rcx*4],eax
    inc dword [CUR]
%ifdef INBOX_LAB
    mov eax,1
%elifdef KEEP_LAB
    mov eax,ROWS44
%else
    movzx eax,word [COUNT]
%endif
    cmp eax,[CUR]
    jne next43

publish43:
%ifdef INBOX_LAB
    jmp outcome45
%elifdef KEEP_LAB
    call append44
%endif
    mov edi,OUTPUT
    mov esi,TEMP
    mov ecx,128
    rep movsq
    xor eax,eax
    mov edi,TEMP
    mov ecx,128
    rep stosq
    label43_at 11,first43,7
    movzx eax,byte [OUTPUT]
    lea esi,[rax*4+TABLE]
    mov ecx,4
.first:
    lodsb
    add al,'1'
    mov ah,0x0f
    stosw
    add edi,2
    loop .first
    label43_at 13,counts43,7
    mov edi,AT(13)+16
%ifdef KEEP_LAB
    mov eax,ROWS44
%else
    movzx eax,word [COUNT]
%endif
    call number43
    mov edi,AT(13)+52
    mov eax,[CHANGED]
    call number43
    mov edi,AT(13)+102
    mov eax,[SKIPPED]
    call number43
%ifdef KEEP_LAB
    call report44
%endif
    ; Publish the visible completion message only after all counters.
    label43_at 9,batch43,0x0a
    mov byte [READY_OUTPUT],1
    jmp listen43

withdraw43:
    mov byte [MODE],BLOCKED
    jmp redraw43

local_check:
    incbin 'build/select.bin'
