; The existing link page is supervisor-only, writable and non-executable.
; LOG50 is the keeper's state; LOCAL51 is the independently parsed view.
%define LOCAL51  (LOG50+2048)
%define LC51     (LOCAL51+512)
%define LD51     (LOCAL51+516)
%define OLD51    (LOG50+2592)
%define CUT51    (LOG50+3128)

; Read both roles through the same strict decoder but require distinct
; markers, record headers and device serials. Align for the C ABI.
scan51:
    mov byte [SECOND46],0
    call read50
    mov esi,LOG50
    mov edi,LOCAL51
    mov ecx,65
    rep movsq
    mov byte [SECOND46],1
    call read50
    mov byte [SECOND46],0
    mov edi,LOCAL51
    mov esi,LOG50
    push rbp
    mov rbp,rsp
    and rsp,-16
    call compare51
    mov rsp,rbp
    pop rbp
    dec eax
    cmp eax,2
    ja bad50
    inc eax
    ret

compare51:
%ifdef BATCH62
    incbin 'build/keeper62.bin'
%else
    incbin 'build/keeper.bin'
%endif

; Compare all 520 bytes per side, including a pending row. A replacement
; with the same lengths is not a reason to proceed.
unchanged51:
    mov esi,LOG50
    mov edi,PRIOR50
    mov ecx,65
    rep movsq
    mov esi,LOCAL51
    mov edi,OLD51
    mov ecx,65
    rep movsq
    call scan51
    mov esi,LOG50
    mov edi,PRIOR50
    mov ecx,65
    repe cmpsq
    jne bad50
    mov esi,LOCAL51
    mov edi,OLD51
    mov ecx,65
    repe cmpsq
    jne bad50
    ret

; The first complete keeper record is the acceptance. The recipient
; must reconstruct its view before releasing any response.
accept51:
    mov byte [CUT51],0
    mov byte [SECOND46],1
    mov esi,ITEM50
    mov eax,[COUNT50]
    call write51
    mov edi,[COUNT50]
    shl edi,4
    add edi,LOG50
    mov esi,ITEM50
    movsq
    movsq
    inc dword [COUNT50]
    mov byte [DIRTY50],0
    call unchanged51
    cmp eax,2
    jne bad50
    call restore51
    cmp eax,1
    jne bad50
    ret

; Copy exactly the first missing record. Never construct a repair from
; serial input or from the recipient's pending bytes.
restore51:
    mov byte [SECOND46],0
    mov eax,[LC51]
    cmp eax,[COUNT50]
    jae bad50
    mov esi,eax
    shl esi,4
    add esi,LOG50
    call write51
    mov esi,[LC51]
    shl esi,4
    lea edi,[LOCAL51+rsi]
    add esi,LOG50
    movsq
    movsq
    inc dword [LC51]
    mov byte [LD51],0
    jmp unchanged51

; EAX=slot, RSI=canonical request. No loop over untrusted addresses.
write51:
    cmp eax,32
    jae bad50
    lea r13d,[rax*2+65]
    call pack50
    mov r14d,NEW49
    call sector51
    inc r13d
    mov r14d,INV49
sector51:
    call put_sector.link
    jc bad50
%ifdef TEST_KEEPER_CUT
    inc byte [CUT51]
    cmp byte [CUT51],TEST_KEEPER_CUT
    je bad50
%endif
    ret

; Modes 3 and 4 reject ordinary commands. poll50 consumes idle serial
; bytes without interpreting them. No automatic resumption after repair.
repair51:
    mov esp,STACK_TOP
    mov byte [MODE50],3
    mov byte [READY50],0
    call clear43
    call blank46
    mov edi,AT(6)
    mov esi,title51
    mov ah,0x0e
    call text43
    mov edi,AT(9)
    mov esi,local51
    mov ah,7
    call text43
    mov eax,[LC51]
    call number43
    mov edi,AT(11)
    mov esi,keep51
    mov ah,7
    call text43
    mov eax,[COUNT50]
    call number43
    mov edi,AT(13)
    mov esi,missing51
    mov ah,7
    call text43
    mov eax,[COUNT50]
    sub eax,[LC51]
    call number43
    mov edi,AT(18)
    mov esi,noack51
    mov ah,7
    call text43
    mov edi,AT(21)
    mov esi,recover51
    mov ah,0x0b
    call text43
    mov byte [READY50],1
    jmp listen43

key51:
    cmp byte [MODE50],4
    je .confirm
    cmp al,0x2e                  ; C to preview
    jne repair51
    mov byte [MODE50],4
    mov edi,AT(21)
    mov ax,0x0720
    mov ecx,75
    rep stosw
    mov edi,AT(21)
    mov esi,confirm51
    mov ah,0x0e
    call text43
    jmp listen43
.confirm:
    cmp al,0x15                  ; Y for this exact prefix
    jne repair51
    mov byte [READY50],0
    mov byte [CUT51],0
    call unchanged51
    cmp eax,2
    jne bad50
.more:
    call restore51
    cmp eax,2
    je .more
    cmp eax,1
    jne bad50
    call clear43
    call blank46
    mov edi,AT(6)
    mov esi,done51
    mov ah,0x0a
    call text43
    mov edi,AT(9)
    mov esi,local51
    mov ah,7
    call text43
    mov eax,[LC51]
    call number43
    mov edi,AT(11)
    mov esi,noack51
    mov ah,7
    call text43
    jmp park

title51 db 'REPAIR ONLY   /   The recipient is missing accepted notices.',0
local51 db 'Recipient records: ',0
keep51 db 'Separate acceptance log: ',0
missing51 db 'Missing local copies: ',0
noack51 db 'No new acceptance. No reply. Restart required after repair.',0
recover51 db 'C review repair    F10 stop without writing',0
confirm51 db 'Y copies only the missing records to the recipient. Esc cancels.',0
done51 db 'RESTORED   /   Both histories agree. Stopped for restart.',0
