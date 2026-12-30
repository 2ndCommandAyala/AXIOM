; Seed 5 / one fixed, straight-line user fixture. No disk or device grant.
; Input: RDI=34 synthetic jobs. Exit via INT 32 with a single scalar RAX.
; Supervisor accepts only the expected result. No pointer arguments.
%define UTEXT 0x110000
%define USTACK 0x112000
%define UTOP (USTACK+4096)
%define UPTE (PT+((UTEXT>>12)*8))
%define SPTE (PT+((USTACK>>12)*8))
%define EVENT 0x100100
%define UCS 0x33
%define USS 0x3b
%define RETURN_VECTOR 32
%define WORK 34
%ifdef TRANSLATE_TASK
%define TEXT_INPUT 0x115000
%ifdef NESTED_TASK
%ifdef CURSOR_TASK
%define SCANNING (USTACK+1408)
%ifdef ORDER_TASK
%define STATE_BYTE (USTACK+1409)
%else
%define DEPTH (USTACK+1409)
%endif
%define POSTFIX (USTACK+1416)
%define TRAILS 0x100400
%else
%define ORDERED (USTACK+1408)
%endif
%define PENDING_OP (USTACK+1472)
%define REF_COUNT 0x100700
%define REF_WORDS 0x100708
%endif
%define TEXT_PTE (PT+((TEXT_INPUT>>12)*8))
%define TEXT_FLAGS 0x100650
%endif
%ifdef GENERATE_TASK
%define OUTPUT 0x100500
%define PHASE 0x100600
%define DIFFERENCE (PHASE+8)
%define SOURCE_META (PHASE+16)
%endif
%ifdef MODULE_TASK
%define MODULE_BASE 0xf000
%define MODULE_PTE (PT+15*8)
%define MODULE_FLAGS 0x100680
%define SOURCE (MODULE_BASE+15)  ; text at SOURCE+1, u16 length at SOURCE-1
%else
%define SOURCE (USTACK+16)
%endif

%ifdef SPLIT_TASK
%define BCPAGE 0x114000
%define BCPTE (PT+((BCPAGE>>12)*8))
%define COMP_FRAME 0x100b00
%endif
; Keep the pre-Seed 8 diagnostic images byte-stable. New workers must
; prime the PIT and tear down even a partially staged dispatch.
%ifdef CONSTRAIN77
%define GUARDED_DISPATCH 1
%elifdef WORKSPACE63
%define GUARDED_DISPATCH 1
%elifdef RULE_TASK
%define GUARDED_DISPATCH 1
%elifdef OBS_TASK
%define GUARDED_DISPATCH 1
%elifdef RECEIPT_TASK
%define GUARDED_DISPATCH 1
%endif
%ifdef TIMER_TASK
%include "x64/timer.inc"
%ifdef SPLIT_TASK
%include "x64/split.inc"
%endif
%ifdef MAIL_TASK
%ifdef DUAL_TASK
%include "x64/dual.inc"
%else
%ifdef RULE_TASK
%include "x64/rule.inc"
%endif
%include "x64/mail.inc"
%ifdef REVIEW_TASK
%include "x64/review.inc"
%endif
%endif
%endif
%endif
%macro discard_pages 0
    ; No return into the caller. Revoke access, make supervisor NX,
    ; erase both frames, then remove even supervisor mappings.
    and dword [PML4],~4
    and dword [0x2000],~4
    and dword [0x3000],~4
    mov dword [UPTE+4],0x80000000
    mov dword [UPTE],UTEXT|3
    mov dword [SPTE],USTACK|3
    call flush
    call wipe
    mov qword [UPTE],0
    mov qword [SPTE],0
    call flush
%endmacro
%ifdef CONSTRAIN77
%include "x64/constrain77.inc"
%endif
launch_user:
    ; Both fresh pages and unused space start zero. Copy under NX.
    call wipe
    mov edi,UTEXT
%ifdef CONSTRAIN77
    call select77
    jmp .copy
%endif
%ifdef FLOW_LAB
    cmp dword [INPUT],6
    jb .ordinary_vm
    call choose48
    jmp .copy
