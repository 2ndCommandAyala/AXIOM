; Optional, read-only 80x25 color text panel, redrawn at command boundaries.
; Only touch the default VGA text page when firmware identifies it.
screen_char:
    mov ah, [ink]
    stosw
    ret

%macro panel_at 3
    mov di, ((%1)*80+(%2))*2
    mov byte [ink], %3
%endmacro

dashboard:
    cmp byte [0x449], 3
    jne .skip
    cmp word [0x44a], 80
    jne .skip
    cmp word [0x463], 0x3d4
    jne .skip
    cmp byte [0x462], 0
    jne .skip
    jmp .draw
.skip:
    ret
.draw:
    push es
    mov ax, 0xb800
    mov es, ax
    mov byte [screen], 1
    xor di, di
    mov cx, 2000
    mov ax, 0x1720
    rep stosw
    panel_at 1,3,0x1f
    mov si, heading
    call puts
    panel_at 3,3,0x1b
    mov si, contract
    call puts
    panel_at 5,3,0x1a
    mov si, active_txt
    mov bx, [live]
    call paint_slot
    panel_at 8,3,0x1e
    mov si, staged_txt
    mov bx, [trial]
    call paint_slot
    panel_at 11,3,0x17
    mov si, prior_txt
    mov bx, [previous]
    call paint_slot
    panel_at 14,3,0x1b
    mov si, gate_txt
    call puts
    mov byte [ink], 0x1f
    cmp word [decision], passed
    je .gate
    cmp word [decision], initial
    je .gate
    mov byte [ink], 0x1c
.gate:
    call render_trace
    panel_at 16,3,0x1b
    mov si, sample_txt
    call puts
    mov byte [ink], 0x1f
    mov ax, [sample_id]
    test ax, ax
    jz .none
    mov si, version_txt
    call puts
    call sample_numbers
    jmp .help
.none:
    mov si, absent
    call puts
.help:
    panel_at 19,3,0x17
    mov si, guide1
    call puts
    panel_at 20,3,0x17
    mov si, guide2
    call puts
%ifdef RECOVERY_CONSOLE
    panel_at 18,3,0x1e
    mov si, gen_label
    call puts
    mov ax, [generation]
    call decimal
%endif
    panel_at 22,3,0x1b
    mov si, footer
    call puts
    mov byte [screen], 0
    pop es
    ret
paint_slot:
    ; At most 127 printable source characters across two reserved rows.
    call puts
    mov ax, [bx]
    test ax, ax
    jz .empty
    push bx
    call decimal
    pop si
    add si, SOURCE
    mov al, ' '
    call putc
    jmp puts
.empty:
    mov si, absent
    jmp puts
sample_numbers:
    mov ax, [sample_id]
    call decimal
    mov si, input_label
    call puts
    mov ax, [sample_in]
    call decimal
    mov si, output_label
    call puts
    mov ax, [sample_out]
    jmp decimal

screen db 0
ink db 0
sample_in dw 0
sample_out dw 0
sample_id dw 0
%ifdef LAB_JOURNAL
%ifdef RECOVERY_CONSOLE
heading db 'AXIOM  /  SEED 03                 READ ONLY        /  SYNTHETIC QUEUE',0
%else
heading db 'AXIOM  /  SEED 02                 RECOVERY LAB     /  SYNTHETIC QUEUE',0
%endif
%else
heading db 'AXIOM  /  SEED 01                 RUNTIME MONITOR  /  SYNTHETIC QUEUE',0
%endif
active_txt db 'LIVE       ',0
staged_txt db 'STAGED     ',0
prior_txt db 'ROLLBACK   ',0
gate_txt db 'LAST TEST  ',0
sample_txt db 'LAST QUERY ',0
version_txt db 'id=',0
guide1 db 'Inspect:  (status)  (inspect)  (trace)  (policy)',0
guide2 db 'Compare:  (quota 6)  (shadow 6)      Restore:  (revert)',0
%ifdef RECOVERY_CONSOLE
footer db 'PS/2 + COM1   /   CHECKPOINTS READ ONLY    /    VOLATILE SESSION',0
%else
footer db 'COM1 115200 8N1   /   DISPLAY ONLY   /   NO ACTUATORS',0
%endif
