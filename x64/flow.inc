; Volatile simulation only. Two fresh tasks see only ordered triples.
%define FLOW48 0x118000
%define N48 (FLOW48+1)
%define LEN48 (FLOW48+2)
%define READY48 (FLOW48+3)
%define NOTICES48 (FLOW48+4)
%define RAW48 (FLOW48+32)
%define EVENTS48 (FLOW48+64)
%define PRIMARY48 (FLOW48+160)
%define FINAL48 (FLOW48+192)
%define STATE48 (FLOW48+224)
%define FRAMES48 (FLOW48+256)

wipe48:
    mov edi,FLOW48
    mov ecx,512
    xor eax,eax
    rep stosq
    ret
cancel48:
%ifdef DUE_LAB
    mov byte [0x11a800],0
%endif
    call wipe48
    ; Restore the idle keyboard instructions.
    call blank46
    label43_at 18,gate43,7
    label43_at 21,guide43,0x0b
    jmp cancel45

begin48:
    cmp byte [MODE],0
    jne listen43
    cmp qword [DONE44],0
    je listen43
    cmp byte [DIRTY45],0
    jne listen43
    cmp byte [GATE46],0
    jne desk_halt
    call recheck46
    jc stale46
    cmp byte [DIRTY45],0
    jne stale46
    call wipe48
    call clear43
    call blank46
    mov eax,[DONE44]
    test eax,1
    jnz desk_halt
    dec eax
    cmp eax,15
    ja desk_halt
    inc eax
    add eax,eax                  ; two records -> four outcomes
    mov [N48],al
    mov byte [FLOW48],1
%ifdef LEDGER_LAB
    jmp open49
%endif
    mov edi,AT(6)
    mov esi,prompt48
    mov ah,0x0b
    call text43
    movzx eax,byte [N48]
    call number43
    mov edi,AT(9)
    mov esi,typed48
    mov ah,7
    call text43
    mov edi,AT(18)
    mov esi,legend48
    call text43
    mov edi,AT(21)
    mov esi,help48
    mov ah,0x0b
    call text43
    jmp echo48

key48:
    cmp al,1
    je cancel48
%ifdef LEDGER_LAB
    cmp byte [FLOW48],5
    je resume49
    cmp byte [FLOW48],1
    jne listen43
    cmp al,0x1f                 ; S saves only
    je save49
    cmp al,0x2f
    je invalid48
%endif
    cmp byte [FLOW48],1
    jne listen43
    cmp al,0x2f                  ; V verifies; never G or Enter
    je verify48
    movzx edi,byte [LEN48]
    cmp al,0x0e
    je .back
    cmp dil,[N48]
    jae invalid48
    cmp al,0x0b                  ; zero
    jne .digit
    mov al,1
.digit:
    dec al
    cmp al,3
    ja invalid48
    mov [RAW48+rdi],al
    inc byte [LEN48]
    jmp echo48
.back:
    test edi,edi
    jz listen43
%ifdef LEDGER_LAB
    cmp dil,[MIN49]
    jbe listen43
%endif
    dec byte [LEN48]
    mov byte [RAW48+rdi-1],0
echo48:
    mov edi,AT(9)+24
    movzx ecx,byte [LEN48]
    mov esi,RAW48
    jecxz .cursor
.next:
    lodsb
    add al,'0'
    mov ah,0x0f
    stosw
    test esi,3
    jnz .same
    add edi,2
.same:
    loop .next
.cursor:
%ifdef LEDGER_LAB
    cmp byte [FLOW48],1
    je .typing
    ret
.typing:
%endif
    mov ax,0x0b5f
    stosw
    mov ax,0x0720
    stosw
    stosw
    jmp listen43

invalid48:
    call wipe48
    call clear43
    call blank46
    mov byte [FLOW48],4
    mov edi,AT(6)
    mov esi,error48
    mov ah,0x0c
    call text43
    jmp listen43

verify48:
    mov al,[LEN48]
    cmp al,[N48]
    jne invalid48
    call recheck46
    jc stale46
    cmp byte [DIRTY45],0
    jne stale46
    ; Remove the typing cursor once the length is frozen.
    movzx eax,byte [N48]
    mov edx,eax
    shr edx,2
    add eax,edx
    mov word [AT(9)+24+rax*2],0x0720
    mov byte [FLOW48],2
%ifdef LEDGER_LAB
    call same49
    call checkraw49
%endif
    call blank46
    mov edi,AT(6)
    mov ax,0x0720
    mov ecx,76
    rep stosw
    mov edi,AT(6)
    mov esi,wait48
    mov ah,0x0e
    call text43
%ifdef LEDGER_LAB
    call arrange49
