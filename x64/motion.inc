; AX38 serial payload is an initial cell and 1..32 five-byte rows.
; Simulator state never lives in the unprivileged planner pages.
%define SIM_STATE 0x100228
%define SIM_TICK 0x10022c
%define SIM_LOG 0x100c00
%define SIM_ROWS (OBS_FRAME+7)

motion_init:
    movzx eax,byte [OBS_FRAME+6]
    cmp eax,8
    ja fail_task
    mov [SIM_STATE],eax
    mov dword [SIM_TICK],1
    ret

motion_row:
    mov esi,[SIM_TICK]
    imul edx,esi,5
    add edx,SIM_ROWS-5
    ret

obs_stage:
    mov byte [PROOF],0
    call motion_row
    movzx eax,byte [rdx]        ; only target, position and local tick
    shl esi,16
    shl eax,8
    mov al,[SIM_STATE]
    or eax,esi
    mov [INPUT],eax
    ret

obs_capture:
    ret                         ; only RAX, never user memory
obs_return:
    mov byte [PROOF],1
    mov edi,obs_shape
    jmp task_log

obs_finish:
    ; The timer or a CPU fault also gets here after page revocation.
    ; Reset the stack before each new invocation. A failed planner cannot
    ; supply a direction, arm a stop or reuse an earlier valid response.
    mov esp,STACK_TOP
    call motion_row
    movzx edi,word [SIM_STATE]
    mov rcx,[EVENT+56]
    movzx r8d,byte [PROOF]
    call local_step
    mov [SIM_STATE],ax
    mov edi,[SIM_TICK]
    shl edi,4
    add edi,SIM_LOG-16
    mov [rdi],eax
    mov al,[EVENT]
    mov [rdi+4],al
    mov al,[EVENT+24]
    mov [rdi+5],al
    mov al,[PROOF]
    mov [rdi+6],al
    mov al,[SIM_TICK]
    mov [rdi+7],al
    mov rax,[EVENT+56]
    mov [rdi+8],rax
    mov rbx,[rdi]
    mov edi,sim_label
    call puts64
    mov rax,rbx
    call hex64
    mov edi,eol
    call puts64
    movzx eax,word [OBS_COUNT]
    cmp eax,[SIM_TICK]
    je .end
    inc dword [SIM_TICK]
    page UTEXT,3
    page USTACK,3
    call flush
    jmp launch_user
.end:
    mov edi,returned_text
    call puts64
    jmp park

sim_label db 'SIM ',0
obs_ready db 'SIM READY',13,10,0
obs_shape db 'USER PLAN VECTOR=',0
local_step:
    incbin 'build/motion.bin'
