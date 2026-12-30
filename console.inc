; Compile-only recovery frontend. Both disks read-only. Never dispatch text
; from media: run the restricted stage validator before showing each option.
preview_first:
    mov byte [previewing], 1
    mov bx, REC_A
    cmp word [bx+GEN], 0
    jne try_record
    jmp preview_second
preview_ok:
    mov si, pending
    mov word [jobs], 34
    call evaluate
    mov bx, [reading]
    mov [bx+6], ax              ; RAM-only display scratch, not persisted
    jmp preview_next
preview_bad:
    mov byte [recovering], 0
    mov bx, [reading]
    mov word [bx+GEN], 0
preview_next:
    cmp bx, REC_A
    jne choices
preview_second:
    mov bx, REC_B
    cmp word [bx+GEN], 0
    jne try_record
choices:
    mov byte [previewing], 0
    mov word [trial], pending
    mov byte [input_source], 0
    ; Serial menu is always available, including without a VGA adapter.
    call print_choices
    cmp byte [0x449], 3
    jne .wait
    cmp word [0x44a], 80
    jne .wait
    cmp word [0x463], 0x3d4
    jne .wait
    cmp byte [0x462], 0
    jne .wait
    mov byte [has_text], 1
    push es
    mov ax, 0xb800
    mov es, ax
    xor di, di
    mov ax, 0x1720
    mov cx, 2000
    rep stosw
    mov byte [screen], 1
    call print_choices
    mov byte [screen], 0
    pop es
.wait:
    mov byte [input_source], 0
    call input_char
    cmp al, '0'
    je reset_builtin
    mov bx, REC_A
    cmp al, '1'
    je .select
    mov bx, REC_B
    cmp al, '2'
    jne .wait
.select:
    cmp word [bx+GEN], 0
    je .wait
    ; Revalidate the selection. Never auto-select a different disk record.
    mov word [other], 0
    jmp try_record

%macro menu_at 2
    cmp byte [screen], 0
    jne %%text
    mov si, newline
    call puts
    jmp %%next
%%text:
    panel_at %1,3,%2
%%next:
%endmacro
print_choices:
    menu_at 1,0x1f
    mov si, menu_title
    call puts
    menu_at 3,0x1b
    mov si, menu_info
    call puts
    menu_at 6,0x1a
    mov si, key_a
    mov bx, REC_A
    call menu_row
    menu_at 10,0x1a
    mov si, key_b
    mov bx, REC_B
    call menu_row
    menu_at 14,0x1e
    mov si, key_zero
    call puts
    menu_at 17,0x17
    mov si, menu_notes
    call puts
    menu_at 20,0x1b
    mov si, menu_prompt
    jmp puts
menu_row:
    call puts
    mov ax, [bx+GEN]
    test ax, ax
    jz .invalid
    push bx
    mov si, gen_label
    call puts
    mov ax, [bx+GEN]
    call decimal
    mov si, menu_sample
    call puts
    pop bx
    push bx
    mov ax, [bx+6]
    call decimal
    mov si, menu_rule
    call puts
    pop si
    add si, NEW_SRC
    jmp puts
.invalid:
    mov si, menu_bad
    jmp puts

; Poll the translated PS/2 set-1 subset used by the language. Only one
; input device may contribute to a command; no BIOS keyboard interrupts.
input_char:
    push bx
    push dx
.wait:
    cmp word [0x400], 0x3f8
    jne .key
    mov dx, 0x3fd
    in al, dx
    test al, 1
    jz .key
    mov dx, 0x3f8
    in al, dx
    mov bl, 1
    jmp .deliver
.key:
    in al, 0x64
    test al, 1
    jz .wait
    mov ah, al
    in al, 0x60
    test ah, 0xe0
    jnz .wait
    cmp al, 0xe0
    jne .normal
    mov byte [extended], 1
    jmp .wait
.normal:
    cmp byte [extended], 0
    je .shift
    mov byte [extended], 0
    jmp .wait
.shift:
    cmp al, 0x2a
    je .down
    cmp al, 0x36
    je .down
    cmp al, 0xaa
    je .up
    cmp al, 0xb6
    je .up
    cmp al, keys_end-keys
    jae .wait
    mov bx, keys
    cmp byte [shift], 0
    je .translate
    mov bx, shifted
.translate:
    xlat
    test al, al
    jz .wait
    mov bl, 2
.deliver:
    cmp byte [input_source], 0
    je .lock
    cmp [input_source], bl
    jne .wait
.lock:
    mov [input_source], bl
    pop dx
    pop bx
    ret
.down:
    mov byte [shift], 1
    jmp .wait
.up:
    mov byte [shift], 0
    jmp .wait

echo_line:
    cmp byte [has_text], 0
    je .skip
    pusha
    push es
    mov ax, 0xb800
    mov es, ax
    panel_at 23,0,0x1f
    mov ax, 0x1720
    mov cx, 160
    rep stosw
    panel_at 23,3,0x1f
    mov byte [screen], 1
    mov si, line
    call puts
    mov byte [screen], 0
    pop es
    popa
.skip:
    ret

keys db 0,0,'1234567890-=',8,0,'qwertyuiop',0,0,13,0,'asdfghjkl',0,0,0,0,0,'zxcvbnm',0,0,0,0,'*',0,' '
keys_end:
shifted db 0,0,'!@#$%^&*()_+',8,0,'QWERTYUIOP',0,0,13,0,'ASDFGHJKL',0,0,0,0,0,'ZXCVBNM',0,0,0,0,'*',0,' '
shift db 0
extended db 0
input_source db 0
has_text db 0
previewing db 0
menu_title db 'AXIOM  /  SEED 03                    RECOVERY CONSOLE   /   READ ONLY',0
menu_info db 'Choose a verified rule. Compare the budget for 34 simulated jobs.',0
key_a db '[1]  A   ',0
key_b db '[2]  B   ',0
key_zero db '[0]  Built-in rule     units=34   (stage x)',0
menu_sample db '   units=',0
menu_rule db '   ',0
menu_bad db 'UNAVAILABLE',0
menu_notes db 'Changes stay in memory. No checkpoint will be overwritten.',0
menu_prompt db 'Select 1, 2 or 0: ',0
