; Separate drive on the same emulated ATA bus. A receipt is a duplicate
; canonical record, not a command. Never dispatch or heal on cold start.
start46:
%ifdef LEDGER_LAB
    jmp start49
%endif
    call scan45
    call compare46
    jc prompt46
    ret

; Check the primary against the cached canonical prefix, then the receipt.
recheck46:
    push qword [DONE44]
    mov byte [AGAIN45],1
    call scan45
    pop rax
    cmp rax,[DONE44]
    jne difference46
compare46:
    mov rax,[DONE44]
    mov [WORK46],rax
    mov byte [SECOND46],1
    mov byte [AGAIN45],1
    call scan45
    mov byte [AGAIN45],0
    ; Missing receipt data is permitted only at the single unfinished
    ; tail. A receipt payload without even a work record is not repairable.
    mov eax,[WORK46]
    sub eax,[DONE44]
    cmp eax,1
    ja stale46
    je .partial
    cmp byte [DIRTY45],0
    jne difference46
    xor edx,edx
    jmp .restore
.partial:
    cmp byte [WORK46+4],0
    jne difference46
    mov edx,1
.restore:
    mov byte [SECOND46],0
    mov rax,[WORK46]
    mov [DONE44],rax
    mov byte [REASON46],0
    test edx,edx
    jz .equal
    ; The last parsed row during a short scan is NOT the pending work.
    ; Do not return to normal input. Only the recovery keyboard can run.
    stc
    ret
.equal:
    clc
    ret

; Called with a canonical NEW45/INV45 and NEXT receipt position in DONE44.
store46:
    mov byte [SECOND46],1
    mov byte [REASON46],3
    mov r13d,[DONE44]
    lea r13d,[r13*2+1]
    mov r14d,NEW45
    call put_sector
    jc desk_halt
%ifdef TEST_TWIN_PAY
    jmp desk_halt
%endif
    inc r13d
    mov r14d,INV45
    call put_sector
    jc desk_halt
%ifdef TEST_TWIN_SEAL
    jmp desk_halt
%endif
    mov byte [SECOND46],0
    ret

prompt46:
%ifdef LEDGER_LAB
    cmp byte [GATE46],3
    jae prompt49
%endif
    mov esp,STACK_TOP
    mov byte [GATE46],1
    call clear43
    call blank46
    mov edi,AT(6)
    mov esi,short46
    mov ah,0x0e
    call text43
    mov edi,AT(9)
    mov esi,count46
    call text43
    mov eax,[DONE44]
    call number43
    mov edi,AT(11)
    call last45
    add esi,FIELD45
    mov ecx,WIDTH45
    mov ah,0x0f
.echo:
    lodsb
    stosw
    loop .echo
    mov edi,AT(15)
    mov esi,action46
    mov ah,0x0b
    call text43
    jmp listen43

recovery_key46:
%ifdef LEDGER_LAB
    cmp byte [GATE46],3
    jae repair49
%endif
    cmp byte [GATE46],2
    je .confirm
    cmp al,0x2e                 ; C
    jne prompt46
    mov byte [GATE46],2
    mov edi,AT(15)
    mov esi,question46
    mov ah,0x0e
    call text43
    jmp listen43
.confirm:
    cmp al,0x15                 ; Y
    jne prompt46
    call recheck46
    jnc difference46
%ifdef LEDGER_LAB
    call same49
%endif
    ; Reconstruct only the last primary record, using the cached validated
    ; prefix. The work drive cannot be a repair target.
    call last45
    mov edx,[rsi+12]
    add esi,FIELD45
    dec dword [DONE44]
    call pair45
    call store46
    mov byte [SECOND46],1
    mov byte [REASON46],6
    jmp desk_halt

difference46:
    mov byte [REASON46],4
    cmp byte [SECOND46],1
    jne desk_halt
    mov eax,[DONE44]
    cmp eax,[WORK46]
    jb desk_halt
    mov byte [REASON46],7
    jmp desk_halt
