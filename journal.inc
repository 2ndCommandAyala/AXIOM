; Opt-in emulator experiment. DL=1 only, cylinder 0 head 0. Sector 1
; must exactly match the synthetic marker. Never format or probe other drives.
; Sectors 2+3 and 4+5 are alternating records: payload then its complement.
; This detects incomplete sector pairs, NOT malicious tampering.
%define REC_A    0xa000
%define REC_B    0xa200
%define VERIFY   0xa400
%define OUTPUT   0xa600
%define SEAL     0xa800
%define MAGIC    0x324d5841
%define GEN      4
%define OLD_SRC  8
%define NEW_SRC  136

; The harness builds separate cut-point images. Normal builds have no stops.
%macro cut 1
%ifidn __?OUTPUT_FORMAT?__,bin
%ifdef CUT_AFTER
%if CUT_AFTER = %1
    mov si, cut_msg
    call puts
    cli
%%wait:
    hlt
    jmp %%wait
%endif
%endif
%endif
%endmacro

; CX=sector, ES:BX=buffer. Preserve pointers, report carry.
read_sector:
    mov ax, 0x0201
    jmp io_sector
%ifndef RECOVERY_CONSOLE
write_sector:
    cmp cx, 2
    jb .deny
    cmp cx, 5
    ja .deny
    call marker_ok
    jc .deny
    mov ax, 0x0301
    call io_sector
    jc .deny
    push bx
    mov bx, VERIFY
    call read_sector
    pop bx
    jc .deny
    pusha
    mov si, bx
    mov di, VERIFY
    mov cx, 256
    repe cmpsw
    popa
    jne .deny
    clc
    ret
.deny:
    stc
    ret
%endif
io_sector:
    pusha
    push ds
    push es
    mov dx, 1
    sti
    int 0x13
    cli
    cld
    pop es
    pop ds
    popa
    ret
marker_ok:
    pusha
    mov cx, 1
    mov bx, VERIFY
    call read_sector
    jc .end
    mov si, disk_tag
    mov di, VERIFY
    mov cx, tag_size
    repe cmpsb
    jne .bad
    xor ax, ax
    mov cx, 512-tag_size
    repe scasb
    jne .bad
    clc
    jmp .end
.bad:
    stc
.end:
    popa
    ret

; Return zero generation for invalid pair; I/O failure disables saves.
read_record:
    call read_sector
    jc unavailable
    mov si, bx
    inc cx
    mov bx, VERIFY
    call read_sector
    jc unavailable
    cmp dword [si], MAGIC
    jne .invalid
    cmp word [si+GEN], 0
    je .invalid
    mov di, VERIFY
    mov cx, 256
    push si
.check:
    lodsw
    not ax
    scasw
    jne .mismatch
    loop .check
    pop si
    ret
.mismatch:
    pop si
.invalid:
    mov word [si+GEN], 0
    ret

journal_boot:
    call marker_ok
    jc unavailable
    mov bx, REC_A
    mov cx, 2
    call read_record
    mov bx, REC_B
    mov cx, 4
    call read_record
    mov byte [online], 1
%ifdef RECOVERY_CONSOLE
    jmp preview_first
%endif
    mov bx, REC_A
    mov di, REC_B
    mov ax, [bx+GEN]
    cmp ax, [di+GEN]
    jae .ordered
    xchg bx, di
.ordered:
    mov [other], di
    jmp try_record
unavailable:
    mov sp, 0x7c00
    mov byte [online], 0
%ifdef RECOVERY_CONSOLE
    mov word [REC_A+GEN], 0
    mov word [REC_B+GEN], 0
    jmp choices
%else
    jmp boot_ready
%endif
try_record:
    cmp word [bx+GEN], 0
    je reset_builtin
    mov [reading], bx
    mov byte [recovering], 1
    mov word [serial], 1
    mov word [spare], 0
    cmp byte [bx+OLD_SRC], 0
    je replay_live
    mov word [trial], spare
    lea si, [bx+OLD_SRC]
    jmp replay_source