.ordinary_vm:
%endif
%ifdef TIMER_TASK
%ifdef SPLIT_TASK
    mov esi,vm_only
    mov ecx,vm_end-vm_only
    cmp byte [CURRENT],0
    je .copy
    mov esi,worker_a
    mov ecx,end_a-worker_a
    cmp byte [CURRENT],2
    je .copy
%else
    mov esi,worker_a
    mov ecx,end_a-worker_a
    cmp byte [CURRENT],0
    je .copy
%ifdef REVIEW_TASK
    mov esi,review_worker
    mov ecx,review_end-review_worker
    cmp byte [CURRENT],REVIEWER
    je .copy
%endif
%endif
%ifndef RESUME_TASK
    mov esi,worker_b
    mov ecx,end_b-worker_b
%endif
.copy:
%else
    mov esi,fixture
    mov ecx,fixture_end-fixture
%endif
%ifdef FLOW_LAB
    mov ebx,esi
    mov edx,ecx
    rep movsb
    mov esi,ebx
    mov ecx,edx
    mov edi,UTEXT
    repe cmpsb
    jne fail_task
%elifdef BUNDLE_TASK
    ; Trusted assembly labels, not addresses or sizes from the medium.
    mov ebx,esi
    mov edx,ecx
    rep movsb
%ifdef TEST_BUNDLE_COPY
    inc byte [UTEXT]
%endif
    mov esi,ebx
    mov ecx,edx
    mov edi,UTEXT
    repe cmpsb
    jne fail_task
%else
    rep movsb
%ifdef PREVIEW90
    cmp byte [CURRENT],3
    jb .ordinary90
    call stage90
.ordinary90:
%endif
%endif
%ifdef REVIEW_TASK
    cmp byte [CURRENT],REVIEWER
    jne .ordinary
    mov esi,SAMPLES
    mov edi,SOURCE
    mov ecx,51
    rep movsb
%ifdef TEST_COPY
    dec byte [SOURCE+50]
%endif
    jmp .ready
.ordinary:
%endif
%ifdef RULE_TASK
%ifndef DUAL_TASK
    cmp byte [CURRENT],0
    jne .ready
%endif
%ifdef SPLIT_TASK
    cmp byte [CURRENT],0
    jne .source
    call install_stream
    jc fail_task
    jmp .ready
.source:
%endif
%ifdef MODULE_TASK
    ; Only compiler and direct reader reach .source. No writable copy.
    cmp qword [MODULE_PTE],0
    jne fail_task
%ifdef RETRY_TASK
    mov eax,[SELECTED]
    or eax,5
    mov [MODULE_PTE],eax
    mov dword [MODULE_PTE+4],0x80000000
%else
    page MODULE_BASE,5
%endif
%else
    mov esi,proposal
    mov edi,SOURCE
%ifdef ORDER_TASK
    mov ecx,240
%elifdef CURSOR_TASK
    mov ecx,192
%elifdef TRANSLATE_TASK
    mov ecx,144                 ; fixed translator, ends at component_lengths
%else
    mov ecx,129
%endif
    rep movsb
%endif
.ready:
%ifdef TRANSLATE_TASK
    call install_expression
%endif
%endif
%ifdef OBS_TASK
    call obs_stage
%elifdef RESUME_TASK
    call stage_resume
%elifdef RECEIPT_TASK
    cmp byte [CURRENT],0
    jne .no_frame
    mov esi,receipt_frame
    mov edi,USTACK+16
    mov ecx,61
    rep movsb
.no_frame:
%endif
    ; U/S at every ancestor; task variants may add an explicit data grant.
    or dword [PML4],4
    or dword [0x2000],4
    or dword [0x3000],4
    mov dword [UPTE],UTEXT|5
    mov dword [UPTE+4],0
    mov dword [SPTE],USTACK|7
    call flush
    mov rax,[UPTE]
    mov [EVENT+64],rax
    mov rax,[SPTE]
    mov [EVENT+72],rax
    ; Explicit selectors, IOPL=0, IF=0, no inherited general registers.