%ifdef DUE_LAB
    call admit54
%endif
    mov dword [INPUT],5
    jmp obs_finish.next
arrange49:
%endif
    ; r8d is the round. Read order from each confirmed result; never
    ; infer job identity from its place in the incoming schedule.
    xor r8d,r8d
    mov edi,EVENTS48
.round:
    imul eax,r8d,160
    movzx eax,byte [CACHE45+80+12+rax]
    cmp eax,24
    jae fail48
    lea esi,[TABLE+rax*4]
    mov ecx,4
.job:
    lodsb
    cmp al,3
    ja fail48
    stosb
    movzx edx,al
    lea eax,[r8+1]
    stosb
    lea edx,[rdx+r8*4]
    mov al,[RAW48+rdx]
    cmp al,3
    ja fail48
    stosb
    loop .job
    inc r8d
    lea eax,[r8*4]
    cmp al,[N48]
    jb .round
    jne fail48
%ifdef LEDGER_LAB
    ret
%endif
    mov dword [INPUT],5
    jmp obs_finish.next          ; phase 6, proposer

; Fresh task: launch_user already wiped code and stack. Copy exactly
; one worker and its position-independent entry stub. No shared grant.
choose48:
%ifdef TEST_LANE56
    cmp byte [0x117a70],TEST_LANE56
    jne .normal56
%ifndef TEST_SHARED56
    cmp dword [INPUT],TEST_PHASE56
    jne .normal56
%endif
    mov esi,fault56
    mov ecx,faultend56-fault56
    ret
.normal56:
%endif
    mov esi,propose48
    mov ecx,propose_end48-propose48
    cmp dword [INPUT],6
    je .done
    cmp dword [INPUT],7
    jne fail_task
    mov esi,witness48
    mov ecx,witness_end48-witness48
.done:
    ret

stage48:
    movzx ecx,byte [N48]
    test ecx,ecx
    jz fail_task
    cmp ecx,32
    ja fail_task
    mov [LREAD],ecx
    lea ecx,[rcx*2+rcx]
    mov esi,EVENTS48
    mov edi,LREAD+4
    mov edx,ecx
    rep movsb
    mov esi,EVENTS48
    mov edi,LREAD+4
    mov ecx,edx
    repe cmpsb
    jne fail_task
    ret

%macro observe48 2
    mov edi,LREAD+4
    mov esi,[LREAD]
    mov edx,USTACK
    call %%entry
%ifdef TEST_FLOW_WRONG
%if TEST_FLOW_WRONG = %1
    mov byte [USTACK],'0'
%endif
%endif
%ifdef TEST_FLOW_LENGTH
%if TEST_FLOW_LENGTH = %1
    dec eax
%endif
%endif
%ifdef TEST_FLOW_SPIN
%if TEST_FLOW_SPIN = %1
    jmp $
%endif
%endif
%ifdef TEST_USER55
%if %1=6
    int 41
%endif
%endif
%ifdef TEST_FLOW_FAULT
%if TEST_FLOW_FAULT = %1
    ud2
%endif
%endif
%ifdef TEST_FLOW_PRIVATE
%if TEST_FLOW_PRIVATE = %1
    mov bl,[PRIMARY48]
%endif
%endif
%ifdef TEST_FLOW_WRITE
%if TEST_FLOW_WRITE = %1
    mov byte [LREAD+4],0
%endif
%endif
%ifdef TEST_FLOW_BOTH
%ifndef TEST_FLOW_AT
%define TEST_FLOW_AT 0
%endif
    mov byte [USTACK+TEST_FLOW_AT],TEST_FLOW_BOTH
%endif
    int 32
    ud2
%%entry:
    incbin %2
%endmacro
propose48:
    observe48 6,'build/observed.bin'
propose_end48:
witness48:
    observe48 7,'build/witness.bin'
witness_end48:

; Independent release condition for this fixed, contiguous simulation.
; Re-read original keyboard digits by job, not the worker input buffer.
; State per job is failures since a verified check, saturated at three.
; Columns: finished only, failure A, failure B, verified.
guard48:
    mov dword [STATE48],0
    xor r8d,r8d
.loop:
    lea eax,[r8+r8*2]
    movzx edx,byte [EVENTS48+rax]
    cmp edx,3
    ja fail48
    mov ecx,r8d
    shr ecx,2
    lea esi,[rcx*4+rdx]
    inc ecx
    cmp cl,[EVENTS48+rax+1]
    jne fail48
    movzx ecx,byte [RAW48+rsi]
    cmp ecx,3
    ja fail48
    cmp cl,[EVENTS48+rax+2]
    jne fail48
    movzx eax,byte [STATE48+rdx]
    lea eax,[rax*4+rcx]
    mov cl,[action48+rax]
    cmp cl,[PRIMARY48+r8]
    jne fail48
    mov cl,[next48+rax]
    mov [STATE48+rdx],cl
    inc r8d
    cmp r8b,[N48]
    jb .loop
    mov dword [STATE48],0
    ret
