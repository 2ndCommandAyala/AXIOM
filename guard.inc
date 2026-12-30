; A single synthetic queue, NOT an actuator or a security boundary.
; Task bytecode has no names, calls, I/O, conditionals or mutation.
; The monitor owns the tests, input domain and publication pointers.
%define MAX_JOBS 50
%define MAX_UNITS 100
%define SOURCE 2
%define CODE 130
%define RECORD_SIZE 530

; Preserve BX (input start). BP addresses a matching table row on ZF=1.
find_form:
    mov bp, forms
.next:
    mov di, [bp]
    call match
    je .found
    add bp, 4
    cmp word [bp], 0
    jne .next
    or bp, bp                   ; table address is nonzero: clear ZF
.found:
    ret
forms:
%ifdef LAB_JOURNAL
    dw save_word,checkpoint, disk_word,disk_status
%endif
    dw kw_def,define, kw_undo,undo, k_stage,stage_rule, k_activate,activate
    dw k_revert,revert, k_status,status, k_inspect,inspect, k_trace,trace
    dw k_quota,quota, k_shadow,shadow, k_policy,policy, 0
k_stage db 'stage',0
k_activate db 'activate',0
k_revert db 'revert',0
k_status db 'status',0
k_inspect db 'inspect',0
k_trace db 'trace',0
k_quota db 'quota',0
k_shadow db 'shadow',0
k_policy db 'policy',0

discard_trial:
    mov di, [trial]
    mov word [di], 0
    ret

; Compile the entire line in the inactive record. Validate every
; admissible input, in order, on the very bytecode to be activated.
stage_rule:
    call discard_trial
    mov word [decision], parse_error
    cmp word [serial], 65535
    je error                   ; never recycle IDs during a boot
    mov byte [in_body], 2
    add di, CODE
    call compile
    call close
    call finish
    mov di, [trial]
    add di, SOURCE
    mov si, line
    mov cx, 128
    rep movsb
    mov word [jobs], 0
    mov word [last], 0
    mov byte [testing], 1
.loop:
    mov si, [trial]
    call evaluate
    mov [observed], ax
    mov si, too_big
    cmp ax, MAX_UNITS
    ja refuse
    mov si, too_small
    cmp ax, [jobs]
    jb refuse
    mov si, decreased
    cmp ax, [last]
    jb refuse
    cmp word [jobs], 0
    jne .advance
    mov si, not_idle
    test ax, ax
    jnz refuse
.advance:
    mov [last], ax
    inc word [jobs]
    cmp word [jobs], MAX_JOBS
    jbe .loop
    mov byte [testing], 0
    inc word [serial]
    mov ax, [serial]
    mov di, [trial]
    mov [di], ax
    mov word [decision], passed
    jmp trace_show

evaluate:
    add si, CODE
    mov di, [jobs]
    call run
    pop ax
    ret

arithmetic_fault:
    ; This nonlocal exit abandons the evaluator stack. REPL resets SP.
    cmp byte [testing], 1
    jne error
    mov si, overflow
refuse:
    mov ax, [jobs]
    mov [jobs_at_failure], ax
    mov byte [testing], 0
    mov [decision], si
    jmp trace_show

; Replay the latest validation result without running or altering a rule.
trace:
    call close
    call endline
trace_show:
%ifdef LAB_JOURNAL
    cmp byte [recovering], 0
    jne replay_result
%endif
    call render_trace
    jmp repl
render_trace:
    mov si, [decision]
    call puts
    cmp word [decision], passed
    je .id
    cmp word [decision], initial
    je .done
    cmp word [decision], parse_error
    je .done
    mov si, input_label
    call puts
    mov ax, [jobs_at_failure]
    call decimal
    cmp word [decision], overflow
    je .done
    mov si, output_label
    call puts
    mov ax, [observed]
    call decimal
    ret
.id:
    mov ax, [serial]
    call decimal
.done:
    ret

; An explicit, matching stage ID is mandatory. Only the monitor runs
; between serial commands. No candidate code executes during this swap.
activate:
    call read_uint
    mov di, [trial]
    test bx, bx
    jz error
    cmp bx, [di]
    jne error
    mov ax, [live]
    mov dx, [previous]
    mov [previous], ax
    mov [live], di
    mov [trial], dx
    call discard_trial
    jmp status_show
revert:
    call close
    call endline
    call discard_trial
    mov di, [previous]
    cmp word [di], 0
    je error
    xchg di, [live]
    mov [previous], di
    mov word [di], 0
    jmp status_show

read_uint:
    mov byte [in_body], 2
    call spaces
    call number
    call close
    call endline
    ret
quota:
    mov bp, [live]
    jmp query
shadow:
    mov bp, [trial]
query:
    call read_uint
    cmp bx, MAX_JOBS
    ja error
    cmp word [bp], 0
    je error
    mov [jobs], bx
    mov si, bp
    call evaluate
    mov [sample_out], ax
    mov bx, [jobs]
    mov [sample_in], bx
    mov bx, [bp]
    mov [sample_id], bx
    call decimal
    jmp repl

policy:
    call close
    call endline
    mov si, contract
    jmp report
status:
    call close
    call endline
status_show:
    mov si, label_live
    call puts
    mov di, [live]
    mov ax, [di]
    call decimal
    mov si, label_prior
    call puts
    mov di, [previous]
    mov ax, [di]
    call decimal
    mov si, label_staged
    call puts
    mov di, [trial]
    mov ax, [di]
    call decimal
    jmp repl
inspect:
    call close
    call endline
    mov si, label_live
    call puts
    mov di, [live]
    call show_rule
    mov si, newline
    call puts
    mov si, label_prior+1
    call puts
    mov di, [previous]
    call show_rule
    mov si, newline
    call puts
    mov si, label_staged+1
    call puts
    mov di, [trial]
    call show_rule
    jmp repl
show_rule:
    mov si, absent
    cmp word [di], 0
    je puts
    lea si, [di+SOURCE]
    jmp puts

contract db 'x=0..50; y(0)=0; x<=y<=100; nondecreasing; checked u16',0
label_live db 'live=',0
label_prior db ' prior=',0
label_staged db ' staged=',0
newline db 13,10,0
absent db '-',0
input_label db ' x=',0
output_label db ' y=',0
initial db 'BUILTIN',0
parse_error db 'INVALID',0
passed db 'PASS 51/51 id=',0
too_big db 'REJECT ceiling',0
too_small db 'REJECT shortfall',0
decreased db 'REJECT decrease',0
not_idle db 'REJECT idle',0
overflow db 'REJECT arithmetic',0
decision dw initial
testing db 0
serial dw 1
jobs dw 0
jobs_at_failure dw 0
observed dw 0
last dw 0
live dw builtin
previous dw spare
trial dw pending
builtin:
    dw 1
    db '(stage x)',0
    times CODE-($-builtin) db 0
    db 'x',0
    times RECORD_SIZE-($-builtin) db 0
spare times RECORD_SIZE db 0
pending times RECORD_SIZE db 0