%ifdef TIMER_TASK
%ifdef CLOCK_LAB
    call start47
%endif
    call timer_arm
%ifdef CLOCK_LAB
    call armed47
%endif
%endif
    mov ax,USS
    mov ds,ax
    mov es,ax
    xor eax,eax
    mov fs,ax
    mov gs,ax
    push qword USS
    push qword UTOP
%ifdef TIMER_TASK
    push qword 0x202             ; IF=1, IOPL=0
%else
    push qword 2
%endif
    push qword UCS
    push qword UTEXT
    xor ebx,ebx
    xor ecx,ecx
    xor edx,edx
    xor esi,esi
    xor ebp,ebp
    xor r8d,r8d
    xor r9d,r9d
    xor r10d,r10d
    xor r11d,r11d
    xor r12d,r12d
    xor r13d,r13d
    xor r14d,r14d
    xor r15d,r15d
%ifdef TIMER_TASK
    mov edi,[INPUT]
%ifdef ARRIVAL80
    cmp byte [CURRENT],2
%ifdef PREVIEW90
    jae .no_history
%else
    je .no_history
%endif
    mov rsi,[0x100350]          ; only this job's accepted history
.no_history:
%endif
%ifdef NESTED_TASK
    ; Explicit translator VM mode, never inferred from token count.
    cmp byte [CURRENT],0
    jne .mode_ready
    cmp qword [PHASE],0
    sete sil
.mode_ready:
%endif
%ifdef TEST_RETRY_SPIN
    mov r11d,[ATTEMPTS]         ; only instrumented generated VM fixtures
%elifdef TEST_RETRY_FAULT
    mov r11d,[ATTEMPTS]
%elifdef TEST_RETRY_WRONG
    mov r11d,[ATTEMPTS]
%endif
%ifdef TEST_DIRTY_REGISTER
    mov r12d,1
%endif
%ifdef TEST_DIRTY_STACK
    mov byte [USTACK+104],1
%endif
%else
    mov edi,WORK
%endif
    iretq

; Normalize the exit frame to the same layout as the exception stubs.
user_done:
    cld
    push qword 0
    push qword RETURN_VECTOR
    cmp qword [rsp+24],UCS
    jne fail_task
    mov [EVENT+56],rax
    jmp record_frame
user_denied:
    mov qword [EVENT+56],0
record_frame:
%ifdef TIMER_TASK
    mov [EVENT+112],r15
%ifdef CONSTRAIN77
    mov al,0x0a
    out 0x20,al
    in al,0x20
    and al,1
    mov [LATE77],al
%ifdef WORK78
    call latch78
%endif
%endif
%ifdef CLOCK_LAB
    call exit47
%endif
    call timer_stop
%ifdef CONSTRAIN77
    call capture77
%endif
    mov rax,[USTACK]
    mov [EVENT+120],rax
%ifdef OBS_TASK
    call obs_capture
%elifdef RESUME_TASK
    call capture_resume
%endif
%ifdef SPLIT_TASK
    call capture_stream
%endif
%endif
    ; Copy vector, error, IP, CS, flags, SP and SS for host inspection.
    mov rsi,rsp
    mov edi,EVENT
    mov ecx,7
    rep movsq
    mov rax,cr2
    mov [EVENT+80],rax
    mov [EVENT+88],rsp
    mov rax,[UPTE]
    mov [EVENT+96],rax
    mov rax,[SPTE]
    mov [EVENT+104],rax
    mov ax,DATA
    mov ds,ax
    mov es,ax
    mov ss,ax
    mov esp,STACK_TOP-128     ; retain the original return frame for inspection
%ifdef GUARDED_DISPATCH
    call revoke_user
%else
    discard_pages
%endif
    cmp qword [EVENT+48],USS
    jne fail_task
    test dword [EVENT+32],0x3000
    jnz fail_task
%ifdef CONSTRAIN77
    jmp finish77
%endif
%ifdef WORKSPACE63
    jmp finish63