stale46:
    mov byte [REASON46],5
    jmp desk_halt
blank46:
    mov edi,SCREEN+160*18
    mov ecx,4*80
    mov ax,0x0720
    rep stosw
    ret

stop46:
%ifdef FLOW_LAB
    call wipe48
%endif
%ifdef CLOCK_LAB
    cmp byte [0x100df1],0
    jne report47
%endif
    call clear43
    call blank46
    mov edi,AT(6)
    mov ah,0x0c
    mov esi,stoptext46
    call text43
    mov edi,AT(9)
    mov esi,worktext46
    cmp byte [SECOND46],1
    jne .drive
    mov esi,receipttxt46
.drive:
    mov ah,0x0e
    call text43
    movzx eax,byte [REASON46]
%ifdef LEDGER_LAB
    cmp eax,9
    je stopped49
%endif
    cmp eax,8
    jbe .known
    xor eax,eax
.known:
    mov esi,[reasons46+rax*4]
    mov ah,0x0f
    call text43
    cmp byte [REASON46],2
    jne .finish
    mov edi,AT(11)
    mov esi,slot46
    call text43
    mov eax,[SCAN45]
    inc eax
    call number43
.finish:
    jmp park

reasons46 dd general46,media46,invalid46,io46,conflict46,stale_text46,repaired46,ahead46,timeout46
short46 db 'RECOVERY ONLY   /   Receipt is one record behind. Work disabled.',0
count46 db 'Missing receipt for work record ',0
action46 db 'C reviews receipt completion. F10 stops without a write.',0
question46 db 'Y confirms copying this record to receipts only. Other keys cancel.',0
stoptext46 db 'STOPPED   /   No more commands. Restart to check both disks.',0
worktext46 db 'Work disk / ',0
receipttxt46 db 'Receipt disk / ',0
timeout46 db 'Compiler timer expired before disk recovery.',0
general46 db 'Operator or startup stop.',0
media46 db 'Missing or unqualified device.',0
invalid46 db 'Invalid record or read error.',0
slot46 db 'Check record ',0
io46 db 'Write not acknowledged. Check both copies.',0
conflict46 db 'Histories disagree. Do not resume.',0
stale_text46 db 'Missing history. Check the original copies.',0
repaired46 db 'Receipt completed. Work was not run.',0
ahead46 db 'Record beyond work history. Check for an old work disk.',0
%ifdef CLOCK_LAB
%include "x64/clock.inc"
%endif
%ifdef KEEPER_LAB
%ifdef BATCH62
lab_serial db 'AXIOM62-PEER-0000001'
lab_marker db 'AXIOM62 PEER DISPOSABLE QEMU ONLY'
%else
lab_serial db 'AXIOM51-PEER-0000001'
lab_marker db 'AXIOM51 PEER DISPOSABLE QEMU ONLY'
%endif
times 512-($-lab_marker) db 0
%ifdef BATCH62
serial46 db 'AXIOM62-KEEP-0000001'
marker46 db 'AXIOM62 KEEP DISPOSABLE QEMU ONLY'
%else
serial46 db 'AXIOM51-KEEP-0000001'
marker46 db 'AXIOM51 KEEP DISPOSABLE QEMU ONLY'
%endif
times 512-($-marker46) db 0
%elifdef HANDOFF_LAB
%ifdef BATCH62
lab_serial db 'AXIOM62-WORK-0000001'
lab_marker db 'AXIOM62 WORK DISPOSABLE QEMU ONLY'
%else
lab_serial db 'AXIOM60-WORK-0000001'
lab_marker db 'AXIOM60 WORK DISPOSABLE QEMU ONLY'
%endif
times 512-($-lab_marker) db 0
%ifdef BATCH62
serial46 db 'AXIOM62-TEST-0000001'
marker46 db 'AXIOM62 TEST DISPOSABLE QEMU ONLY'
%else
serial46 db 'AXIOM60-TEST-0000001'
marker46 db 'AXIOM60 TEST DISPOSABLE QEMU ONLY'
%endif
times 512-($-marker46) db 0
%elifdef PROGRESS59_LAB
lab_serial db 'AXIOM59-WORK-0000001'
lab_marker db 'AXIOM59 WORK DISPOSABLE QEMU ONLY'
times 512-($-lab_marker) db 0
serial46 db 'AXIOM59-TEST-0000001'
marker46 db 'AXIOM59 TEST DISPOSABLE QEMU ONLY'
times 512-($-marker46) db 0
%elifdef REUSE_LAB
lab_serial db 'AXIOM58-SWAP-0000001'
lab_marker db 'AXIOM58 SWAP DISPOSABLE QEMU ONLY'
times 512-($-lab_marker) db 0
serial46 equ lab_serial
marker46 equ lab_marker
%elifdef SHARED_LAB
lab_serial db 'AXIOM57-POOL-0000001'
lab_marker db 'AXIOM57 POOL DISPOSABLE QEMU ONLY'
times 512-($-lab_marker) db 0
; Satisfy fixed labels. Selecting the secondary fails in ata_issue.
serial46 equ lab_serial
marker46 equ lab_marker
%elifdef PAIR_LAB
lab_serial db 'AXIOM56-LEFT-0000001'
lab_marker db 'AXIOM56 LEFT DISPOSABLE QEMU ONLY'
times 512-($-lab_marker) db 0
serial46 db 'AXIOM56-RGHT-0000001'
marker46 db 'AXIOM56 RGHT DISPOSABLE QEMU ONLY'
times 512-($-marker46) db 0
%elifdef DUE_LAB
lab_serial db 'AXIOM54-SEND-0000001'
lab_marker db 'AXIOM54 SEND DISPOSABLE QEMU ONLY'
times 512-($-lab_marker) db 0
serial46 db 'AXIOM54-COPY-0000001'
marker46 db 'AXIOM54 COPY DISPOSABLE QEMU ONLY'
times 512-($-marker46) db 0
%elifdef ROUTE_LAB
lab_serial db 'AXIOM53-SEND-0000001'
lab_marker db 'AXIOM53 SEND DISPOSABLE QEMU ONLY'
times 512-($-lab_marker) db 0
serial46 db 'AXIOM53-COPY-0000001'
marker46 db 'AXIOM53 COPY DISPOSABLE QEMU ONLY'
times 512-($-marker46) db 0
%elifdef LINK_LAB
%ifdef PEER_LAB
lab_serial db 'AXIOM50-PEER-0000001'
lab_marker db 'AXIOM50 PEER DISPOSABLE QEMU ONLY'
%else
lab_serial db 'AXIOM50-SEND-0000001'
lab_marker db 'AXIOM50 SEND DISPOSABLE QEMU ONLY'
%endif
times 512-($-lab_marker) db 0
serial46 db 'AXIOM50-COPY-0000001'
marker46 db 'AXIOM50 COPY DISPOSABLE QEMU ONLY'
times 512-($-marker46) db 0
%elifdef LEDGER_LAB
lab_serial db 'AXIOM49-WORK-0000001'
serial46 db 'AXIOM49-COPY-0000001'
lab_marker db 'AXIOM49 WORK DISPOSABLE QEMU ONLY'
times 512-($-lab_marker) db 0
marker46 db 'AXIOM49 COPY DISPOSABLE QEMU ONLY'
times 512-($-marker46) db 0
%else
lab_serial db 'AXIOM46-WORK-0000001'
serial46 db 'AXIOM46-COPY-0000001'
lab_marker db 'AXIOM46 WORK DISPOSABLE QEMU ONLY'
times 512-($-lab_marker) db 0
marker46 db 'AXIOM46 COPY DISPOSABLE QEMU ONLY'
times 512-($-marker46) db 0
%endif
