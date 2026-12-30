; Fixed, supervisor-only tail of the journal. Called with IF clear,
; after user-page revocation and never during a sector transfer.
bits 64
default abs
org 0x13800
    jmp short poll93
    times 5-($-$$) int3
    jmp short halt93              ; 13805: a make code already consumed

; Keep the interrupted caller intact if there is no stop. Discard
; typeahead at decision boundaries. An unbounded queue also stops.
poll93:
    pushfq
    push rax
    push rcx
    mov ecx,64
.next:
    in al,0x64
    test al,1
    jz .done
    in al,0x60
    cmp al,0x44
    je halt93
%ifdef RUN95
    ; Leave P latched through both writes and the user return. Continue
    ; scanning for F10, which always overrides the recoverable pause.
%ifdef MENU96
    cmp al,0x43
    je .menu
%endif
    cmp al,25
    jne .skip
%ifdef MENU96
    jmp .role
.menu:
    cmp byte [0x100211],5
    je .capture
    cmp byte [0x100211],3
    jne .skip
.capture:
    mov byte [0x100362],1
.role:
%endif
    cmp byte [0x100211],5
    je .remember
    cmp byte [0x100211],3
    jne .skip
.remember:
    mov byte [0x10035e],1
.skip:
%endif
    loop .next
    jmp halt93
.done:
    pop rcx
    pop rax
    popfq
    ret

halt93:
    cli
    cld
    mov esp,0x20000
    ; Make the receipt independent of future parsing of a half-written
    ; journal. These counters describe this boot and are NOT authority.
    movzx ebx,byte [0x10023d]    ; verified sectors
    movzx ebp,byte [0x100390]    ; observed repair prefix at open
    movzx r8d,byte [0x10035c]    ; issued, not verified
    mov r9d,[0x100100]           ; last return vector
    movzx r10d,byte [0x10023c]   ; initial role state
    mov r11b,[0x100218]          ; was a model active?
    mov r12b,[0x1002a1]          ; disposition before halt (0 if pending)
    xor eax,eax
    mov edi,0x100000
    ; Do not transiently reset the counters during a halt.
    mov ecx,0x234/4
    rep stosd
    mov dword [0x100238],0
    mov byte [0x10023c],0
    mov word [0x10023e],0
    mov edi,0x100240
    mov ecx,(4096-0x240)/8
    rep stosq
    mov edi,0x114000
    mov ecx,1536
    rep stosq
    mov [0x100100],r9d
    mov [0x100104],r11b
    mov [0x100105],r12b
    mov byte [0x100211],2
    mov edi,0xb8000
    mov ax,0x0720
    mov ecx,2000
    rep stosw
    mov esi,count93
    mov edi,0xb8000+800
    call paint93
    mov eax,ebx
    mov cl,10
    div cl
    mov cl,ah
    add al,'0'
    mov ah,0x0b
    stosw
    lea eax,[rcx+'0']
    mov ah,0x0b
    stosw
    mov esi,uncertain93
    test r8d,r8d
    jnz .detail
    mov esi,refused93
    test r10d,r10d
    jz .detail
    mov esi,none93
    test ebx,ebx
    jz .detail
%ifdef REVIEWER83
%ifdef REPAIR84
    add ebx,ebp
    inc ebx
%endif
    mov esi,reserved93
    cmp ebx,1
    je .detail
    mov esi,partial93
    cmp ebx,5
    jb .detail
    mov esi,sealed93
%else
    mov esi,uncertain93
    test bl,3
    jnz .detail
    mov esi,work93
%endif
.detail:
    mov edi,0xb8000+1120
    call paint93
    mov esi,status93
    mov edi,0xb8000+480
    call paint93
.park:
    hlt
    jmp .park
paint93:
    mov ah,0x0b
.more:
    lodsb
    test al,al
    jz .end
    stosw
    jmp .more
.end:
    ret
status93 db 'STOPPED. Cold boot required.',0
count93 db 'Verified sectors this boot: ',0
none93 db 'No new writes. Prior state retained. Reinspect on restart.',0
refused93 db 'Media refused. Do not retry.',0
uncertain93 db 'Unresolved write or intent. Do not retry.',0
reserved93 db 'Reservation only. Review locked. Do not retry.',0
partial93 db 'Partial review. Inspect in recovery. No automatic retry.',0
sealed93 db 'Local record complete. No delivery. Do not repeat.',0
work93 db 'Work saved. Inspect the journal on restart.',0
times 2048-($-$$) db 0