action48 db '2330','2005','2445','2005'
next48   db 0,1,1,0, 1,2,2,0, 2,3,3,0, 3,3,3,0

finish48:
    mov eax,[INPUT]
    sub eax,6
    cmp eax,1
    ja fail_task
    shl eax,7
    lea edi,[FRAMES48+rax]
    mov esi,EVENT
    mov ecx,16
    rep movsq
    cmp byte [FLOW48],2
    jne fail48
    cmp byte [PROOF],1
    jne fail48
    cmp qword [EVENT],32
    jne fail48
    movzx ecx,byte [N48]
    cmp rcx,[EVENT+56]
    jne fail48
    mov esi,COPY
    mov edi,PRIMARY48
    cmp dword [INPUT],7
    je .check
    rep movsb
    call obs_clear
    jmp obs_finish.next          ; phase 7, independent reviewer
.check:
    repe cmpsb
    jne fail48
    call guard48
    movzx ecx,byte [N48]
    mov esi,COPY
    xor edx,edx
.legal:
    lodsb
    sub al,'0'
    cmp al,5
    ja fail48
    cmp al,1                    ; this history has no re-deliveries
    je fail48
    cmp al,3
    jb .quiet
    inc edx
.quiet:
    loop .legal
    mov [NOTICES48],edx
    movzx ecx,byte [N48]
    mov esi,COPY
    mov edi,FINAL48
    rep movsb
    call obs_clear
%ifdef PAIR_LAB
    jmp accept56
%endif
%ifdef LEDGER_LAB
    call commit49
paint49:
%endif
    mov byte [FLOW48],3
    mov edi,AT(11)
    mov esi,order48
    mov ah,7
    call text43
    mov edi,AT(13)
    mov esi,answers48
    call text43
    mov edi,AT(11)+24
    xor ecx,ecx
.paint:
    lea edx,[rcx+rcx*2]
    mov al,[EVENTS48+rdx]
    add al,'1'
    mov ah,0x0f
    mov [rdi],ax
    movzx eax,byte [FINAL48+rcx]
    mov al,[letters48-'0'+rax]
    mov ah,0x0a
    mov [rdi+320],ax
    add edi,2
    inc ecx
    test ecx,3
    jnz .again
    add edi,2
.again:
    cmp cl,[N48]
    jb .paint
    mov edi,AT(15)
    mov esi,total48
    mov ah,7
    call text43
    mov eax,[NOTICES48]
    call number43
    mov edi,AT(18)
    mov esi,keytext48
    mov ah,7
    call text43
    mov edi,AT(21)
    mov esi,return48
    mov ah,0x0b
    call text43
    mov edi,AT(6)
    mov esi,accepted48
    mov ah,0x0a
    call text43
    mov byte [READY48],1
    jmp listen43

fail48:
%ifdef PAIR_LAB
    jmp reject56
%endif
    call obs_clear
    mov dword [STATE48],0
    mov edi,PRIMARY48
    xor eax,eax
    mov ecx,8
    rep stosq
    mov dword [NOTICES48],0
    mov byte [READY48],0
    call clear43
    call blank46
    mov edi,AT(6)
    mov esi,failed48
    mov ah,0x0c
    call text43
    jmp park

prompt48 db 'OUTCOMES   /   Type four digits per round in job order 1234. Total: ',0
typed48 db 'Observed:',0
legend48 db '0 finished only    1 or 2 failure    3 verified recovery check',0
help48 db 'Backspace edits. V checks. Esc cancels. Nothing will be sent.',0
error48 db 'Invalid outcomes. No result. Esc returns to the queue.',0
wait48 db 'Checking both workers...',0
failed48 db 'STOPPED   /   Outcome review failed. No proposals released.',0
%ifdef LEDGER_LAB
accepted48 db 'RECORDED   /   Checked history. Viewing never adds a proposal.',0
%else
accepted48 db 'AGREED   /   Workers and local rule agree. Simulation only.',0
%endif
order48 db 'Job order:',0
answers48 db 'Decisions:',0
total48 db 'Proposed notices: ',0
keytext48 db 'O open    E escalate    R recover    H hold    - quiet',0
%ifdef LEDGER_LAB
return48 db 'Local history only. Nothing sent. Esc returns to the queue.',0
%else
return48 db 'No messages sent. No outcomes saved. Esc returns to the queue.',0
%endif
letters48 db '-?HOER'
