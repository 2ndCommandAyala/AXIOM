; One supervisor, one disposable proposer, two separate timed user tasks.
; Only the first 1024 stack bytes of the proposer cross the boundary.
%define LATE77  0x100210
%define MODE77  0x100211
%define NEXT77  0x100212
%define TRACE77 0x100214
%define ACTIVE77 0x100218
%define COUNT77 0x10021c
%define BAD77   0x100220
%define ENTER77 0x100224
%define MODEL77 0x100228
%define CHOICE77 0x10022c
%ifdef PAUSE94
%define PAUSED94 0x10035d
%ifdef RUN95
%define LATCH95  0x10035e
%define OFFER95  0x10035f
%define LEFT95   0x100360
%define DEBITS95 0x100361
%endif
%endif
%define TABLE77 0x100400
%define PENDING77 0x100800
%ifdef ADVICE89
%define CHECKED89 0x100219      ; last proposer program compared on return
%define ORIGIN89  0x10021a      ; this boot only, meaningful while active
%endif

%ifdef BRAKE93
%define F10_TARGET 0x13805
%else
%define F10_TARGET stop77
%endif
start77:
    cld
    xor eax,eax
    mov edi,LATE77
    mov ecx,(0x101000-LATE77)/8
    rep stosq
    call revoke_user
%ifdef JOURNAL82
    jmp open82
%endif
    mov esi,idle77
    jmp notice77

; Source pages copied by launch_user, not execution addresses.
select77:
    movzx eax,byte [CURRENT]
%ifdef PREVIEW90
    cmp eax,3
    jae select90
%endif
    cmp al,2
    je .model
%ifdef WORK78
    mov esi,work78
    mov ecx,endwork78-work78
    ret
%else
    movzx edx,byte [NEXT77]
    add al,'A'
    mov [ENTER77+rdx],al
    cmp al,'A'
    jne .b
    mov esi,a77
    mov ecx,b77-a77
    ret
.b: mov esi,b77
    mov ecx,model77-b77
    ret
%endif
.model:
    inc dword [MODEL77]
%ifdef ADVICE89
    mov byte [CHECKED89],0
pick89:
    mov eax,[INPUT]
    and eax,0xf8
    cmp eax,8
    je .rule
    cmp eax,16
    jne fail_task
    mov esi,learned89
    mov ecx,rule89-learned89
    ret
.rule:
    mov esi,rule89
    mov ecx,end89-rule89
    ret
learned89: incbin 'build/learned89.bin'
rule89:    incbin 'build/rule89.bin'
end89:
%ifdef PREVIEW90
%include "x64/predict90.inc"
%endif
%else
    mov esi,model77
    mov ecx,end77-model77
    ret
a77:
    mov eax,'A'
    int 32
    ud2
b77:
    mov eax,'B'
    int 32
    ud2
model77:
    ; Fixed inference topology with three learned signed thresholds.
    ; This user page has no reference to the supervisor policy or checker.
    cmp edi,4
    jne .run
.spin:
    jmp .spin
.run:
    xor ecx,ecx
.loop:
    mov eax,ecx
    shr eax,8
    inc eax                     ; a
    mov ebx,ecx
    shr ebx,6
    and ebx,3
    inc ebx                     ; b
    mov edx,ecx
    shr edx,3
    and edx,7
    inc edx
    sub edx,eax
    sub edx,ebx                 ; slack A if last
    mov esi,ecx
    and esi,7
    inc esi
    sub esi,ebx                 ; slack B if first
    xor r8d,r8d
%ifdef REPLACE79
    cmp edi,5
    jb .first
    cmp edi,7                   ; all original as untrusted data
    je .emit
    cmp dl,[rel .second]
    jle .emit
    sub esi,eax
    cmp sil,[rel .second+1]
    setle r8b
    jmp .emit
.first:
%endif
    cmp dl,[rel .limits]
    jle .emit
    mov r9d,esi
    sub r9d,eax
    cmp r9b,[rel .limits+1]
    jg .emit
    cmp sil,[rel .limits+2]
    setg r8b
.emit:
    mov [USTACK+rcx],r8b
    inc ecx
    cmp ecx,1024
    jb .loop