replay_live:
    mov byte [recovering], 2
    mov word [trial], pending
    mov bx, [reading]
    lea si, [bx+NEW_SRC]
replay_source:
    ; Never dispatch a persisted command: only a complete (stage EXPR).
    mov di, line
    mov cx, 128
.scan:
    lodsb
    stosb
    test al, al
    jz .ready
    cmp al, 32
    jb replay_failed
    cmp al, 126
    ja replay_failed
    loop .scan
    jmp replay_failed
.ready:
    mov si, line
    call spaces
    cmp al, '('
    jne replay_failed
    inc si
    call spaces
    mov di, k_stage
    call match
    jne replay_failed
    jmp stage_rule
replay_result:
    cmp word [decision], passed
    jne replay_failed
    cmp byte [recovering], 1
    je replay_live
    mov byte [recovering], 0
%ifdef RECOVERY_CONSOLE
    cmp byte [previewing], 0
    jne preview_ok
%endif
    mov word [live], pending
    mov word [previous], spare
    mov word [trial], builtin
    call discard_trial
    mov bx, [reading]
    mov ax, [bx+GEN]
    mov [generation], ax
    cmp bx, REC_A
    jne .done
    mov word [next_slot], 4
.done:
    jmp boot_ready
replay_failed:
    mov sp, 0x7c00
    mov byte [testing], 0
%ifdef RECOVERY_CONSOLE
    cmp byte [previewing], 0
    jne preview_bad
%endif
    mov bx, [other]
    mov word [other], 0
    test bx, bx
    jnz try_record
reset_builtin:
    mov byte [recovering], 0
    mov word [decision], initial
    mov word [serial], 1
    mov word [trial], pending
    mov word [spare], 0
    mov word [pending], 0
    jmp boot_ready

; A save is deliberately distinct from activation and never captures staging.
%ifdef RECOVERY_CONSOLE
checkpoint equ error
%else
checkpoint:
    call close
    call endline
    cmp byte [online], 1
    jne error
    cmp word [generation], 65535
    je error
    xor ax, ax
    mov di, OUTPUT
    mov cx, 512
    rep stosw
    mov si, [previous]
    mov di, OUTPUT+OLD_SRC
    call save_text
    mov si, [live]
    mov di, OUTPUT+NEW_SRC
    call save_text
    mov dword [OUTPUT], MAGIC
    mov ax, [generation]
    inc ax
    mov [OUTPUT+GEN], ax
    ; Invalidate inactive seal, then payload, then commit by seal.
    mov cx, [next_slot]
    inc cx
    mov bx, SEAL
    call write_sector
    jc .fail
    cut 1
    dec cx
    mov bx, OUTPUT
    call write_sector
    jc .fail
    cut 2
    push cx
    mov si, OUTPUT
    mov di, SEAL
    mov cx, 256
.mirror:
    lodsw
    not ax
    stosw
    loop .mirror
    pop cx
    inc cx
    mov bx, SEAL
    call write_sector
    jc .fail
    cut 3
    xor word [next_slot], 6
    inc word [generation]
    jmp disk_show
.fail:
    mov byte [online], 0
    jmp error
save_text:
    cmp word [si], 0
    je .done
    add si, SOURCE
.copy:
    lodsb
    stosb
    test al, al
    jnz .copy
.done:
    ret
%endif
disk_status:
    call close
    call endline
disk_show:
    mov si, offline
    cmp byte [online], 0
    je report
    mov si, gen_label
    call puts
    mov ax, [generation]
    call decimal
    jmp repl

disk_tag db 'AXIOM-DISPOSABLE-V2'
tag_size equ $-disk_tag
save_word db 'save',0
disk_word db 'disk',0
gen_label db 'checkpoint=',0
offline db 'OFFLINE',0
cut_msg db 'CUT!',0
online db 0
recovering db 0
reading dw 0
other dw 0
generation dw 0
next_slot dw 2