%endif
%ifdef TIMER_TASK
    cmp qword [EVENT],40
    je timed_out
%endif
    cmp qword [EVENT],RETURN_VECTOR
    jne denied
%ifdef CLOCK_LAB
    ; No proof, including for a correct result after an expired timer.
    cmp byte [0x100df0],1
    jne rejected
%endif
    cmp qword [EVENT+40],UTOP
    jne rejected
%ifdef DUAL_TASK
%ifdef SPLIT_TASK
    cmp byte [CURRENT],2
    jne .ordinary_result
    call verify_stream
    jc rejected
    mov edi,compiled_tag
    jmp task_log
.ordinary_result:
%endif
    call stream_valid
    jc rejected
    mov edi,stream_tag
    jmp task_log
%else
%ifdef TIMER_TASK
%ifdef RULE_TASK
%ifdef REVIEW_TASK
    cmp byte [CURRENT],REVIEWER
    jne .not_review
    call verdict
    jc rejected
    jmp .check
.not_review:
%endif
    cmp byte [CURRENT],0
    jne .receiver
    call expected_rule
    jc rejected
    jmp .check
.receiver:
%endif
%ifdef OBS_TASK
    jmp obs_return
%elifdef RESUME_TASK
    jmp accept_resume
%elifdef RECEIPT_TASK
    cmp byte [CURRENT],0
    jne .successor
    mov rax,[EVENT+56]
    test rax,rax
    jz rejected
    cmp rax,[receipt_want]
    jne rejected
    mov edi,receipt_ok
    jmp task_log
.successor:
%endif
    mov eax,[INPUT]
    add eax,eax
%ifdef RULE_TASK
.check:
%endif
    cmp [EVENT+56],rax
    jne rejected
%ifdef MAIL_TASK
    mov rdi,scalar_ok
    jmp task_log
%else
    mov rdi,approved_text
    cmp byte [CURRENT],0
    je task_log
    mov rdi,second_ok
%endif
%else
    cmp qword [EVENT+56],WORK*2
    jne rejected
    mov rdi,approved_text
%endif
    jmp task_log
%endif
denied:
    mov rdi,denied_text
    jmp task_log
rejected:
    mov rdi,rejected_text
task_log:
    call puts64
    mov rax,[EVENT]
    call hex64
    mov rdi,err_tag
    call puts64
    mov rax,[EVENT+8]
    call hex64
    mov rdi,eol
    call puts64
    ; Demonstrate a supervisor-only operation after every exit.
    mov rax,0x4158494f4d363421
    cmp [0x100000],rax
    jne fail_task
%ifdef TIMER_TASK
%ifdef GENERATE_TASK
    cmp qword [PHASE],1
    je .generated_done
%endif
    call save_event
%ifdef OBS_TASK
    jmp obs_finish
%elifdef RESUME_TASK
    movzx eax,byte [CURRENT]
    inc eax
    cmp [ACCEPTS],al
    jne fail_task
%ifdef COLD_LAB
    jmp cold_finish
%endif
%endif
%ifdef DUAL_TASK
    cmp byte [CURRENT],1
    je .complete
%ifdef SPLIT_TASK
    call next_stage
%else
    mov byte [CURRENT],1
%endif
%elifdef REVIEW_TASK
    cmp byte [CURRENT],1
    je .complete
    call advance_review
%else
    cmp byte [CURRENT],0
    jne .complete
%ifdef MAIL_TASK
    call settle_offer
%else
    mov byte [CURRENT],1
    mov dword [INPUT],21
%endif
%endif
%ifdef GENERATE_TASK
.stage:
%endif
    ; All user mappings were removed. Restore supervisor-only staging
    ; leaves before wiping and copying the second fixture.
    page UTEXT,3
    page USTACK,3
    call flush
    jmp launch_user
.complete:
%ifdef RESUME_TASK
    cmp byte [ACCEPTS],2
    jne fail_task
    mov byte [SEALED],1
%endif
%ifdef DUAL_TASK
    call compare_runs