%ifdef REPLACE79
    cmp edi,6
    jne .ordinary
    mov byte [USTACK+892],0     ; give up one earlier gain
.ordinary:
%endif
    cmp edi,1
    jne .next
    mov byte [USTACK+1022],1    ; fewer misses, more harm
.next:
    cmp edi,2
    jne .length
    mov byte [USTACK+1023],255
.length:
    mov eax,1024
    cmp edi,3
    jne .return
    dec eax
.return:
    int 32
    ud2
.limits: incbin 'build/tree77.dat'
%ifdef REPLACE79
.second: incbin 'build/tree79.dat'
%endif
end77:
    times -(((end77-model77)>4096)&1) db 0
%endif

capture77:
    cmp byte [CURRENT],2
    jne .done
%ifdef ADVICE89
    ; Before revocation, compare the entire returned RX program to the
    ; selected immutable source. Never trust an origin field in user data.
    cld
    call pick89
    mov edi,UTEXT
    repe cmpsb
    jne fail_task
    mov [CHECKED89],al
%endif
    mov edi,PENDING77
    mov esi,USTACK
    mov ecx,128
    rep movsq
.done:
    ret

; Called only after the task pages and their user permissions are gone.
finish77:
%ifdef BRAKE93
    call 0x13800
%endif
%ifdef PREVIEW90
    cmp byte [CURRENT],3
    jae finish90
%endif
    cmp byte [CURRENT],2
    je .proposal
%ifdef WORK78
    jmp returned78
%else
    cmp byte [LATE77],0
    jne stop77
    cmp qword [EVENT],32
    jne stop77
    cmp qword [EVENT+40],UTOP
    jne stop77
    movzx edx,byte [NEXT77]
    movzx eax,byte [ENTER77+rdx]
    cmp [EVENT+56],rax
    jne stop77
    mov [TRACE77+rdx],al
    ; Preserve both hardware return frames in chronological order.
    mov edi,HISTORY
    shl edx,7
    add edi,edx
    mov esi,EVENT
    mov ecx,16
    rep movsq
    inc dword [COUNT77]
    test edx,edx
    jnz .both
    mov byte [NEXT77],1
    xor byte [CURRENT],1
    jmp launch77
.both:
    mov esi,ran77
    jmp notice77
%endif
.proposal:
    cmp byte [LATE77],0
    jne .late
    cmp qword [EVENT],32
    jne .late
    cmp qword [EVENT+40],UTOP
    jne .invalid
    cmp qword [EVENT+56],1024
    jne .invalid
    mov edi,PENDING77
    mov esi,1024
    call checker77
    mov [BAD77],eax
%ifdef REPLACE79
    cmp eax,1027
    je .tie
%endif
    test eax,eax
    jnz .bad
    ; Reject a queued confirmation rather than reusing operator input.
    in al,0x64
    test al,1
    jz .review
    in al,0x60
%ifdef WORK78
    cmp al,0x44
    je F10_TARGET
%endif
    test al,0x80
%ifdef JOURNAL82
    jnz .review
    mov esi,cancel77
    jmp notice77
%else
    jz .bad
%endif
.review:
    mov byte [MODE77],1
    mov esi,ask77
    jmp screen77
%ifdef REPLACE79
.tie:
    mov esi,tie79
    jmp notice77
%endif
.late:
    mov esi,timed77
    jmp notice77
.invalid:
    mov esi,short77
    jmp notice77
.bad:
    mov esi,unsafe77
    jmp notice77
%ifdef REPLACE79
checker77:
    mov edx,TABLE77
    inc dword [0x100238]        ; count both checks independently
    incbin 'build/gate79.bin'
%else
checker77: incbin 'build/gate77.bin'
%endif

launch77:
%ifdef BRAKE93
    call 0x13800
%endif
%ifdef REVIEWER83
    jmp stop77
%else
    mov esp,STACK_TOP
    page UTEXT,3
    page USTACK,3
    call flush
    jmp launch_user
%endif

notice77:
    mov byte [MODE77],0
    mov edi,PENDING77
    xor eax,eax
    mov ecx,128
    rep stosq
screen77:
    mov ebx,esi
    mov edi,0xb8000
    mov ax,0x0720
    mov ecx,2000
    rep stosw
    mov esi,title77
    mov edi,0xb8000+160
    call paint77
