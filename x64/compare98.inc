; Only the second review slot includes this handler. A report is a
; read-only snapshot. Re-open both journals before publishing or leaving it.
%define SEAL98  0x116d39        ; checked first reservation, area97.h
%define NOW98   0x1002a0
%define SAVED98 0x100800        ; inactive proposal + return frames in review
%define VIEW98  0x100391

; Supplied by the sealed keyboard path, after F10 and F9 handling.
compare98:
    cmp byte [0x10023c],6
    jne screen77.wait
    cmp byte [0x10023d],0
    jne screen77.wait
    cmp al,46                    ; C
    je .inspect
    cmp al,1                     ; Esc only hides a visible report
    jne screen77.wait
    cmp byte [VIEW98],0
    je screen77.wait
.inspect:
%ifdef ORIGIN99
    ; A second C verifies a visible snapshot. Keep that snapshot steady
    ; while reading. It is immutable: a different source, predecessor
    ; or state must refuse, never replace a live result.
    cmp al,46
    jne .hide99
    cmp byte [VIEW98],46
    jne .hide99
    mov byte [0x100392],1
    jmp .rescan99
.hide99:
%endif
    mov [VIEW98],al
    mov ax,0x0720
    mov edi,0xb8000
    mov ecx,2000
    rep stosw
%ifdef ORIGIN99
.rescan99:
%endif
    call 0x13800
    mov esi,SEAL98
    mov edi,SAVED98
    mov ecx,64
    rep movsq
    call .latest
    mov ecx,64
    rep movsq
    ; Same checked cold path, op 0 only. No accept or repair call.
    xor edi,edi
    xor esi,esi
    call 0x12000
    cmp eax,6
    jne .bad
    mov esi,SEAL98
    mov edi,SAVED98
    mov ecx,64
    repe cmpsq
    jne .bad
    call .latest
    mov ecx,64
    repe cmpsq
    jne .bad
    xor eax,eax
    mov edi,SAVED98
    mov ecx,128
    rep stosq
%ifdef ORIGIN99
    cmp byte [0x100392],1
    jne .ordinary99
    ; Success after BOTH byte comparisons. No redraw or authority
    ; transition. Let the idle keyboard path handle a queued Esc/F9/F10.
    mov byte [0x100392],0
    jmp screen77.wait
.ordinary99:
%endif
    call 0x13800
    cmp byte [VIEW98],1
    jne .compare
    mov byte [VIEW98],0
    jmp known83
.bad:
%ifdef ORIGIN99
    mov ax,0x0720
    mov edi,0xb8000
    mov ecx,2000
    rep stosw
%endif
    mov byte [0x10023c],0
    xor eax,eax
    mov edi,0x114000
    mov ecx,1536
    rep stosq
    jmp fail82
.latest:
    ; Open result 6 proves 2..10 records with complete intent/result pairs.
    ; Book starts with label[9], then wire[20][512].
    movzx esi,byte [NOW98+2]
    shl esi,10
    add esi,0x114009-512
    ret
.compare:
    mov esi,title77
    mov edi,0xb8000+160
    call paint77
    mov esi,policy98
    mov edi,0xb8000+800
    call paint77
    mov esi,help98
    mov edi,0xb8000+160*21
    call paint77
    mov esi,SEAL98+16
    mov edi,NOW98
    movzx edx,byte [rsi+2]
    cmp dl,[rdi+2]
    jne .different
    add esi,18
    add edi,18
    mov ecx,5
    repe cmpsb                   ; job sizes, deadlines and lab
    jne .different
    add esi,9
    add edi,9
.items:
    mov ecx,3
    repe cmpsb                   ; job, sequence, signal in arrival order
    jne .different
    add esi,5
    add edi,5
    dec edx
    jnz .items
%ifdef ORIGIN99
%include "x64/sources99.inc"
%endif
    mov esi,legend98
    mov edi,0xb8000+160*17
    call paint77
    mov esi,units98
    mov edi,0xb8000+160*18
    call paint77
    mov edi,0xb8000+160*8
    mov esi,first98
    call paint77
    mov ebx,SEAL98+16
    mov ebp,SEAL98+184           ; manual followed by 10 order bytes
    call .row
    mov r12d,r11d
    call .latest
    lea ebp,[rsi+9]
    mov ebx,NOW98
    mov edi,0xb8000+160*12
    mov esi,second98
    call paint77
    add ebp,3                    ; order starts at +12; manual at +9
    mov dl,[rbp-3]               ; preserve protected order; no rewriting
    dec ebp
    jmp .second
.different:
    mov esi,unmatched98
.publish:
    call 0x13800
    mov edi,0xb8000+480
    call paint77
    jmp screen77.wait
.row:
    mov dl,[rbp]
.second:
    mov r13b,dl
    movzx ecx,byte [rbx+2]
.order:
    inc ebp
    mov al,[rbp]
    cmp al,10
    jb .digit
    add al,7
.digit:
    add al,'0'
    mov ah,0x0b
    stosw
    loop .order
    mov esi,manual98
    call paint77
    movzx eax,r13b
    call .number
    mov esi,veto98
    call paint77
    movzx eax,byte [rbx+24]
    call .number
    mov esi,wanted98
    call paint77
    movzx eax,byte [rbx+25]
    call .number
    mov edi,0xb8000+160*9
    cmp ebx,NOW98
    jne .detail
    add edi,160*4
.detail:
    mov esi,notices98
    call paint77
    movzx eax,byte [rbx+23]
    call .number
    movzx ecx,byte [rbx+23]
    lea esi,[rbx+128]
    xor r10d,r10d
    xor r11d,r11d
    test ecx,ecx
    jz .total
.again:
    movzx eax,byte [rsi]
    movzx edx,byte [rsi+3]      ; verified visibility, NOT completion
    movzx eax,byte [rbx+rax+20]
    sub edx,eax
    jbe .next
    inc r10d
    add r11d,edx
.next:
    add esi,4
    loop .again
.total:
    mov esi,late98
    call paint77
    mov eax,r10d
    call .number
    mov esi,sum98
    call paint77
    mov eax,r11d
    call .number
    cmp ebx,NOW98
    jne .return
    mov esi,tie98
    cmp r11d,r12d
    je .publish
    mov esi,less98
    jb .publish
    mov esi,more98
    jmp .publish
.return:
    ret
.number:
    mov dl,10
    div dl
    mov dl,ah
    add al,'0'
    mov ah,0x0b
    stosw
    lea eax,[rdx+'0']
    mov ah,0x0b
    stosw
    ret
policy98 db 'Policy: original now. Checked local history only. No new approval.',0
help98 db 'C refresh   Esc close   F9 menu   F10 stop    Snapshot, not a live feed.',0
first98 db 'Shift 1   Order ',0
second98 db 'Shift 2   Order ',0
manual98 db '   Manual ',0
veto98 db '   Veto ',0
wanted98 db '   Swap requested ',0
notices98 db '          Notices ',0
late98 db '   Late ',0
sum98 db '   Total late steps ',0
legend98 db 'Order uses input positions (A = 10). Manual and veto: 00 means none.',0
units98 db 'Late steps count reports past deadline at release, not elapsed time.',0
unmatched98 db 'Different inputs. No comparison.',0
tie98 db 'Shift 2: equal total lateness. Check late counts.',0
less98 db 'Shift 2: lower total lateness.',0
more98 db 'Shift 2: higher total lateness.',0
%ifdef ORIGIN99
who99 db 'W learned / G direct: fresh. w/g continued. O original. M manual.',0
line99 db '          Source by grant: ',0
letters99 db '?WGOMwg?'
%endif