%ifdef GENERATE_TASK
    call prepare_generated
    jnc .stage
    mov edi,output_reject
    call puts64
    jmp .done
.generated_done:
    call compare_generated
.done:
%ifdef RETRY_TASK
    jmp retry_done
%endif
%endif
%endif
%ifdef SWITCH_TASK
    call switch_console
%endif
%endif
    mov rdi,returned_text
    call puts64
    mov esp,STACK_TOP
    jmp park
%ifdef GUARDED_DISPATCH
revoke_user:
%ifdef WORKSPACE63
    page DATA63,3
    call flush
    mov edi,DATA63
    mov ecx,512
    xor eax,eax
    rep stosq
%endif
%ifdef LISP_LAB
    call close_lisp
%endif
%ifdef MODULE_TASK
    movzx edx,byte [CURRENT]
    cmp qword [PHASE],1
    jne .module_stage
    mov edx,3
.module_stage:
    mov rax,[MODULE_PTE]
    mov [MODULE_FLAGS+rdx*8],rax
    mov qword [MODULE_PTE],0
    call flush
%endif
%ifdef TRANSLATE_TASK
    call remove_expression
%endif
%ifdef SPLIT_TASK
    call clear_stream
%endif
    discard_pages
    ret
%endif
%ifdef GENERATE_TASK
%include "x64/generate.inc"
%ifdef TRANSLATE_TASK
%include "x64/translate.inc"
%endif
%endif
fail_task:
%ifdef GUARDED_DISPATCH
    ; Even a failed timer preflight after staging must leave no user
    ; access, pending offer or residual code/stack. Never resume it.
    cli
    cld
    mov esp,STACK_TOP
    call timer_stop
    call revoke_user
%ifdef OBS_TASK
    call obs_clear
%elifdef RESUME_TASK
    call clear_resume
%endif
%ifdef RULE_TASK
%ifndef DUAL_TASK
    mov qword [ACTIVE],0
    mov qword [STAGED],0
%endif
%endif
%endif
%ifdef WORKSPACE63
    mov edi,2
    xor esi,esi
    jmp console63
%elifdef DESK_LAB
    jmp desk_halt
%endif
    mov rdi,invalid_text
    call puts64
    jmp park
flush:
    mov rax,cr3
    mov cr3,rax
    ret
wipe:
    xor eax,eax
    mov edi,UTEXT
    mov ecx,512
    rep stosq
    mov edi,USTACK
    mov ecx,512
    rep stosq
    ret

approved_text db 'USER ACCEPT 68 VECTOR=',0
denied_text db 'USER DENIED VECTOR=',0
rejected_text db 'USER REJECT VECTOR=',0
returned_text db 'KERNEL READY64',13,10,0
invalid_text db 'HALT TASK',13,10,0

; Only these generated test bytes are placed in the executable user page.
fixture:
    push rdi
    pop rax
    add rax,rax
%ifdef TEST_OBSERVE
    ; Observation build only: host pauses this emulated CPU via QMP.
.hold:
    pause
    jmp .hold
%elifdef TEST_READ
    mov rax,[0x100000]
%elifdef TEST_WRITE
    mov byte [0x100000],0
%elifdef TEST_IO
    mov dx,0x3fd
    in al,dx
%elifdef TEST_OUT
    mov dx,0x80
    out dx,al
%elifdef TEST_TEXT
    mov byte [UTEXT],0
%elifdef TEST_STACK_EXEC
    mov byte [USTACK],0xc3
    mov eax,USTACK
    jmp rax
%elifdef TEST_USER_GUARD
    mov rax,[USTACK-8]
%elifdef TEST_KERNEL_EXEC
    mov eax,0x8000
    jmp rax
%elifdef TEST_BAD_RESULT
    add rax,rdi
%elifdef TEST_BAD_STACK
    push rax
%elifdef TEST_USER_HLT
    hlt
%elifdef TEST_OTHER_GATE
    int 31
%endif
    int RETURN_VECTOR
    ud2
fixture_end:

%ifdef SWITCH_TASK
%include "x64/switch.inc"
%endif