%ifdef READY78
    ; Do not report completion, refusal or readiness until every result
    ; digit is visible. show78 uses EBX and never touches EBP.
    mov ebp,ebx
%else
    mov esi,ebx
    mov edi,0xb8000+480
    call paint77
%endif
    mov esi,baseline77
    cmp byte [ACTIVE77],0
    je .policy
    mov esi,learned77
%ifdef ADVICE89
    cmp byte [ORIGIN89],8
    jne .policy
    mov esi,direct89
%endif
.policy:
    mov edi,0xb8000+800
    call paint77
%ifdef REPLACE79
    mov esi,TABLE77
    call count79
    cmp byte [MODE77],1
    jne .no_review
    mov edi,0xb8000+960
    mov esi,pending79
%ifdef ADVICE89
    cmp byte [CHECKED89],8
    jne .named
    mov esi,draft89
.named:
%endif
    call paint77
    mov esi,PENDING77
    call count79
.no_review:
%endif
    mov esi,last77
    mov edi,0xb8000+1120
    call paint77
    mov esi,TRACE77
    call paint77
%ifdef WORK78
%ifdef RETURN86
    call render86
%else
    call show78
%endif
%endif
%ifdef RETURN86
    mov esi,keys86
%ifdef PREVIEW90
    cmp byte [0x10023c],3
    jne .usual90
    cmp byte [MODE77],6
    jne .usual90
    call display90
    jmp .legends90
.usual90:
%endif
%else
    mov esi,key77
%endif
%ifdef PAUSE94
    call legends94
%else
    mov edi,0xb8000+1600
    call paint77
    mov esi,controls77
    mov edi,0xb8000+1920
    call paint77
%endif
%ifdef PREVIEW90
.legends90:
%endif
%ifdef JOURNAL82
    ; Arm a prompt before making its first character observable. Input
    ; left from the request or other fields can cancel but not confirm.
    cmp byte [MODE77],1
    je drain82
    cmp byte [MODE77],7
    jae drain82
%ifdef PREVIEW90
    cmp byte [0x10023c],3
    jne .publish82
    cmp byte [MODE77],6
    jne .publish82
    cmp byte [PH90],3
    je .flush90
    cmp byte [PH90],4
    jne .publish82
.flush90:
    in al,0x64
    test al,1
    jz .publish82
    in al,0x60
    cmp al,0x44
    je F10_TARGET
    test al,0x80
    jnz .flush90
    jmp cancel90
%endif
.publish82:
%ifdef RUN95
    cmp byte [MODE77],5
    jne .status95
    call 0x13800
    cmp byte [LATCH95],0
    jne pause94
.status95:
%endif
%endif
%ifdef REPAIR84
    ; Stop is terminal. Finish the explanation before exposing the status
    ; word, with IRQs masked and no more calls or decisions before HLT.
    cmp byte [MODE77],2
    jne .nonterminal84
    cli
    mov esi,stopped77+1
    mov edi,0xb8000+482
    call paint77
    mov word [0xb8000+480],0x0b53
    hlt
    jmp park
.nonterminal84:
%endif
%ifdef READY78
    mov esi,ebp
    mov edi,0xb8000+480
    call paint77
%endif
    cmp byte [MODE77],2
    je park
%ifdef RUN95
    cmp byte [MODE77],5
    je next95
%endif
    ; Only keyboard events grant a decision. No UART or host verdict.
.wait:
    in al,0x64
    test al,1
    jz .wait
    in al,0x60
    test al,0x80
    jnz .wait
%ifdef RETURN86
    ; Preserve all cross-span addresses used by the journal and scheduler.
    jmp near keyboard86
    times 3 nop
.continue86:
%else
    cmp al,0x44
    je F10_TARGET
%endif
%ifdef REVIEWER83
    jmp keyboard83
%endif
%ifdef WORK78
%ifdef JOURNAL82
%ifdef PREVIEW90
    cmp byte [MODE77],6
    jne .other90
    cmp byte [0x10023c],3
    je key90
    jmp .wait
.other90:
%endif
    cmp byte [MODE77],6
    je .wait
    cmp byte [MODE77],7
    jae confirm82
    cmp byte [0x10023c],2
    jne .normal82
    cmp byte [MODE77],0
    jne .normal82
    cmp al,32
    je locked82
    cmp al,19
    je review82
    cmp al,0x3e
    je manual82
.normal82:
%endif
%ifdef ARRIVAL80
    cmp byte [MODE77],5
    je advance80
%endif
    cmp byte [MODE77],4
    je locked78
    cmp byte [MODE77],3
    je digit78
%endif
    cmp al,0x3e
    je rollback77
    cmp byte [MODE77],1
    je .review
    cmp al,32                   ; D: a=1 b=1 da=4 db=1
%ifdef WORK78
    je begin78
%else
    je .run
    cmp al,33                   ; F: a=4 b=4 da=8 db=7
    je .control
%endif
%ifdef ADVICE89
    mov edi,8
    cmp al,34                   ; G direct
    je .propose
    inc edi
    cmp al,59                   ; F1 unsafe
    je .propose
    inc edi
    cmp al,60                   ; F2 malformed
    je .propose
    inc edi
    cmp al,61                   ; F3 short
    je .propose
    inc edi
    cmp al,63                   ; F5 timeout
    je .propose
    mov edi,16
    cmp al,17                   ; W learned
    je .propose
    inc edi
    cmp al,46                   ; C unsafe
    je .propose
    inc edi
    cmp al,50                   ; M malformed
    je .propose
    inc edi
    cmp al,31                   ; S short
    je .propose
    inc edi
    cmp al,20                   ; T timeout
%else
    xor edi,edi
    cmp al,47                   ; V
    je .propose
    inc edi
    cmp al,46                   ; C
    je .propose
    inc edi
    cmp al,50                   ; M
    je .propose
    inc edi
    cmp al,31                   ; S
    je .propose
    inc edi
    cmp al,20                   ; T
%ifdef REPLACE79
    je .propose
    inc edi
    cmp al,17                   ; W
    je .propose
    inc edi
    cmp al,45                   ; X
    je .propose
    inc edi
    cmp al,24                   ; O
%endif
%endif
    jne .wait
.propose:
    mov [INPUT],edi
    mov byte [CURRENT],2
    mov dword [BAD77],0
    jmp launch77
%ifndef WORK78
.run:
    mov edx,24
    jmp .pair
.control:
    mov edx,1022
.pair:
    mov [CHOICE77],edx
    xor eax,eax
    mov edi,HISTORY
    mov ecx,32
    rep stosq
    mov al,[TABLE77+rdx]
    cmp al,1
    ja stop77
    mov [CURRENT],al
    mov dword [INPUT],0
    mov byte [NEXT77],0
    mov dword [TRACE77],0
    mov dword [ENTER77],0
    jmp launch77
%endif
.review:
    mov esi,cancel77
    cmp al,21                   ; Y
    jne notice77
    mov edi,PENDING77
    mov esi,1024
    call checker77
    test eax,eax
    jnz stop77
%ifdef BRAKE93
    call 0x13800
%endif
    mov esi,PENDING77
    mov edi,TABLE77
    mov ecx,128
    rep movsq
    mov byte [ACTIVE77],1
    mov esi,ok77
%ifdef ADVICE89
    mov al,[CHECKED89]
    mov [ORIGIN89],al
    cmp al,8
    jne .accepted
    mov esi,active89
.accepted:
%endif
    jmp notice77
rollback77:
    mov edi,TABLE77
    mov ecx,128
    xor eax,eax
    rep stosq
    mov byte [ACTIVE77],0
    mov esi,back77
    jmp notice77
stop77:
%ifdef PREVIEW90
    cmp byte [0x10023c],3
    jne .normal90
    call reset90
.normal90:
%endif
    mov edi,TABLE77
    xor eax,eax
    mov ecx,256
    rep stosq
    mov byte [ACTIVE77],0
    mov byte [MODE77],2
    mov esi,stopped77
    jmp screen77
paint77:
    mov ah,0x0b
.next:
    lodsb
    test al,al
    jz .end
    stosw
    jmp .next
.end:
    ret

%ifdef WORK78
%ifndef ARRIVAL80
%include "x64/work78.inc"
%endif
%ifdef REPLACE79
; Display the actual number of BA rows. Paint before the status line.
count79:
    mov ecx,1024
    xor edx,edx
.sum:
    lodsb
    movzx eax,al
    add edx,eax
    loop .sum
    mov esi,ba79
    call paint77
    mov eax,edx
    mov ecx,4
    mov esi,10
    add edi,6
.digit:
    xor edx,edx
    div esi
    add dl,'0'
    mov dh,0x0b
    mov [rdi],dx
    sub edi,2
    loop .digit
    ret
%ifdef ADVICE89
pending79 db 'Proposal: learned W',0
draft89 db 'Proposal: direct G',0
direct89 db 'Policy: direct',0
active89 db 'Direct policy active.',0
%else
pending79 db 'Proposal',0
%endif
ba79 db '   BA rows: ',0
tie79 db 'No strict gain. Incumbent retained.',0
%ifdef PREVIEW90
title77 db 'AXIOM   /   DISPATCH ONLY                                SEED 90',0
%elifdef ADVICE89
title77 db 'AXIOM   /   DISPATCH ONLY                                SEED 89',0
%elifdef REPAIR84
title77 db 'AXIOM   /   REVIEW RECOVERY ONLY                         SEED 84',0
%elifdef REVIEWER83
title77 db 'AXIOM   /   LOCAL ACCEPTANCE ONLY                        SEED 83',0
%elifdef SET83
title77 db 'AXIOM   /   DISPATCH ONLY                                SEED 83',0
%elifdef JOURNAL82
title77 db 'AXIOM   /   INTERRUPTED INCIDENT REVIEW                  SEED 82',0
%elifdef REVIEW81
title77 db 'AXIOM   /   PROTECTED INCIDENT REVIEW                    SEED 81',0
%elifdef ARRIVAL80
title77 db 'AXIOM   /   ORDERED INCIDENT REVIEW                       SEED 80',0
%else
title77 db 'AXIOM   /   REPLACEMENT OR RESTORE?                     SEED 79',0
%endif
%else
title77 db 'AXIOM   /   BOUNDED SAMPLE WORK                           SEED 78',0
%endif
%else
title77 db 'AXIOM   /   WHO RUNS FIRST?                               SEED 77',0
%endif
idle77 db 'Baseline ready. No proposal.',0
baseline77 db 'Policy: original',0
learned77 db 'Policy: learned',0
%ifdef WORK78
last77 db 'Completed jobs: ',0
%else
last77 db 'Last task returns: ',0
%endif
ran77 db 'Both user tasks returned.',0
ask77 db 'All 4096 checks passed. Y activates. Esc cancels.',0
cancel77 db 'Cancelled. No change.',0
ok77 db 'Learned policy active.',0
unsafe77 db 'Policy refused. Incumbent retained.',0
short77 db 'Incomplete policy. Incumbent retained.',0
timed77 db 'Proposer stopped. Incumbent retained.',0
back77 db 'Original policy restored.',0
stopped77 db 'STOPPED. Cold boot required.',0
%ifdef WORK78
%ifdef REPLACE79
%ifdef ARRIVAL80
%ifdef REVIEWER83
key77 db 'R review   Y confirm   Esc cancel   F10 stop',0
%elifdef JOURNAL82
key77 db 'D new   V first   W second   R resume   F4 manual AB   F10 stop',0
%else
key77 db 'D shift   V first   W second   X mixed   F4 restore   F10 stop',0
%endif
%else
key77 db 'D pair   V first   W second   X mixed   O original   F4 restore   F10 stop',0
%endif
%else
key77 db 'D enter pair   V propose   F4 restore   F10 stop',0
%endif
%else
key77 db 'D run   F control   V propose   F4 restore   F10 stop',0
%endif
%ifdef REPAIR84
controls77 db 'Local state only   /   No new acceptance, dispatch or delivery',0
%elifdef REVIEWER83
controls77 db 'Local record only   /   No model, dispatch or delivery',0
%elifdef ADVICE89
controls77 db 'Test W: C M S T    G: F1 F2 F3 F5  /  unsafe malformed short timeout',0
%else
controls77 db 'C harmful   M malformed   S short   T timeout   /   simulation only',0
%endif
